#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera o ESPELHO LEXOR de cada proposta do app, no mesmo layout do
"Relatório de espelho de Emendas" da aba LEXOR do App Gestão A4.6
(src/components/Espelho.jsx + src/lexorUtils.js + estilos .lx-* de
src/styles.css), em PDF A4 retrato com margem de 10 mm — o mesmo que o
botão Imprimir/Salvar PDF de lá produz.

Fontes dos dados (as mesmas do A4.6):
  * planilha Propostas_2028.xlsx, aba SIOPLEx (padrão Controle LEXOR);
  * etl/config/lexor_acoes.json — aba Ações (descrição da ação, órgão, UO,
    produto, meta e Sequencial SOF), copiada do A4.6;
  * etl/config/espelho_lexor.json — cabeçalho do relatório (PLN/PLOA).

Só gera para as propostas que viraram página da cartilha (propostas.json do
gerador), que são as que aparecem no app. Saída:

  <saida>/.espelhos/<Nr Proposta>.pdf

Uso:
  python3 etl/gerar_espelhos.py --planilha dados/Propostas_2028.xlsx --saida dados/saida

Requisitos: openpyxl e Node com Playwright (Chromium), como no gerador.
"""

import argparse
import base64
import html
import json
import re
import subprocess
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

import openpyxl

ETL = Path(__file__).resolve().parent
CFG = ETL / "config"

# ---------------------------------------------------------------------------
# Leitura da planilha — mesmas correções do gerar_lexor.py do A4.6
# ---------------------------------------------------------------------------
SIGLAS = {
    "EB", "ESA", "OM", "TI", "GND", "UO", "CIA", "BC", "BI", "BIB", "RCB", "RCC",
    "SISFRON", "ASTROS", "IMBEL", "EASA", "CMS", "CML", "CMNE", "CMO", "CMA", "CMP",
    "CMSE", "CMN", "COTER", "DECEx", "DEC", "COLOG", "SEF", "DGP", "EME", "GSI",
    "PDF", "GPS", "UTI", "AMAN", "EsPCEx", "IME", "CMB", "PQRMNT", "MEM", "CIGE",
    "SIOP", "CNPJ", "PLOA", "LOA", "LDO", "PPA", "RP", "II", "III", "IV", "V",
    "VI", "VII", "VIII", "IX", "X", "XI", "XII", "1º", "2º", "3º", "4º", "5º",
}
RP_POR_TIPO = {"Emenda Individual": "6", "Emenda de Bancada": "7", "Emenda de Comissão": "8"}


def limpa(v):
    if v is None:
        return ""
    s = str(v).replace("\r", " ").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return "" if s.lower() in ("none", "nan") else s


def frase(s):
    """CAIXA ALTA -> caixa de frase, preservando siglas (igual ao A4.6)."""
    s = limpa(s)
    letras = [c for c in s if c.isalpha()]
    if not s or not letras or not all(c.isupper() for c in letras):
        return s[:1].upper() + s[1:] if s else s
    saida = []
    for tok in s.split(" "):
        nucleo = tok.strip("().,;:/-")
        if nucleo in SIGLAS or (len(nucleo) <= 4 and nucleo.isupper() and not any(c in "AEIOU" for c in nucleo)):
            saida.append(tok)
        else:
            saida.append(tok.lower())
    r = " ".join(saida)
    for i, c in enumerate(r):
        if c.isalpha():
            return r[:i] + c.upper() + r[i + 1:]
    return r


def num(v):
    if v is None or v == "":
        return 0
    if isinstance(v, (int, float)):
        return int(round(v))
    s = re.sub(r"[^\d,.-]", "", str(v)).replace(".", "").replace(",", ".")
    try:
        return int(round(float(s)))
    except ValueError:
        return 0


def cientifica(v):
    if isinstance(v, float) and (abs(v) >= 1e15 or "e+" in repr(v).lower()):
        return True
    return bool(re.search(r"\de\+\d", str(v).lower()))


def partes_fp(fp):
    """'10.52921.05.363.6112.21GN.0000' -> esfera, uo, função, ... ."""
    if isinstance(fp, (int, float)) or cientifica(fp):
        try:
            dig = f"{int(float(fp)):d}"
        except (TypeError, ValueError, OverflowError):
            return {}
        if len(dig) >= 20 and dig[:2] in ("10", "20"):
            return {"esfera": dig[:2], "uo": dig[2:7]}
        return {}
    p = [x.strip() for x in limpa(fp).split(".")]
    if len(p) < 7:
        return {}
    return {"esfera": p[0], "uo": p[1], "funcao": p[2], "subfuncao": p[3],
            "programa": p[4], "acao": p[5].upper(), "subtitulo": p[6]}


def pad(v, n, fp_val=""):
    s = limpa(v)
    if not s or cientifica(v):
        s = limpa(fp_val)
    if not s:
        return ""
    if s.replace(".", "").isdigit():
        return s.split(".")[0].zfill(n)
    return s


def classifica_tipo(t):
    t = limpa(t)
    base = unicodedata.normalize("NFKD", t.lower())
    if "bancada" in base:
        return "Emenda de Bancada"
    if "comiss" in base:
        return "Emenda de Comissão"
    if "individual" in base:
        return "Emenda Individual"
    return t


def ler_propostas(arq: Path, acoes):
    ws = openpyxl.load_workbook(arq, read_only=True, data_only=True)["SIOPLEx"]
    props = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        c = lambda i: row[i - 1] if len(row) >= i else None  # noqa: E731  (colunas 1-based, como no A4.6)
        nr = limpa(c(1))
        if nr.endswith(".0"):
            nr = nr[:-2]
        if not nr:
            continue
        fp = partes_fp(c(25))
        acao_raw = c(12)
        acao = limpa(acao_raw).upper()
        if not acao or cientifica(acao_raw):
            acao = fp.get("acao", "")
        if acao.endswith(".0"):
            acao = acao[:-2]
        tipo = classifica_tipo(c(2))
        props[nr] = {
            "nr": nr, "tipo": tipo,
            "beneficiario": limpa(c(5)) or limpa(c(20)),
            "cidade": limpa(c(6)), "uf": limpa(c(7)).upper(),
            "objeto": frase(c(8)),
            "funcao": pad(c(9), 2, fp.get("funcao")),
            "subfuncao": pad(c(10), 3, fp.get("subfuncao")),
            "programa": pad(c(11), 4, fp.get("programa")),
            "acao": acao,
            "uo": fp.get("uo") or acoes["acoes"].get(acao, {}).get("uoCod", ""),
            "esfera": fp.get("esfera", ""),
            "gnd3": num(c(13)), "gnd4": num(c(14)),
            "justificativa": frase(c(16)),
            "rp": RP_POR_TIPO.get(tipo, "6"),
        }
    return props


# ---------------------------------------------------------------------------
# montarEspelho() do A4.6 (src/lexorUtils.js)
# ---------------------------------------------------------------------------
ESFERAS = {"10": "Orçamento Fiscal", "20": "Orçamento da Seguridade Social", "30": "Orçamento de Investimento"}
FUNCOES = {"05": "Defesa Nacional"}
SUBFUNCOES = {"122": "Administração Geral", "153": "Defesa Terrestre", "301": "Atenção Básica",
              "363": "Ensino Profissional", "364": "Ensino Superior", "368": "Educação Básica",
              "572": "Desenvolvimento Tecnológico e Engenharia"}
PROGRAMAS = {"0032": "Programa de Gestão e Manutenção do Poder Executivo", "6112": "Defesa Nacional"}
GND_NOMES = {"3": "Outras Despesas Correntes", "4": "Investimentos"}
CANCELAMENTO_PADRAO = {"sequencial": "3655", "fonte": "1000", "gnd": "9", "gndNome": "Reserva de Contingência",
                       "modalidade": "99", "modalidadeNome": "A Definir", "id": "0", "rp": "2"}
SEQUENCIAL_COLETIVAS = "3656"
CNPJ_COMANDO = "Beneficiário para lançamento no SIOP - CNPJ: 00.394.452/0001-03 - Comando do Exército"


def moeda(v):
    return f"{int(v or 0):,}".replace(",", ".")


def com_descricao(codigo, tabela):
    if not codigo:
        return ""
    d = tabela.get(codigo)
    return f"{codigo} - {d}" if d else str(codigo)


def montar_espelho(p, acoes):
    acao = acoes["acoesPorUo"].get(f"{p['acao']}|{p['uo']}") or acoes["acoes"].get(p["acao"]) or {}
    uo_cod = p["uo"] or acao.get("uoCod", "")
    uo_nome = acoes["uos"].get(uo_cod) or acao.get("uoNome", "")
    linhas = [{"gnd": g, "nome": GND_NOMES[g], "valor": p["gnd" + g]} for g in ("3", "4") if p["gnd" + g]]
    total = p["gnd3"] + p["gnd4"]
    funcional = ".".join(x for x in (p["funcao"], p["subfuncao"], p["programa"], p["acao"]) if x) + \
        ("." if p["acao"] else "")
    local = "/".join(x for x in (p["cidade"], p["uf"]) if x)
    justificativa = "\n".join(x for x in (
        CNPJ_COMANDO,
        f"Organização Militar Beneficiária: {p['beneficiario'] or '—'}" + (f" - {local}" if local else ""),
        p["justificativa"]) if x)
    ementa = " – ".join([
        "Exército Brasileiro", p["tipo"] or "Emenda", p["uf"] or "—",
        f"{acao.get('descricao') or '—'} na (o) {p['beneficiario'] or '—'}, no município de {p['cidade'] or '—'}"
        f" - Unidade Orçamentária: {uo_cod or '—'} - {uo_nome or '—'} - {p['uf'] or '—'}. {p['objeto'] or ''}",
    ]).strip()
    coletiva = p["rp"] in ("7", "8")
    produto = acao.get("produto")
    return {
        "ementa": ementa,
        "sequencial": acao.get("seq", ""),
        "esfera": com_descricao(p["esfera"], ESFERAS),
        "orgao": f"{acao.get('orgaoCod') or '52000'} - {acao.get('orgaoNome') or 'Ministério da Defesa'}",
        "unidade": f"{uo_cod} - {uo_nome}" if uo_cod else "",
        "funcional": funcional,
        "funcao": com_descricao(p["funcao"], FUNCOES),
        "subfuncao": com_descricao(p["subfuncao"], SUBFUNCOES),
        "programa": com_descricao(p["programa"], PROGRAMAS),
        "acaoTexto": re.sub(r" - $", "", f"{p['acao']} - {acao.get('descricao', '')}") if p["acao"] else "",
        "subtitulo": acao.get("subtitulo") or "XXXX",
        "descricaoSubtitulo": p["objeto"],
        "produto": f"{produto} ({acao.get('unidade') or 'unidade'})" if produto and produto != "-" else "",
        "meta": str(acao.get("meta") or "1"),
        "linhas": linhas, "total": total, "rp": p["rp"] or "6",
        "cancelamento": dict(CANCELAMENTO_PADRAO, **({"sequencial": SEQUENCIAL_COLETIVAS} if coletiva else {}),
                             valor=total),
        "justificativa": justificativa,
        "autor": "",  # o app não tem a prospecção de parlamentares: sai "a definir", como no A4.6
        "nrProposta": p["nr"],
    }


# ---------------------------------------------------------------------------
# HTML — mesma marcação do Espelho.jsx e mesmos estilos (.lx-*) do A4.6
# ---------------------------------------------------------------------------
CSS = """
@font-face { font-family: "Segoe UI"; font-weight: 400; src: local("Segoe UI"), url(FONTE_400) format("woff2"); }
@font-face { font-family: "Segoe UI"; font-weight: 700; src: local("Segoe UI Bold"), url(FONTE_700) format("woff2"); }
@page { size: A4 portrait; margin: 10mm; }
html, body { margin: 0; background: #fff; }
.espelho-folha {
  background: #fff; color: #000;
  font-family: "Segoe UI", Arial, Helvetica, sans-serif; font-size: 11px; line-height: 1.3;
  width: 100%; margin: 0; padding: 0;
}
.lx-topo { display: flex; gap: 16px; align-items: flex-start; }
.lx-brasao { width: 62px; height: auto; flex-shrink: 0; margin-top: 2px; }
.lx-topo-txt { flex: 1; font-size: 11.5px; line-height: 1.85; padding-top: 2px; }
.lx-aviso {
  width: 268px; flex-shrink: 0; border: 1px solid #000; background: #F3F3F3;
  color: #C00000; font-family: Georgia, "Times New Roman", serif;
  font-size: 10.5px; line-height: 1.35; text-align: justify; padding: 6px 9px;
}
.lx-titulo { font-size: 14.5px; font-weight: 700; margin: 8px 0 4px; }
.lx-regua { border-top: 2.5px solid #000; margin-bottom: 5px; }
.lx-campo { margin-bottom: 4px; }
.lx-rot { font-size: 9.5px; letter-spacing: 0.01em; color: #111; margin-bottom: 1px; display: flex; align-items: center; gap: 5px; }
.lx-valor {
  background: #EDEDED; border-top: 1px dotted #9a9a9a; border-bottom: 1px dotted #9a9a9a;
  padding: 2px 5px; min-height: 17px; font-size: 11px; white-space: pre-wrap; word-break: break-word;
}
.lx-negrito { font-weight: 700; }
.lx-w100 { width: 100%; }
.lx-flex { flex: 1; min-width: 0; }
.lx-row { display: flex; gap: 14px; align-items: flex-start; }
.lx-recuo { padding-left: 16px; }
.lx-produto { margin-top: 10px; }
.lx-secao { font-size: 11.5px; font-weight: 700; margin: 12px 0 5px; display: flex; align-items: center; gap: 6px; }
.lx-fp { display: flex; align-items: center; gap: 22px; margin: 6px 0 3px; }
.lx-fp-rot { font-size: 11.5px; font-weight: 700; }
.lx-fp-valor { width: 240px; text-align: center; }
.lx-moeda-rot { text-align: right; font-size: 9.5px; font-style: italic; padding-right: 2px; }
.lx-tabela { width: 100%; border-collapse: collapse; font-size: 10.5px; }
.lx-tabela th { font-weight: 400; font-size: 9.5px; text-align: left; padding: 0 5px 2px; border: none; white-space: nowrap; }
.lx-tabela td {
  background: #EDEDED; border-top: 1px dotted #9a9a9a; border-bottom: 1px dotted #9a9a9a;
  padding: 2px 5px; height: 17px;
}
.lx-tabela .lx-cod { width: 1%; white-space: nowrap; font-size: 9.5px; }
.lx-th-rp, .lx-th-id { width: 26px; text-align: center !important; }
.lx-th-val { width: 110px; text-align: right !important; }
.lx-th-seq { width: 76px; }
.lx-th-fonte { width: 46px; }
.lx-num { text-align: right; white-space: nowrap; }
.lx-vazio { color: #7a7a7a; font-style: italic; text-align: center; }
.lx-total {
  display: flex; align-items: center; justify-content: flex-end; gap: 10px; margin-top: 2px;
  border-top: 1.5px solid #000; padding-top: 3px; font-size: 11px; font-weight: 700;
}
.lx-total .lx-valor { width: 110px; }
.lx-just { margin-bottom: 4px; }
.lx-autor-row { margin-top: 8px; }
.lx-rodape {
  display: flex; justify-content: space-between; align-items: center;
  border-top: 2.5px solid #000; margin-top: 26px; padding-top: 4px;
  font-family: Georgia, "Times New Roman", serif; font-size: 10.5px;
}
.lx-valor, .lx-tabela td, .lx-aviso { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
"""


def css_com_fontes():
    """O A4.6 usa Segoe UI (Windows). No servidor de build entra a Selawik, a
    versão livre da Microsoft com as mesmas medidas (etl/assets/fontes)."""
    pasta = ETL / "assets" / "fontes"
    uri = lambda arq: "data:font/woff2;base64," + base64.b64encode((pasta / arq).read_bytes()).decode()  # noqa: E731
    return CSS.replace("FONTE_400", uri("selawk.woff2")).replace("FONTE_700", uri("selawkb.woff2"))


def e(s):
    return html.escape(str(s or ""))


def campo(rotulo, valor, largura=None, classe="", negrito=False):
    st = f' style="width:{largura}"' if largura else ""
    rot = f'<div class="lx-rot">{e(rotulo)}</div>' if rotulo else ""
    val = e(valor) if valor else "&nbsp;"
    return (f'<div class="lx-campo {classe}"{st}>{rot}'
            f'<div class="lx-valor {"lx-negrito" if negrito else ""}">{val}</div></div>')


def html_espelho(x, cab, brasao_uri, emissao, css):
    linhas = "".join(
        f'<tr><td class="lx-cod">{l["gnd"]}</td><td>{e(l["nome"])}</td><td class="lx-cod">90</td>'
        f'<td>Aplicações Diretas</td><td class="lx-cod">{e(x["rp"])}</td>'
        f'<td class="lx-num">{moeda(l["valor"])}</td></tr>' for l in x["linhas"]) or \
        '<tr><td colspan="6" class="lx-vazio">sem valores lançados na planilha</td></tr>'
    c = x["cancelamento"]
    total = f'<div class="lx-total"><span>TOTAL:</span><div class="lx-valor lx-negrito lx-num">{moeda(x["total"])}</div></div>'
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Espelho LEXOR — proposta {e(x["nrProposta"])}</title><style>{css}</style></head><body>
<div class="espelho-folha lx">
 <div class="lx-topo">
  <img src="{brasao_uri}" class="lx-brasao" alt="Brasão de Armas da República Federativa do Brasil">
  <div class="lx-topo-txt"><div>{e(cab["orgao"])}</div><div>{e(cab["comissao"])}</div>
   <div>{e(cab["sistema"])}</div><div>{e(cab["projeto"])}</div></div>
  <div class="lx-aviso">{e(cab["aviso"])}</div>
 </div>
 <h1 class="lx-titulo">{e(cab["titulo"])}</h1>
 <div class="lx-regua"></div>
 {campo("EMENTA", x["ementa"], classe="lx-w100")}
 <div class="lx-row">{campo("SEQUENCIAL SOF", x["sequencial"], largura="30%")}{campo("ESFERA ORÇAMENTÁRIA", x["esfera"], classe="lx-flex")}</div>
 <h2 class="lx-secao">ACRÉSCIMOS À PROGRAMAÇÃO</h2>
 <div class="lx-row">{campo("ÓRGÃO ORÇAMENTÁRIO", x["orgao"], largura="50%")}{campo("UNIDADE ORÇAMENTÁRIA", x["unidade"], classe="lx-flex")}</div>
 <div class="lx-fp"><span class="lx-fp-rot">FUNCIONAL PROGRAMÁTICA</span>
  <div class="lx-valor lx-negrito lx-fp-valor">{e(x["funcional"]) or "&nbsp;"}</div></div>
 <div class="lx-recuo">
  <div class="lx-row">{campo("FUNÇÃO", x["funcao"], largura="50%")}{campo("SUBFUNÇÃO", x["subfuncao"], classe="lx-flex")}</div>
  {campo("PROGRAMA", x["programa"], classe="lx-w100")}
  {campo("AÇÃO", x["acaoTexto"], classe="lx-w100")}
  {campo("SUBTÍTULO", x["subtitulo"], classe="lx-w100")}
  {campo("DESCRIÇÃO DO SUBTÍTULO", x["descricaoSubtitulo"], classe="lx-w100")}
 </div>
 <div class="lx-row lx-produto">{campo("ESPECIFICAÇÃO DO PRODUTO / UNIDADE DE MEDIDA", x["produto"], classe="lx-flex")}{campo("META", x["meta"], largura="120px")}</div>
 <div class="lx-moeda-rot">em R$ 1,00</div>
 <table class="lx-tabela"><thead><tr><th class="lx-th-gnd" colspan="2">GND</th><th colspan="2">MODALIDADE DE APLICAÇÃO</th>
  <th class="lx-th-rp">RP</th><th class="lx-th-val">ACRÉSCIMO</th></tr></thead><tbody>{linhas}</tbody></table>
 {total}
 <h2 class="lx-secao">CANCELAMENTOS COMPENSATÓRIOS</h2>
 <div class="lx-moeda-rot">em R$ 1,00</div>
 <table class="lx-tabela"><thead><tr><th class="lx-th-seq">SEQUENCIAL</th><th class="lx-th-fonte">FONTE</th>
  <th class="lx-th-gnd" colspan="2">GND</th><th colspan="2">MODALIDADE DE APLICAÇÃO</th><th class="lx-th-id">ID</th>
  <th class="lx-th-rp">RP</th><th class="lx-th-val">CANCELAMENTO</th></tr></thead>
 <tbody><tr><td class="lx-cod">{c["sequencial"]}</td><td class="lx-cod">{c["fonte"]}</td><td class="lx-cod">{c["gnd"]}</td>
  <td>{e(c["gndNome"])}</td><td class="lx-cod">{c["modalidade"]}</td><td>{e(c["modalidadeNome"])}</td>
  <td class="lx-cod">{c["id"]}</td><td class="lx-cod">{c["rp"]}</td><td class="lx-num">{moeda(c["valor"])}</td></tr></tbody></table>
 {total}
 <h2 class="lx-secao">JUSTIFICATIVA</h2>
 <div class="lx-valor lx-just">{e(x["justificativa"])}</div>
 <div class="lx-row lx-autor-row">{campo("AUTOR", x["autor"] or "a definir", classe="lx-flex")}</div>
 <div class="lx-row">{campo("Nº PROPOSTA", x["nrProposta"] or "—", classe="lx-flex")}</div>
 <div class="lx-rodape"><span>Emissão: {e(emissao)}</span><span class="lx-pagina">Página 1 de 1</span></div>
</div></body></html>"""


RENDER_JS = r"""
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const lista = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const b = await chromium.launch();
  const p = await b.newPage();
  for (const n of lista) {
    await p.goto('file://' + n + '.html', { waitUntil: 'load' });
    await p.evaluate(() => document.fonts.ready);
    await p.pdf({ path: n + '.pdf', format: 'A4', printBackground: true, preferCSSPageSize: true });
  }
  await b.close();
})();
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--planilha", type=Path, required=True, help="Propostas_2028.xlsx (aba SIOPLEx)")
    ap.add_argument("--saida", type=Path, required=True, help="Pasta saida/ do gerador (com propostas.json)")
    ap.add_argument("--nr", nargs="*", help="Só estas propostas (para teste)")
    a = ap.parse_args()

    acoes = json.loads((CFG / "lexor_acoes.json").read_text(encoding="utf-8"))
    cab = json.loads((CFG / "espelho_lexor.json").read_text(encoding="utf-8"))["cabecalho"]
    ano = json.loads((CFG / "app.json").read_text(encoding="utf-8"))["exercicio"]  # ano de referência do PLOA
    cab = {k: str(v).replace("{ano}", str(ano)) for k, v in cab.items()}
    props = ler_propostas(a.planilha, acoes)
    arq = a.saida / "propostas.json"
    nrs = a.nr or [g["nr"] for g in json.loads(arq.read_text(encoding="utf-8"))["propostas"]]

    destino = a.saida.resolve() / ".espelhos"
    destino.mkdir(parents=True, exist_ok=True)
    for old in destino.glob("*"):
        old.unlink()
    brasao = "data:image/png;base64," + base64.b64encode((ETL / "assets" / "brasao-republica.png").read_bytes()).decode()
    # Emissão no horário de Brasília (o A4.6 usa a hora em que o espelho é aberto).
    emissao = (datetime.now(timezone.utc) - timedelta(hours=3)).strftime("%d/%m/%Y, %H:%M")

    css = css_com_fontes()
    bases, faltam = [], []
    for nr in nrs:
        p = props.get(nr)
        if not p:
            faltam.append(nr)
            continue
        base = destino / nr
        base.with_suffix(".html").write_text(html_espelho(montar_espelho(p, acoes), cab, brasao, emissao, css),
                                             encoding="utf-8")
        bases.append(str(base))
    js, lst = destino / "render.js", destino / "lista.json"
    js.write_text(RENDER_JS)
    lst.write_text(json.dumps(bases))
    subprocess.run(["node", str(js), str(lst)], check=True, cwd=destino)
    for f in [js, lst, *destino.glob("*.html")]:
        f.unlink()
    print(f"Espelhos LEXOR: {len(bases)} PDFs em {destino}")
    for nr in faltam:
        print(f"  ⚠ {nr}: proposta não encontrada na planilha — sem espelho")


if __name__ == "__main__":
    main()
