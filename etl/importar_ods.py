#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Importa o ÓRGÃO GESTOR (coluna ODS) da planilha de controle das propostas
(ex.: Controle_LEXOR.xlsx, aba SIOPLEx) para etl/config/ods_planilha.json.

Como funciona:
  1. Lê as páginas das cartilhas (mesma extração do build.py).
  2. Lê a planilha e considera só as propostas com
     "Status Proposta" = "Aguardando Cadastramento" (as que viram página).
  3. Casa cada página com uma linha da planilha (UF, título x Objeto,
     objetivo x Justificativa, OM x Beneficiário, cidade, ação e valores),
     uma linha para cada página.
  4. Grava, para cada página casada, apenas a chave impressa na própria
     página (UF, cidade, ação, total, título) e o ODS.

A planilha NÃO é copiada para o repositório: o JSON gerado contém só dados
já publicados nas cartilhas mais o órgão gestor. Rode de novo sempre que a
planilha ou as cartilhas mudarem e faça commit de etl/config/ods_planilha.json.

Uso:
  python3 etl/importar_ods.py --planilha Controle_LEXOR.xlsx --local-dir /caminho/cartilhas
  python3 etl/importar_ods.py --planilha Controle_LEXOR.xlsx      # baixa as cartilhas

Requisitos: os do build.py e openpyxl.
"""

import argparse
import difflib
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402  (mesma extração de páginas do build)

STATUS_IMPRESSO = "Aguardando Cadastramento"
SAIDA = build.CONFIG_DIR / "ods_planilha.json"
_ACAO_RE = re.compile(r"^[0-9A-Z]{4}$")
_FUNCIONAL_RE = re.compile(r"^\d+\.\d+\.\d+\.\d+\.\d+\.([0-9A-Z]{4})")


def norm(x):
    s = str(x or "").replace("“", '"').replace("”", '"').replace("–", "-")
    return re.sub(r"\s+", " ", build.strip_accents(s).upper()).strip()


def num(x):
    try:
        return round(float(x), 2)
    except (TypeError, ValueError):
        return None


def ler_planilha(caminho: Path, aba: str | None):
    wb = load_workbook(caminho, read_only=True, data_only=True)
    ws = wb[aba] if aba else wb.worksheets[0]
    linhas = ws.iter_rows(values_only=True)
    cab = [str(c).strip() if c is not None else "" for c in next(linhas)]
    obrig = ["Status Proposta", "Estado", "Cidade", "Objeto", "Ação",
             "Valor Total", "ODS"]
    faltam = [c for c in obrig if c not in cab]
    if faltam:
        sys.exit(f"ERRO: colunas ausentes na planilha: {', '.join(faltam)}")
    regs = []
    for valores in linhas:
        r = dict(zip(cab, valores))
        if str(r.get("Status Proposta") or "").strip() != STATUS_IMPRESSO:
            continue
        acao = str(r.get("Ação") or "").strip()
        if not _ACAO_RE.match(acao):
            # O Excel converte códigos como "2E74" em número (2E+74):
            # recupera a ação pela Funcional Programática.
            m = _FUNCIONAL_RE.match(str(r.get("Funcional Programática") or ""))
            acao = m.group(1) if m else acao
        r["_acao"] = acao
        regs.append(r)
    return regs


def pontuar(p, r):
    sim = lambda a, b: difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()
    t = sim(p["titulo"], r.get("Objeto"))
    s = 3 * t
    s += 2 * sim(p["objetivo"], r.get("Justificativa do Objeto"))
    s += 1.5 * sim(p["omBeneficiada"], r.get("Beneficiário"))
    s += 1.5 * (norm(p["cidade"]) == norm(r.get("Cidade")))
    s += 1.5 * (p["acaoOrcamentaria"] == r["_acao"])
    s += 2 * (p["total"] == num(r.get("Valor Total")))
    s += 1 * ((p["gnd3"] or 0) == (num(r.get("Valor GND3")) or 0))
    s += 1 * ((p["gnd4"] or 0) == (num(r.get("Valor GND4")) or 0))
    return s, t


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--planilha", type=Path, required=True)
    ap.add_argument("--aba", default=None, help="Aba da planilha (padrão: a primeira)")
    ap.add_argument("--repo", default=build.DEFAULT_REPO)
    ap.add_argument("--local-dir", type=Path, default=None)
    ap.add_argument("--cache-dir", type=Path, default=build.BASE_DIR / ".cache")
    ap.add_argument("--min-pontos", type=float, default=8.0,
                    help="Pontuação mínima para aceitar um par (máx. 13,5)")
    args = ap.parse_args()

    files = (build.local_pdfs(args.local_dir) if args.local_dir
             else build.download_pdfs(args.repo, args.cache_dir))
    paginas, avisos = [], []
    for f in files:
        for n, texto in enumerate(build.extract_pages_text(f["path"]), start=1):
            campos = build.parse_page(texto, avisos, f"{f['name']} p.{n}")
            if campos:
                campos["_ctx"] = f"{f['name']} p.{n}"
                paginas.append(campos)
    regs = ler_planilha(args.planilha, args.aba)
    print(f"{len(paginas)} páginas nas cartilhas; {len(regs)} propostas "
          f"'{STATUS_IMPRESSO}' na planilha.")

    por_uf = defaultdict(list)
    for i, r in enumerate(regs):
        por_uf[str(r.get("Estado") or "").strip()].append(i)
    candidatos = []
    for j, p in enumerate(paginas):
        for i in por_uf.get(p["uf"], []):
            s, t = pontuar(p, regs[i])
            if s >= args.min_pontos and t >= 0.5:
                candidatos.append((s, j, i))
    candidatos.sort(reverse=True)
    par, usadas = {}, set()
    for s, j, i in candidatos:
        if j in par or i in usadas:
            continue
        par[j] = i
        usadas.add(i)

    mapa, conflitos = {}, []
    for j, i in sorted(par.items()):
        chave = build.chave_projeto(paginas[j])
        ods = re.sub(r"\s+", " ", str(regs[i].get("ODS") or "")).strip()
        if not ods:
            continue
        if chave in mapa and mapa[chave] != ods:
            conflitos.append(paginas[j]["_ctx"])
        mapa.setdefault(chave, ods)
    sem_par = [paginas[j]["_ctx"] for j in range(len(paginas)) if j not in par]

    dados = {
        "_comentario": "Gerado por etl/importar_ods.py — não edite à mão. "
                       "Chave = UF|CIDADE|AÇÃO|TOTAL|TÍTULO impressos na página; "
                       "ods = coluna ODS da planilha de controle.",
        "geradoEm": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "planilha": args.planilha.name,
        "statusConsiderado": STATUS_IMPRESSO,
        "totalPaginas": len(paginas),
        "paginasComOds": len(paginas) - len(sem_par),
        "projetos": [{"chave": k, "ods": v} for k, v in sorted(mapa.items())],
    }
    with open(SAIDA, "w", encoding="utf-8") as out:
        json.dump(dados, out, ensure_ascii=False, indent=1)
        out.write("\n")

    print(f"{len(par)} páginas casadas; {len(sem_par)} sem par (ficam com a regra pela Ação).")
    print("ODS:", dict(Counter(e["ods"] for e in dados["projetos"]).most_common()))
    for c in sem_par:
        print("  sem par:", c)
    for c in conflitos:
        print("  ⚠ mesma chave com ODS diferentes:", c)
    print(f"Gravado: {SAIDA}")


if __name__ == "__main__":
    main()
