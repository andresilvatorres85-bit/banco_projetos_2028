#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ETL do Banco de Projetos — PLOA 2028, a partir do gerador das cartilhas.

Em vez de extrair o texto das cartilhas em PDF (etl/build.py, edição 2027),
lê o que o gerador do repositório `cartilhas_2028` produz a partir da
planilha Propostas_2028:

  <saida>/propostas.json     dados de cada página (Nr Proposta, campos, pendências)
  <saida>/.paginas/*.pdf     PDF de cada página

e grava, no mesmo formato que o app já usa:

  site/data/projects.json    projetos (id = Nr Proposta) com "nr" e "pendencias"
  site/pdfs/<nr>.pdf         PDF da página do projeto
  site/previews/<nr>.jpg     imagem da página para o visor do app
  site/espelhos/<nr>.pdf     espelho LEXOR da proposta (de etl/gerar_espelhos.py, se houver)
  site/espelhos/<nr>.jpg     imagem do espelho para o visor do app
  site/img/<objeto>/*.webp   fotos do banco de imagens usadas nos cartões e no detalhe
  site/data/build_report.json

Uso:
  python3 gerador/gerar_cartilhas.py                 # no repositório cartilhas_2028
  python3 etl/build_gerador.py --saida /caminho/cartilhas_2028/saida

Requisitos: pdftoppm (poppler-utils) e Pillow.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import (APP_CFG, SITE_DIR, classify_c_mil_a, classify_orgao_gestor,  # noqa: E402
                   load_config, normalizar_ods, regras_por_titulo)

NOMES_UO = {
    "52121": "Comando do Exército",
    "52221": "Indústria de Material Bélico do Brasil",
    "52921": "Fundo do Exército",
}


# Fotos do banco de imagens: a 1ª abre o detalhe e ilustra o cartão; as
# demais aparecem como miniaturas no detalhe.
LARG_DETALHE, LARG_CARTAO, QUALIDADE = 1280, 640, 64


def publicar_imagens(objetos, banco: Path, destino: Path):
    """Converte as fotos de cada objeto para WebP em site/img/<objeto>/.

    Devolve {objeto: {"imagens": [url...], "cartao": url, "foco": [x, y]}}."""
    catalogo = json.loads((banco / "catalogo.json").read_text(encoding="utf-8"))
    por_id = {o["id"]: o for o in catalogo["objetos"]}
    if destino.exists():
        shutil.rmtree(destino)
    saida, avisos = {}, []
    for obj in sorted(objetos):
        ims = sorted((i for i in por_id.get(obj, {}).get("imagens", [])
                      if (banco / i["arquivo"]).exists()), key=lambda i: i["arquivo"])
        if not ims:
            avisos.append(f"objeto {obj}: sem fotos no banco de imagens")
            continue
        pasta = destino / obj
        pasta.mkdir(parents=True, exist_ok=True)
        urls = []
        for n, i in enumerate(ims[:3], 1):
            src = banco / i["arquivo"]
            v = hashlib.sha256(src.read_bytes()).hexdigest()[:10]
            im = Image.open(src).convert("RGB")
            tamanhos = [(f"{n}.webp", LARG_DETALHE)] + ([("cartao.webp", LARG_CARTAO)] if n == 1 else [])
            for nome, larg in tamanhos:
                c = im if im.width <= larg else im.resize((larg, round(im.height * larg / im.width)), Image.LANCZOS)
                c.save(pasta / nome, "WEBP", quality=QUALIDADE, method=6)
            urls.append(f"img/{obj}/{n}.webp?v={v}")
            if n == 1:
                cartao, foco = f"img/{obj}/cartao.webp?v={v}", i.get("foco")
        saida[obj] = {"imagens": urls, "cartao": cartao, "foco": foco}
    return saida, avisos


def publicar_brasao(src: Path, destino: Path, cache: dict):
    """Distintivo da OM (PNG do gerador) -> site/img/om/<hash>.webp, 160 px de altura."""
    if src not in cache:
        dados = src.read_bytes()
        nome = hashlib.sha256(dados).hexdigest()[:12] + ".webp"
        destino.mkdir(parents=True, exist_ok=True)
        im = Image.open(src).convert("RGBA")
        im.thumbnail((160, 160), Image.LANCZOS)
        im.save(destino / nome, "WEBP", quality=85, method=6)
        cache[src] = f"img/om/{nome}"
    return cache[src]


def imagem_do_espelho(pdf: Path, jpg: Path):
    """Imagem do espelho para o visor: as folhas uma abaixo da outra."""
    tmp = jpg.with_name(jpg.stem + "-pag")
    subprocess.run(["pdftoppm", "-png", "-r", "130", str(pdf), str(tmp)], check=True)
    folhas = sorted(jpg.parent.glob(tmp.name + "-*.png"))
    ims = [Image.open(f).convert("RGB") for f in folhas]
    sep = 16
    tela = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims) + sep * (len(ims) - 1)),
                     (90, 96, 92))
    y = 0
    for im in ims:
        tela.paste(im, (0, y))
        y += im.height + sep
    tela.save(jpg, "JPEG", quality=80, optimize=True)
    for f in folhas:
        f.unlink()


def objeto_da_imagem(texto):
    """'banco: onibus (1.jpg)' -> 'onibus'."""
    t = (texto or "").strip()
    return t.split()[1] if t.startswith("banco:") and len(t.split()) > 1 else None


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--saida", type=Path, required=True,
                    help="Pasta saida/ do gerador (com propostas.json e .paginas/)")
    ap.add_argument("--banco", type=Path, default=None,
                    help="Pasta banco-de-imagens/ (padrão: ao lado da pasta saida/)")
    ap.add_argument("--out-dir", type=Path, default=SITE_DIR,
                    help="Pasta do site (recebe data/, pdfs/ e previews/)")
    args = ap.parse_args()

    arq = args.saida / "propostas.json"
    if not arq.exists():
        sys.exit(f"ERRO: {arq} não existe — rode antes gerador/gerar_cartilhas.py.")
    gerado = json.loads(arq.read_text(encoding="utf-8"))
    orgao_cfg, cmila_cfg = load_config()

    pdfs_out, data_out, previews_out = (args.out_dir / d for d in ("pdfs", "data", "previews"))
    espelhos_in, espelhos_out = args.saida / ".espelhos", args.out_dir / "espelhos"
    for pasta, padrao in ((pdfs_out, "*.pdf"), (previews_out, "*.jpg"), (espelhos_out, "*")):
        pasta.mkdir(parents=True, exist_ok=True)
        for old in pasta.glob(padrao):
            old.unlink()
    data_out.mkdir(parents=True, exist_ok=True)

    banco = args.banco or args.saida.parent / "banco-de-imagens"
    objetos = {o for o in (objeto_da_imagem(g.get("imagens")) for g in gerado["propostas"]) if o}
    fotos, avisos = publicar_imagens(objetos, banco, args.out_dir / "img") if banco.exists() else ({}, [])
    if not banco.exists():
        print(f"  (sem {banco}: projetos ficam sem fotos)")
    orgao_nomes = {}
    sem_espelho = []
    brasoes = {}

    projetos = []
    for g in gerado["propostas"]:
        nr = g["nr"]
        src = args.saida / g["pdf"]
        if not src.exists():
            avisos.append(f"{nr}: PDF da página não encontrado ({g['pdf']})")
            continue

        # Órgão gestor: coluna ODS da planilha; sem ODS, regra pela Ação.
        if g.get("ods"):
            orgao, confirmado, fonte = normalizar_ods(g["ods"], orgao_cfg), True, "planilha"
        else:
            orgao, confirmado = classify_orgao_gestor(g["acao"], g["uo"], orgao_cfg)
            fonte = "acao"
            if not confirmado:
                orgao = "NÃO CLASSIFICADO"
        _, extras = regras_por_titulo(g["titulo"], orgao_cfg)
        extra_uo = orgao_cfg.get("orgaos_adicionais_por_uo", {}).get(g["uo"])
        orgaos = [orgao]
        for e in list(extras) + ([extra_uo] if extra_uo else []):
            if e not in orgaos:
                orgaos.append(e)

        cmila = g.get("cMilA") or classify_c_mil_a(g["uf"], g["cidade"], cmila_cfg)
        if g.get("odsNome"):
            orgao_nomes.setdefault(orgao, g["odsNome"])
        foto = fotos.get(objeto_da_imagem(g.get("imagens")), {})

        shutil.copyfile(src, pdfs_out / f"{nr}.pdf")
        brasao = g.get("brasaoOm") and args.saida / g["brasaoOm"]
        brasao_url = publicar_brasao(brasao, args.out_dir / "img" / "om", brasoes) \
            if brasao and brasao.exists() else None
        subprocess.run(["pdftoppm", "-jpeg", "-jpegopt", "quality=72", "-r", "100",
                        "-singlefile", str(pdfs_out / f"{nr}.pdf"), str(previews_out / nr)],
                       check=True)
        # Versão pelo conteúdo: página alterada => URL nova (sem cache antigo).
        versao = hashlib.sha256((pdfs_out / f"{nr}.pdf").read_bytes()).hexdigest()[:12]

        # Espelho LEXOR (etl/gerar_espelhos.py): PDF A4 + imagem da 1ª folha para o visor.
        espelho = {}
        esp_src = espelhos_in / f"{nr}.pdf"
        if esp_src.exists():
            shutil.copyfile(esp_src, espelhos_out / f"{nr}.pdf")
            imagem_do_espelho(espelhos_out / f"{nr}.pdf", espelhos_out / f"{nr}.jpg")
            # versão pelo conteúdo da folha (URL nova quando o espelho muda)
            v_esp = hashlib.sha256((espelhos_out / f"{nr}.jpg").read_bytes()).hexdigest()[:12]
            espelho = {"espelhoPdfUrl": f"espelhos/{nr}.pdf?v={v_esp}",
                       "espelhoPreviewUrl": f"espelhos/{nr}.jpg?v={v_esp}"}
        elif espelhos_in.exists():
            sem_espelho.append(nr)

        projetos.append({
            "id": nr,
            "nr": nr,
            "titulo": g["titulo"],
            "objetivo": g["objetivo"],
            "cidade": g["cidade"],
            "uf": g["uf"],
            "cMilA": cmila,
            "cMilANome": cmila_cfg["nomes_completos"].get(cmila),
            "omBeneficiada": g["om"],
            "omSigla": g.get("omSigla") or g["om"],
            "omBrasao": brasao_url,
            "unidadeOrcamentaria": {"codigo": g["uo"], "nome": NOMES_UO.get(g["uo"], "")},
            "acaoOrcamentaria": g["acao"],
            "orgaoGestor": orgao,
            "orgaosGestores": orgaos,
            "orgaoGestorConfirmado": confirmado,
            "orgaoGestorFonte": fonte,
            "modalidadeAplicacao": g["modalidade"],
            "funcao": g["funcao"],
            "subfuncao": g["subfuncao"],
            "programa": g["programa"],
            "gnd3": g["gnd3"],
            "gnd4": g["gnd4"],
            "total": g["total"],
            "pdfOrigem": f"cartilha {g['uf']}",
            "pdfPaginaOriginal": g["pagina"],
            "pdfDownloadUrl": f"pdfs/{nr}.pdf?v={versao}",
            "previewUrl": f"previews/{nr}.jpg?v={versao}",
            **espelho,
            "imagens": foto.get("imagens", []),
            "imagemCartao": foto.get("cartao"),
            "imagemFoco": foto.get("foco"),
            "pendencias": g.get("pendencias", []),
        })

    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    dataset = {
        "exercicio": APP_CFG.get("exercicio"),
        "avisoEdicao": APP_CFG.get("aviso_edicao") or None,
        "geradoEm": agora,
        "fonteRepo": APP_CFG.get("repo_dados"),
        "fontes": [{"arquivo": gerado.get("planilha"), "sha": gerado.get("geradoEm")}],
        "totalProjetos": len(projetos),
        "orgaoNomes": orgao_nomes,
        "cmilaNomes": cmila_cfg["nomes_completos"],
        "projetos": projetos,
    }
    (data_out / "projects.json").write_text(
        json.dumps(dataset, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    tipos = Counter(x["tipo"] for p in projetos for x in p["pendencias"])
    report = {
        "geradoEm": agora,
        "fonte": f"gerador das cartilhas ({gerado.get('planilha')}, gerado em {gerado.get('geradoEm')})",
        "totalProjetos": len(projetos),
        "projetosComPendencias": sum(1 for p in projetos if p["pendencias"]),
        "objetosComFotos": len(fotos),
        "projetosComEspelho": sum(1 for p in projetos if p.get("espelhoPdfUrl")),
        "semEspelho": sem_espelho,
        "pendenciasPorTipo": dict(tipos),
        "foraDasCartilhas": gerado.get("fora", []),
        "avisos": avisos,
    }
    (data_out / "build_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{len(projetos)} projetos; {report['projetosComPendencias']} com pendências {dict(tipos)}")
    # Resumo por texto (ex.: quais campos não couberam), para conferir no log do build.
    for texto, n in Counter(x["texto"] for p in projetos for x in p["pendencias"]
                            if x["tipo"] not in ("brasao",)).most_common(15):
        print(f"  {n:4d}× {texto}")
    for a in avisos:
        print("  ⚠", a)
    if avisos:
        sys.exit(1)


if __name__ == "__main__":
    main()
