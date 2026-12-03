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
  site/data/build_report.json

Uso:
  python3 gerador/gerar_cartilhas.py                 # no repositório cartilhas_2028
  python3 etl/build_gerador.py --saida /caminho/cartilhas_2028/saida

Requisitos: pdftoppm (poppler-utils).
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import (APP_CFG, SITE_DIR, classify_c_mil_a, classify_orgao_gestor,  # noqa: E402
                   load_config, normalizar_ods, regras_por_titulo)

NOMES_UO = {
    "52121": "Comando do Exército",
    "52221": "Indústria de Material Bélico do Brasil",
    "52921": "Fundo do Exército",
}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--saida", type=Path, required=True,
                    help="Pasta saida/ do gerador (com propostas.json e .paginas/)")
    ap.add_argument("--out-dir", type=Path, default=SITE_DIR,
                    help="Pasta do site (recebe data/, pdfs/ e previews/)")
    args = ap.parse_args()

    arq = args.saida / "propostas.json"
    if not arq.exists():
        sys.exit(f"ERRO: {arq} não existe — rode antes gerador/gerar_cartilhas.py.")
    gerado = json.loads(arq.read_text(encoding="utf-8"))
    orgao_cfg, cmila_cfg = load_config()

    pdfs_out, data_out, previews_out = (args.out_dir / d for d in ("pdfs", "data", "previews"))
    for pasta, padrao in ((pdfs_out, "*.pdf"), (previews_out, "*.jpg")):
        pasta.mkdir(parents=True, exist_ok=True)
        for old in pasta.glob(padrao):
            old.unlink()
    data_out.mkdir(parents=True, exist_ok=True)

    projetos, avisos = [], []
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

        shutil.copyfile(src, pdfs_out / f"{nr}.pdf")
        subprocess.run(["pdftoppm", "-jpeg", "-jpegopt", "quality=72", "-r", "100",
                        "-singlefile", str(pdfs_out / f"{nr}.pdf"), str(previews_out / nr)],
                       check=True)
        # Versão pelo conteúdo: página alterada => URL nova (sem cache antigo).
        versao = hashlib.sha256((pdfs_out / f"{nr}.pdf").read_bytes()).hexdigest()[:12]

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
            "imagens": g.get("imagens"),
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
