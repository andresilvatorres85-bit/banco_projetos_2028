#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera os MODELOS DA PÁGINA DE PROJETO da cartilha do PLOA 2028 em IDML
(InDesign Markup Language), editáveis no Adobe InDesign, e prévias HTML com
o mesmo layout.

  python3 cartilha/gerar_modelo_pagina.py                       # gera os 3 .idml
  python3 cartilha/gerar_modelo_pagina.py --previas pasta/ --imagens imgs/

Modelos:
  A  Institucional  — evolução do primeiro modelo, com cabeçalho claro.
  B  Editorial      — foto sangrada em meia página, título grande e o valor
                      total como número de impacto.
  C  Painel         — faixa diagonal com o valor total, tira de 3 fotos e
                      dados em blocos tipo infográfico.

Todos usam a mesma paleta de BAIXA CARGA DE TINTA: fundos claros ou tintas
suaves; cores médias só em blocos pequenos; tons escuros apenas em texto.

Cada IDML abre no InDesign (Arquivo > Abrir) como documento novo; salve como
.indd. Traz página A4 paisagem com sangria de 3 mm, réguas em mm, camadas
"Fundo", "Imagens" e "Textos", amostras CMYK e estilos de parágrafo "EB",
molduras nomeadas e com Rótulo de Script igual à coluna da planilha de
controle que as alimenta, e número de página automático.
"""

import argparse
import copy
import html
import unicodedata
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

MM = 72 / 25.4
PAGE_W, PAGE_H = 297.0, 210.0
BLEED = 3.0
MARGEM = 12.0
DOM = "18.0"
L, R = MARGEM, PAGE_W - MARGEM

# ---------------------------------------------------------------------------
# Paleta de baixa carga de tinta (CMYK para impressão; RGB só para a prévia)
# TAC = soma C+M+Y+K. Áreas grandes só com TAC baixo.
# ---------------------------------------------------------------------------
CORES = {
    "EB Verde":          ((80, 25, 70, 10), "#2f7c5a"),   # TAC 185 — texto e detalhes
    "EB Verde Médio":    ((65, 10, 55, 0),  "#4fa57f"),   # TAC 130 — blocos pequenos
    "EB Verde Claro":    ((12, 0, 10, 0),   "#e3f0e8"),   # TAC 22  — fundos
    "EB Verde Bandeira": ((90, 5, 100, 0),  "#159a48"),   # filetes
    "EB Ouro":           ((0, 25, 90, 0),   "#f2bd2c"),   # TAC 115
    "EB Ouro Claro":     ((0, 6, 30, 0),    "#fcefc6"),   # TAC 36  — fundos
    "EB Azul":           ((90, 55, 0, 0),   "#2368b0"),   # filetes e detalhes
    "EB Azul Claro":     ((15, 5, 0, 0),    "#dceaf6"),   # TAC 20  — fundos
    "EB Areia":          ((3, 4, 12, 0),    "#f7f3e6"),   # TAC 19  — fundos
    "EB Texto":          ((70, 50, 60, 55), "#25342d"),   # só texto
    "EB Cinza":          ((45, 30, 40, 5),  "#7a857e"),   # texto secundário
}
RGB = {k: v[1] for k, v in CORES.items()}
RGB["Paper"] = "#ffffff"

# ---------------------------------------------------------------------------
# Estilos de parágrafo: fonte, estilo, corpo, entrelinha, cor, alinhamento, extras
# (Montserrat e Calibri já são usadas nas cartilhas)
# ---------------------------------------------------------------------------
CAIXA = {"Capitalization": "AllCaps"}
ESTILOS_BASE = {
    "EB Chamada":        ("Montserrat", "SemiBold", 7.5, 9, "EB Azul", "LeftAlign", {"Tracking": 150, **CAIXA}),
    "EB Título":         ("Montserrat", "Bold", 18, 20.5, "EB Verde", "LeftAlign", {"Hyphenation": "false", **CAIXA}),
    "EB Título Longo":   ("Montserrat", "Bold", 15, 17, "EB Verde", "LeftAlign", {"Hyphenation": "false", **CAIXA}),
    "EB Município":      ("Montserrat", "SemiBold", 9, 11, "EB Texto", "LeftAlign", {"Tracking": 40, **CAIXA}),
    "EB Selo PLOA":      ("Montserrat", "SemiBold", 7, 8.5, "EB Texto", "CenterAlign", {"Tracking": 300}),
    "EB Selo Ano":       ("Montserrat", "ExtraBold", 22, 22, "EB Texto", "CenterAlign", {}),
    "EB Rótulo":         ("Montserrat", "Bold", 7.5, 9, "EB Verde", "LeftAlign", {"Tracking": 120, **CAIXA}),
    "EB Objetivo":       ("Calibri", "Regular", 11, 13.5, "EB Texto", "LeftJustified", {"Hyphenation": "false"}),
    "EB OM":             ("Montserrat", "SemiBold", 9, 11, "EB Texto", "LeftAlign", {"Hyphenation": "false"}),
    "EB Célula Rótulo":  ("Montserrat", "SemiBold", 6.5, 8, "EB Cinza", "LeftAlign", {"Tracking": 80, "SpaceAfter": 1.5, **CAIXA}),
    "EB Célula Valor":   ("Montserrat", "Bold", 12, 14, "EB Texto", "LeftAlign", {}),
    "EB Célula Valor Menor": ("Montserrat", "Bold", 9, 11, "EB Texto", "LeftAlign", {"Hyphenation": "false"}),
    "EB Total Rótulo":   ("Montserrat", "Bold", 7.5, 9, "Paper", "LeftAlign", {"Tracking": 150, "SpaceAfter": 1, **CAIXA}),
    "EB Total Valor":    ("Montserrat", "ExtraBold", 20, 22, "Paper", "LeftAlign", {}),
    "EB Legenda Imagem": ("Calibri", "Italic", 7, 8.5, "EB Cinza", "RightAlign", {}),
    "EB Rodapé Forte":   ("Montserrat", "Bold", 7.5, 9, "EB Verde", "LeftAlign", {"Tracking": 60, **CAIXA}),
    "EB Rodapé":         ("Calibri", "Italic", 7.5, 9, "EB Cinza", "LeftAlign", {}),
    "EB Rodapé Centro":  ("Montserrat", "Medium", 7, 9, "EB Cinza", "CenterAlign", {"Tracking": 40}),
    "EB Nº Página":      ("Montserrat", "Bold", 11, 13, "Paper", "CenterAlign", {}),
}
PAGINA = "\x00PAGINA\x00"


def estilos(**trocas):
    """Cópia dos estilos-base com ajustes: nome=(campo=valor, ...) ou tupla nova."""
    est = copy.deepcopy(ESTILOS_BASE)
    campos = ["fonte", "estilo", "corpo", "entre", "cor", "alin", "extra"]
    # nomes de argumento passam por NFKC no Python ("º" vira "o"): compara normalizado
    por_nfkc = {unicodedata.normalize("NFKC", k): k for k in est}
    for nome, val in trocas.items():
        nome = nome.replace("_", " ")
        nome = por_nfkc.get(unicodedata.normalize("NFKC", nome), nome)
        if isinstance(val, tuple):
            est[nome] = val
        else:
            atual = list(est[nome])
            for k, v in val.items():
                atual[campos.index(k)] = v
            est[nome] = tuple(atual)
    return est


# Texto de exemplo (projeto real da cartilha do Acre) e colunas da planilha
EX = {
    "titulo": "Ônibus e equipamentos de apoio",
    "municipio": "Município: Cruzeiro do Sul - AC",
    "objetivo": ("Apoiar o transporte dos militares da Unidade para missões e realização de "
                 "Ações Cívico-Sociais (ACISO) ou em ações junto à Defesa Civil."),
    "om": ("Comando de Fronteira Juruá / 61º Batalhão de Infantaria de Selva "
           "(Cmdo Fron Juruá / 61º BIS)"),
    "uo": "52121 - Comando do Exército", "acao": "21A0", "mod": "90",
    "funcao": "05", "subfuncao": "153", "programa": "6112",
    "gnd3": "-", "gnd4": "R$ 982.000,00", "total": "R$ 982.000,00",
    "funcional": "10.52121.05.153.6112.21A0.0000",
}
COL = {"titulo": "Objeto", "municipio": "Cidade + Estado", "objetivo": "Justificativa do Objeto",
       "om": "Beneficiário", "uo": "Funcional Programática (UO)", "acao": "Ação",
       "mod": "(fixo: 90)", "funcao": "Função", "subfuncao": "Subfunção", "programa": "Programa",
       "gnd3": "Valor GND3", "gnd4": "Valor GND4", "total": "Valor Total",
       "funcional": "Funcional Programática"}


# Construtores de elementos (medidas em mm, origem no canto superior esquerdo)
def forma(nome, x, y, w, h, fill=None, stroke=None, peso=0, raio=0, camada="Fundo"):
    return {"tipo": "forma", "nome": nome, "camada": camada, "pts": _ret(x, y, w, h),
            "fill": fill, "stroke": stroke, "peso": peso, "raio": raio}


def poligono(nome, pts, fill, camada="Fundo"):
    return {"tipo": "forma", "nome": nome, "camada": camada, "pts": pts,
            "fill": fill, "stroke": None, "peso": 0, "raio": 0}


def imagem(nome, x, y, w, h, rotulo, arq, raio=0, borda=0, escudo=False):
    return {"tipo": "imagem", "nome": nome, "pts": _escudo(x, y, w, h) if escudo else _ret(x, y, w, h),
            "rotulo": rotulo, "arq": arq, "raio": 0 if escudo else raio, "borda": borda, "escudo": escudo}


# Moldura em forma de ESCUDO para os brasões do C Mil A e das OM: topo e
# laterais retos e base curva em ponta (curvas de Bézier medidas nos brasões
# das cartilhas). Recorta a imagem pelo contorno do brasão, sem mostrar as
# pontas retas do arquivo sobre fundos coloridos. Cada ponto é
# (x, y, entrada_x, entrada_y, saída_x, saída_y), em frações da caixa.
ESCUDO = [
    (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    (1.0, 0.0, 1.0, 0.0, 1.0, 0.0),
    (1.0, 0.68, 1.0, 0.68, 1.0, 0.87),
    (0.5, 1.0, 0.72, 0.99, 0.28, 0.99),
    (0.0, 0.68, 0.0, 0.87, 0.0, 0.68),
]


def _escudo(x, y, w, h, folga=0.005):
    """Escudo levemente recolhido (folga) para não mostrar o fundo da imagem."""
    fx = lambda v: x + w * (folga + v * (1 - 2 * folga))
    fy = lambda v: y + h * (folga + v * (1 - 2 * folga))
    return [(fx(a), fy(b), fx(c), fy(d), fx(e), fy(f)) for a, b, c, d, e, f in ESCUDO]


def _bezier_poligono(pts, passos=16):
    """Amostra o caminho (com curvas) em pontos, para o clip-path da prévia."""
    def pt(p):
        return (p[0], p[1], p[2], p[3], p[4], p[5]) if len(p) == 6 else (p[0], p[1], p[0], p[1], p[0], p[1])
    P = [pt(p) for p in pts]
    out = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        p0, p1, p2, p3 = (a[0], a[1]), (a[4], a[5]), (b[2], b[3]), (b[0], b[1])
        for k in range(passos):
            t = k / passos
            u = 1 - t
            out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                        u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def texto(nome, x, y, w, h, pars, fill=None, raio=0, inset=0, valign="TopAlign", rotulo=None):
    return {"tipo": "texto", "nome": nome, "pts": _ret(x, y, w, h), "pars": pars,
            "fill": fill, "raio": raio, "inset": inset, "valign": valign, "rotulo": rotulo}


def _ret(x, y, w, h):
    return [(x, y), (x, y + h), (x + w, y + h), (x + w, y)]


def celula(nome, x, y, w, h, rot, chave, valor_est="EB Célula Valor", **kw):
    return texto(f"Célula {nome}", x, y, w, h, [("EB Célula Rótulo", rot), (valor_est, EX[chave])],
                 rotulo=COL[chave], **kw)


def tricolor_h(y, h, x0=-BLEED, x1=PAGE_W + BLEED, cortes=(170, 240)):
    a, b = cortes
    return [forma("Filete verde", x0, y, a - x0, h, "EB Verde Bandeira"),
            forma("Filete ouro", a, y, b - a, h, "EB Ouro"),
            forma("Filete azul", b, y, x1 - b, h, "EB Azul")]


# ---------------------------------------------------------------------------
# MODELO A — Institucional (evolução do primeiro modelo, cabeçalho claro)
# ---------------------------------------------------------------------------
def modelo_a():
    D, W = 158.0, R - 158.0
    G = 1.5
    c3, c2 = (W - 2 * G) / 3, (W - G) / 2
    cel = dict(fill="EB Areia", raio=1.5, inset=2.5, valign="CenterAlign")
    el = [
        forma("Faixa do cabeçalho", -BLEED, -BLEED, PAGE_W + 2 * BLEED, 42 + BLEED, "EB Verde Claro"),
        *tricolor_h(42, 1.6),
        forma("Selo PLOA", 250, 10, 35, 21, "EB Ouro", raio=2.5),
        forma("Cartão da OM", D, 87, W, 19, "EB Verde Claro", raio=2),
        forma("Fio do rodapé", L, 188, R - L, 0.35, "EB Ouro"),
        *tricolor_h(207.6, 2.4 + BLEED),
        forma("Marcador da página", 271, 190.5, 14, 14, "EB Verde Médio", raio=2),
        imagem("Logo do C Mil A", L, 8, 19, 26, "Cmdo Mil Área (logo)", "cmila.png", escudo=True),
        imagem("Foto 1 (destaque)", L, 51, 138, 78, "Foto 1", "foto1.png", raio=3),
        imagem("Foto 2", L, 132, 67.5, 46, "Foto 2", "foto3.png", raio=3),
        imagem("Foto 3", L + 70.5, 132, 67.5, 46, "Foto 3", "foto2.png", raio=3),
        imagem("Distintivo da OM", D + 3.5, 88.5, 11.5, 16, "Beneficiário (distintivo)", "om.png", escudo=True),
        imagem("Brasão EB", L, 191, 9, 12.5, "Brasão EB", "brasao.png"),
        texto("Chamada", 37, 9, 205, 5, [("EB Chamada", "Emenda parlamentar · Banco de Projetos")]),
        texto("Título", 37, 15, 205, 17, [("EB Título", EX["titulo"])], rotulo=COL["titulo"]),
        texto("Município", 37, 33, 205, 5.5, [("EB Município", EX["municipio"])], rotulo=COL["municipio"]),
        texto("Selo PLOA (texto)", 250, 10, 35, 21, [("EB Selo PLOA", "PLOA"), ("EB Selo Ano", "2028")],
              valign="CenterAlign"),
        texto("Rótulo Objetivo", D, 51, W, 4.5, [("EB Rótulo", "Objetivo")]),
        texto("Objetivo", D, 56, W, 29.5, [("EB Objetivo", EX["objetivo"])], rotulo=COL["objetivo"]),
        texto("Rótulo OM", D + 18, 89, W - 21, 4.5, [("EB Rótulo", "OM beneficiada")]),
        texto("OM beneficiada", D + 18, 93.5, W - 21, 12, [("EB OM", EX["om"])], rotulo=COL["om"]),
        celula("UO", D, 108, c3, 17, "Unidade orçamentária", "uo", "EB Célula Valor Menor", **cel),
        celula("Ação", D + c3 + G, 108, c3, 17, "Ação", "acao", **cel),
        celula("Modalidade", D + 2 * (c3 + G), 108, c3, 17, "Modalidade de aplicação", "mod", **cel),
        celula("Função", D, 126.5, c3, 15, "Função", "funcao", **cel),
        celula("Subfunção", D + c3 + G, 126.5, c3, 15, "Subfunção", "subfuncao", **cel),
        celula("Programa", D + 2 * (c3 + G), 126.5, c3, 15, "Programa", "programa", **cel),
        celula("GND3", D, 143, c2, 15, "GND3 · custeio", "gnd3", **cel),
        celula("GND4", D + c2 + G, 143, c2, 15, "GND4 · investimento", "gnd4", **cel),
        texto("Valor total", D, 159.5, W, 18.5, [("EB Total Rótulo", "Valor total"), ("EB Total Valor", EX["total"])],
              fill="EB Verde Médio", raio=2, inset=3.5, valign="CenterAlign", rotulo=COL["total"]),
        texto("Legenda das imagens", L, 179.5, 138, 4, [("EB Legenda Imagem", "Imagens ilustrativas.")]),
        texto("Rodapé EB", L + 11, 192.2, 80, 4.2, [("EB Rodapé Forte", "Exército Brasileiro")]),
        texto("Rodapé lema", L + 11, 196.6, 80, 4.2, [("EB Rodapé", "Braço Forte – Mão Amiga")]),
        texto("Número da página", 271, 190.5, 14, 14, [("EB Nº Página", PAGINA)], valign="CenterAlign"),
    ]
    return el, estilos()


# ---------------------------------------------------------------------------
# MODELO B — Editorial (foto sangrada, título grande, valor como número de impacto)
# ---------------------------------------------------------------------------
def modelo_b():
    X, W = 168.0, R - 168.0          # coluna de dados: 168–285 (117 mm)
    G = 1.5
    c4 = (W - 3 * G) / 4             # 4 células por linha
    c2 = (W - G) / 2
    cel = dict(fill="EB Areia", raio=1.5, inset=2.2, valign="CenterAlign")
    est = estilos(
        EB_Título=("Montserrat", "ExtraBold", 21, 23.5, "EB Verde", "LeftAlign", {"Hyphenation": "false", **CAIXA}),
        EB_Título_Longo=("Montserrat", "ExtraBold", 17, 19.5, "EB Verde", "LeftAlign", {"Hyphenation": "false", **CAIXA}),
        EB_Objetivo={"corpo": 10.5, "entre": 13},
        EB_Município={"cor": "EB Verde", "corpo": 8, "entre": 10},
        EB_Selo_Ano=("Montserrat", "ExtraBold", 10, 12, "EB Texto", "CenterAlign", {"Tracking": 60}),
        EB_Total_Rótulo={"cor": "EB Verde"},
        EB_Total_Valor=("Montserrat", "ExtraBold", 27, 29, "EB Verde", "LeftAlign", {}),
        EB_Célula_Valor={"corpo": 11, "entre": 13},
        EB_Nº_Página={"cor": "EB Verde", "alin": "RightAlign"},
        EB_Legenda_Imagem={"cor": "Paper", "alin": "LeftAlign"},
    )
    el = [
        # foto sangrada e faixa vertical tricolor
        forma("Faixa vertical verde", 141, -BLEED, 1.8, 100 + BLEED, "EB Verde Bandeira"),
        forma("Faixa vertical ouro", 141, 100, 1.8, 50, "EB Ouro"),
        forma("Faixa vertical azul", 141, 150, 1.8, 60 + BLEED, "EB Azul"),
        imagem("Foto 1 (sangrada)", -BLEED, -BLEED, 141 + BLEED, PAGE_H + 2 * BLEED, "Foto 1", "foto1.png"),
        imagem("Foto 2", 108, 116, 52, 36, "Foto 2", "foto3.png", raio=2, borda=1.4),
        imagem("Foto 3", 108, 156, 52, 36, "Foto 3", "foto2.png", raio=2, borda=1.4),
        texto("Legenda das imagens", 4, 203, 100, 4, [("EB Legenda Imagem", "Imagens ilustrativas.")]),
        # cabeçalho da coluna
        imagem("Logo do C Mil A", X, 11, 14, 19.5, "Cmdo Mil Área (logo)", "cmila.png", escudo=True),
        texto("Chamada", X + 17, 12, 66, 4.5, [("EB Chamada", "Banco de Projetos")]),
        texto("Município", X + 17, 17.5, W - 17, 9, [("EB Município", EX["municipio"])], rotulo=COL["municipio"]),
        texto("Selo PLOA 2028", 257, 10.5, 28, 7, [("EB Selo Ano", "PLOA 2028")], fill="EB Ouro", raio=3.5,
              valign="CenterAlign"),
        # título e objetivo
        texto("Título", X, 33, W, 32, [("EB Título", EX["titulo"])], valign="BottomAlign", rotulo=COL["titulo"]),
        forma("Destaque sob o título", X, 66, 22, 1.4, "EB Ouro"),
        texto("Objetivo", X, 70, W, 31.5, [("EB Objetivo", EX["objetivo"])], rotulo=COL["objetivo"]),
        # OM beneficiada
        forma("Cartão da OM", X, 104, W, 17, "EB Verde Claro", raio=2),
        imagem("Distintivo da OM", X + 2.5, 105.5, 10, 14, "Beneficiário (distintivo)", "om.png", escudo=True),
        texto("Rótulo OM", X + 15, 106, W - 17.5, 4, [("EB Rótulo", "OM beneficiada")]),
        texto("OM beneficiada", X + 15, 110.3, W - 17.5, 9.5, [("EB OM", EX["om"])], rotulo=COL["om"]),
        # classificação orçamentária
        texto("Rótulo classificação", X, 124, W, 4, [("EB Rótulo", "Classificação orçamentária")]),
        celula("UO", X, 128.5, 3 * c4 + 2 * G, 13, "Unidade orçamentária", "uo", "EB Célula Valor Menor", **cel),
        celula("Ação", X + 3 * (c4 + G), 128.5, c4, 13, "Ação", "acao", **cel),
        celula("Função", X, 143, c4, 13, "Função", "funcao", **cel),
        celula("Subfunção", X + (c4 + G), 143, c4, 13, "Subfunção", "subfuncao", **cel),
        celula("Programa", X + 2 * (c4 + G), 143, c4, 13, "Programa", "programa", **cel),
        celula("Modalidade", X + 3 * (c4 + G), 143, c4, 13, "Modalidade", "mod", **cel),
        # valores
        forma("Barra do valor total", X, 158.5, 1.6, 20, "EB Verde Médio"),
        texto("Valor total", X + 1.6, 158.5, W - 1.6, 20,
              [("EB Total Rótulo", "Valor total"), ("EB Total Valor", EX["total"])],
              fill="EB Verde Claro", inset=3.2, valign="CenterAlign", rotulo=COL["total"]),
        celula("GND3", X, 180, c2, 13.5, "GND3 · custeio", "gnd3", **cel),
        celula("GND4", X + c2 + G, 180, c2, 13.5, "GND4 · investimento", "gnd4", **cel),
        # rodapé
        forma("Fio do rodapé", X, 197.5, W, 0.3, "EB Ouro"),
        imagem("Brasão EB", X, 199.5, 6, 8.3, "Brasão EB", "brasao.png"),
        texto("Rodapé EB", X + 8, 199.8, 70, 4, [("EB Rodapé Forte", "Exército Brasileiro")]),
        texto("Rodapé lema", X + 8, 203.5, 70, 4, [("EB Rodapé", "Braço Forte – Mão Amiga")]),
        texto("Número da página", R - 20, 199.5, 20, 7, [("EB Nº Página", PAGINA)], valign="CenterAlign"),
    ]
    return el, est


# ---------------------------------------------------------------------------
# MODELO C — Painel (diagonal com o valor total, tira de fotos, infográfico)
# ---------------------------------------------------------------------------
def modelo_c():
    D, W = 158.0, R - 158.0          # coluna de dados: 158–285 (127 mm)
    G = 1.5
    c4 = (W - 3 * G) / 4
    c2 = (W - G) / 2
    cel = dict(fill="EB Areia", raio=1.5, inset=2.2, valign="CenterAlign")
    est = estilos(
        EB_Título={"corpo": 19, "entre": 22},
        EB_Título_Longo={"corpo": 15.5, "entre": 18},
        EB_Objetivo={"corpo": 10.5, "entre": 13},
        EB_Total_Rótulo={"cor": "EB Verde"},
        EB_Total_Valor=("Montserrat", "ExtraBold", 24, 26, "EB Verde", "LeftAlign", {}),
        EB_Célula_Valor={"corpo": 11, "entre": 13},
        EB_Nº_Página={"cor": "EB Texto"},
    )
    est["EB Chip"] = ("Montserrat", "SemiBold", 8, 10, "EB Verde", "LeftAlign", {"Tracking": 40, **CAIXA})
    est["EB Diagonal Chamada"] = ("Montserrat", "Bold", 7.5, 9, "Paper", "RightAlign", {"Tracking": 150, **CAIXA})
    est["EB Diagonal Ano"] = ("Montserrat", "ExtraBold", 30, 30, "Paper", "RightAlign", {"SpaceAfter": 5})
    est["EB Diagonal Rótulo"] = ("Montserrat", "SemiBold", 6.5, 8, "Paper", "RightAlign", {"Tracking": 80, "SpaceAfter": 1, **CAIXA})
    est["EB Diagonal Valor"] = ("Montserrat", "Bold", 9.5, 11, "Paper", "RightAlign", {"Tracking": 20})
    el = [
        # topo areia com a diagonal
        forma("Fundo do topo", -BLEED, -BLEED, PAGE_W + 2 * BLEED, 64 + BLEED, "EB Areia"),
        poligono("Diagonal ouro", [(189, -BLEED), (196, -BLEED), (174, 64), (167, 64)], "EB Ouro"),
        poligono("Diagonal verde", [(199, -BLEED), (PAGE_W + BLEED, -BLEED), (PAGE_W + BLEED, 64), (177, 64)],
                 "EB Verde Médio"),
        *tricolor_h(64, 1.4),
        imagem("Logo do C Mil A", L, 9, 15, 21, "Cmdo Mil Área (logo)", "cmila.png", escudo=True),
        texto("Chamada", 31, 10, 135, 5, [("EB Chamada", "Banco de Projetos · Emenda parlamentar")]),
        forma("Chip do município", 31, 17.5, 92, 6.5, "EB Verde Claro", raio=3.25),
        texto("Município", 34, 17.5, 88, 6.5, [("EB Chip", EX["municipio"])], valign="CenterAlign",
              rotulo=COL["municipio"]),
        texto("Título", L, 33, 150, 28, [("EB Título", EX["titulo"])], valign="CenterAlign", rotulo=COL["titulo"]),
        texto("Diagonal: PLOA 2028", 200, 9, R - 200, 24,
              [("EB Diagonal Chamada", "Emendas parlamentares"), ("EB Diagonal Ano", "PLOA 2028")],
              valign="BottomAlign"),
        texto("Funcional programática", 196, 40, R - 196, 12,
              [("EB Diagonal Rótulo", "Funcional programática"), ("EB Diagonal Valor", EX["funcional"])],
              rotulo=COL["funcional"]),
        # tira de fotos
        imagem("Foto 1", L, 70, 89, 50, "Foto 1", "foto1.png", raio=2.5),
        imagem("Foto 2", L + 92, 70, 89, 50, "Foto 2", "foto2.png", raio=2.5),
        imagem("Foto 3", L + 184, 70, 89, 50, "Foto 3", "foto3.png", raio=2.5),
        texto("Legenda das imagens", L, 121, R - L, 4, [("EB Legenda Imagem", "Imagens ilustrativas.")]),
        # coluna esquerda: objetivo e OM
        texto("Rótulo Objetivo", L, 127, 140, 4, [("EB Rótulo", "Objetivo")]),
        texto("Objetivo", L, 131.5, 140, 27, [("EB Objetivo", EX["objetivo"])], rotulo=COL["objetivo"]),
        forma("Cartão da OM", L, 161, 140, 18, "EB Verde Claro", raio=2),
        imagem("Distintivo da OM", L + 2.5, 162.5, 10.5, 15, "Beneficiário (distintivo)", "om.png", escudo=True),
        texto("Rótulo OM", L + 16, 163, 121, 4, [("EB Rótulo", "OM beneficiada")]),
        texto("OM beneficiada", L + 16, 167.3, 121, 10, [("EB OM", EX["om"])], rotulo=COL["om"]),
        # coluna direita: classificação orçamentária e valores (mesma disposição do modelo B)
        texto("Rótulo classificação", D, 127, W, 4, [("EB Rótulo", "Classificação orçamentária")]),
        celula("UO", D, 131.5, 3 * c4 + 2 * G, 13, "Unidade orçamentária", "uo", "EB Célula Valor Menor", **cel),
        celula("Ação", D + 3 * (c4 + G), 131.5, c4, 13, "Ação", "acao", **cel),
        celula("Função", D, 146, c4, 13, "Função", "funcao", **cel),
        celula("Subfunção", D + (c4 + G), 146, c4, 13, "Subfunção", "subfuncao", **cel),
        celula("Programa", D + 2 * (c4 + G), 146, c4, 13, "Programa", "programa", **cel),
        celula("Modalidade", D + 3 * (c4 + G), 146, c4, 13, "Modalidade", "mod", **cel),
        forma("Barra do valor total", D, 160.5, 1.6, 18.5, "EB Verde Médio"),
        texto("Valor total", D + 1.6, 160.5, W - 1.6, 18.5,
              [("EB Total Rótulo", "Valor total"), ("EB Total Valor", EX["total"])],
              fill="EB Verde Claro", inset=2.8, valign="CenterAlign", rotulo=COL["total"]),
        celula("GND3", D, 180.5, c2, 12.5, "GND3 · custeio", "gnd3", **cel),
        celula("GND4", D + c2 + G, 180.5, c2, 12.5, "GND4 · investimento", "gnd4", **cel),
        # rodapé
        forma("Faixa do rodapé", -BLEED, 196, PAGE_W + 2 * BLEED, 14 + BLEED, "EB Verde Claro"),
        forma("Círculo da página", 274, 197.5, 11, 11, "EB Ouro", raio=5.5),
        imagem("Brasão EB", L, 197.5, 8, 11, "Brasão EB", "brasao.png"),
        texto("Rodapé EB", L + 10, 199, 80, 4, [("EB Rodapé Forte", "Exército Brasileiro")]),
        texto("Rodapé lema", L + 10, 203.2, 80, 4, [("EB Rodapé", "Braço Forte – Mão Amiga")]),
        texto("Número da página", 274, 197.5, 11, 11, [("EB Nº Página", PAGINA)], valign="CenterAlign"),
    ]
    return el, est


# ---------------------------------------------------------------------------
# Ajuste automático do corpo: Objeto (título) e Justificativa do Objeto
# (objetivo) ficam sempre com a MAIOR fonte que cabe na moldura.
# rótulo da moldura: (corpo mínimo, corpo máximo, entrelinha/corpo)
# ---------------------------------------------------------------------------
AJUSTE = {
    "Objeto": (12, 34, 1.14),
    "Justificativa do Objeto": (8, 20, 1.23),
}

JSX = r"""// ajustar_textos.jsx — Banco de Projetos, cartilha PLOA 2028
// Deixa o OBJETO (título) e o OBJETIVO de cada página com a MAIOR fonte que
// cabe na moldura. Procura as molduras pelo Rótulo de script ("Objeto" e
// "Justificativa do Objeto"), em todas as páginas do documento aberto.
// Uso: Janela > Utilitários > Scripts > clique duplo em ajustar_textos.jsx
// (copie o arquivo para a pasta "Scripts Panel" do InDesign). Desfazer: Ctrl+Z.
#target indesign
var REGRAS = %s;  // rótulo: [corpo mínimo, corpo máximo, entrelinha/corpo]

function aplicar(texto, corpo, razao) {
    texto.pointSize = corpo;
    texto.leading = Math.round(corpo * razao * 10) / 10;
}

function ajustar(moldura, regra) {
    var texto = moldura.parentStory.texts[0];
    if (texto.contents === "") return false;
    var lo = regra[0], hi = regra[1], melhor = regra[0];
    for (var i = 0; i < 14; i++) {               // busca binária (precisão ~0,01 pt)
        var meio = (lo + hi) / 2;
        aplicar(texto, meio, regra[2]);
        moldura.parentStory.recompose();
        if (moldura.overflows) { hi = meio; } else { melhor = meio; lo = meio; }
    }
    aplicar(texto, Math.floor(melhor * 4) / 4, regra[2]);   // arredonda para 0,25 pt
    moldura.parentStory.recompose();
    return true;
}

function principal() {
    if (app.documents.length === 0) { alert("Abra a cartilha antes de rodar o script."); return; }
    var itens = app.activeDocument.allPageItems, feitos = 0, sobrando = 0;
    for (var i = 0; i < itens.length; i++) {
        var it = itens[i];
        if (!(it instanceof TextFrame) || !REGRAS.hasOwnProperty(it.label)) continue;
        if (ajustar(it, REGRAS[it.label])) { feitos++; if (it.overflows) sobrando++; }
    }
    alert(feitos + " molduras ajustadas." + (sobrando ?
          "\n" + sobrando + " ainda não cabem no corpo mínimo: revise o texto." : ""));
}

app.doScript(principal, ScriptLanguage.JAVASCRIPT, undefined,
             UndoModes.ENTIRE_SCRIPT, "Ajustar Objeto e Objetivo");
"""


def gerar_jsx(destino: Path):
    regras = "{" + ", ".join(f'"{k}": [{a}, {b}, {c}]' for k, (a, b, c) in AJUSTE.items()) + "}"
    destino.write_text(JSX % regras, encoding="utf-8")


MODELOS = {
    "A": ("modelo-A-institucional", "Modelo A — Institucional", modelo_a),
    "B": ("modelo-B-editorial", "Modelo B — Editorial", modelo_b),
    "C": ("modelo-C-painel", "Modelo C — Painel", modelo_c),
}
CAMADAS = ["Fundo", "Imagens", "Textos"]


# ---------------------------------------------------------------------------
# IDML
# ---------------------------------------------------------------------------
def _num(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def _sid(nome):
    return "".join(c for c in unicodedata.normalize("NFD", nome)
                   if unicodedata.category(c) != "Mn").replace("º", "o").replace("'", "")


def _cor(nome):
    if nome is None:
        return "Swatch/None"
    return "Color/Paper" if nome == "Paper" else f"Color/{_sid(nome)}"


def _geom(pts):
    y0 = PAGE_H * MM / 2
    c = lambda x, y: f"{_num(x * MM)} {_num(y * MM - y0)}"
    linhas = ""
    for p in pts:
        x, y = p[0], p[1]
        lx, ly, rx, ry = p[2:6] if len(p) == 6 else (x, y, x, y)
        linhas += (f'<PathPointType Anchor="{c(x, y)}" LeftDirection="{c(lx, ly)}" '
                   f'RightDirection="{c(rx, ry)}"/>')
    return ('<PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>'
            f"{linhas}</PathPointArray></GeometryPathType></PathGeometry>")


def _cantos(raio):
    if not raio:
        return ""
    r = _num(raio * MM)
    return "".join(f' {c}CornerOption="RoundedCorner" {c}CornerRadius="{r}"'
                   for c in ("TopLeft", "TopRight", "BottomLeft", "BottomRight"))


def _props(pts, rotulo=None):
    label = (f'<Label><KeyValuePair Key="Label" Value={quoteattr(rotulo)}/></Label>' if rotulo else "")
    return f"<Properties>{label}{_geom(pts)}</Properties>"


XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
NS = 'xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging"'


def gerar_idml(layout, est, destino: Path, titulo: str):
    camada_id = {n: f"uLayer{i}" for i, n in enumerate(CAMADAS)}
    itens, historias = [], []
    for n, e in enumerate(layout):
        if e["tipo"] == "forma":
            tag = "Rectangle" if len(e["pts"]) == 4 and e["pts"][0][0] == e["pts"][1][0] else "Polygon"
            itens.append(
                f'<{tag} Self="uR{n}" Name={quoteattr(e["nome"])} ContentType="Unassigned" '
                f'ItemLayer="{camada_id[e["camada"]]}" Visible="true" Locked="false" '
                f'FillColor="{_cor(e["fill"])}" StrokeColor="{_cor(e["stroke"])}" '
                f'StrokeWeight="{_num(e["peso"])}" AppliedObjectStyle="ObjectStyle/$ID/[None]" '
                f'ItemTransform="1 0 0 1 0 0"{_cantos(e["raio"])}>{_props(e["pts"])}</{tag}>')
        elif e["tipo"] == "imagem":
            borda = (f'StrokeColor="Color/Paper" StrokeWeight="{_num(e["borda"] * MM)}" '
                     f'StrokeAlignment="InsideAlignment"' if e["borda"]
                     else 'StrokeColor="Swatch/None" StrokeWeight="0"')
            tag = "Polygon" if e.get("escudo") else "Rectangle"
            itens.append(
                f'<{tag} Self="uI{n}" Name={quoteattr(e["nome"])} ContentType="GraphicType" '
                f'ItemLayer="{camada_id["Imagens"]}" Visible="true" Locked="false" '
                f'FillColor="Swatch/None" {borda} '
                f'AppliedObjectStyle="ObjectStyle/$ID/[Normal Graphics Frame]" '
                f'ItemTransform="1 0 0 1 0 0"{_cantos(e["raio"])}>{_props(e["pts"], e["rotulo"])}'
                f'<FrameFittingOption FittingOnEmptyFrame="FillProportionally" '
                f'FittingAlignment="CenterAnchor"/></{tag}>')
        else:
            sid = f"uS{n}"
            inset = _num(e["inset"] * MM)
            itens.append(
                f'<TextFrame Self="uT{n}" Name={quoteattr(e["nome"])} ParentStory="{sid}" '
                f'PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
                f'ItemLayer="{camada_id["Textos"]}" Visible="true" Locked="false" '
                f'FillColor="{_cor(e["fill"])}" StrokeColor="Swatch/None" StrokeWeight="0" '
                f'AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
                f'ItemTransform="1 0 0 1 0 0"{_cantos(e["raio"])}>{_props(e["pts"], e["rotulo"])}'
                f'<TextFramePreference TextColumnCount="1" AutoSizingType="Off" '
                f'VerticalJustification="{e["valign"]}" FirstBaselineOffset="AscentOffset" '
                f'IgnoreWrap="false"><Properties><InsetSpacing type="list">'
                + "".join(f'<ListItem type="unit">{inset}</ListItem>' for _ in range(4)) +
                '</InsetSpacing></Properties></TextFramePreference></TextFrame>')
            partes = []
            for i, (estilo, txt) in enumerate(e["pars"]):
                conteudo = "<?ACE 18?>" if txt == PAGINA else escape(txt)
                fim = "<Br/>" if i < len(e["pars"]) - 1 else ""
                partes.append(
                    f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{_sid(estilo)}">'
                    f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">'
                    f'<Content>{conteudo}</Content>{fim}</CharacterStyleRange></ParagraphStyleRange>')
            historias.append((sid, (
                f'{XML_DECL}<idPkg:Story {NS} DOMVersion="{DOM}">'
                f'<Story Self="{sid}" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" '
                f'TrackChanges="false" StoryTitle={quoteattr(e["nome"])} AppliedNamedGrid="n">'
                f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" '
                f'FrameType="TextFrameType" StoryOrientation="Horizontal" '
                f'StoryDirection="LeftToRightDirection"/>{"".join(partes)}</Story></idPkg:Story>')))

    m = _num(MARGEM * MM)
    margem = (f'<MarginPreference ColumnCount="1" ColumnGutter="{_num(5 * MM)}" Top="{m}" '
              f'Bottom="{m}" Left="{m}" Right="{m}" ColumnDirection="Horizontal" '
              f'ColumnsPositions="0 {_num((PAGE_W - 2 * MARGEM) * MM)}"/>')
    spread = (
        f'{XML_DECL}<idPkg:Spread {NS} DOMVersion="{DOM}">'
        f'<Spread Self="uSpread" PageCount="1" BindingLocation="0" AllowPageShuffle="true" '
        f'ItemTransform="1 0 0 1 0 0" ShowMasterItems="true" PageTransitionType="None">'
        f'<Page Self="uPage" Name="6" AppliedMaster="n" OverrideList="" TabOrder="" '
        f'GeometricBounds="0 0 {_num(PAGE_H * MM)} {_num(PAGE_W * MM)}" '
        f'ItemTransform="1 0 0 1 0 {_num(-PAGE_H * MM / 2)}" MasterPageTransform="1 0 0 1 0 0" '
        f'GridStartingPoint="TopOutside" UseMasterGrid="true">{margem}</Page>'
        f'{"".join(itens)}</Spread></idPkg:Spread>')

    cores = "".join(
        f'<Color Self="{_cor(nome)}" Model="Process" Space="CMYK" '
        f'ColorValue="{" ".join(str(v) for v in cmyk)}" ColorOverride="Normal" '
        f'AlternateSpace="NoAlternateColor" AlternateColorValue="" Name={quoteattr(nome)} '
        f'ColorEditable="true" ColorRemovable="true" Visible="true" SwatchCreatorID="7937" '
        f'SwatchColorGroupReference="n"/>' for nome, (cmyk, _) in CORES.items())
    tintas = "".join(
        f'<Ink Self="Ink/$ID/Process {c}" Name="$ID/Process {c}" Angle="{a}" '
        f'ConvertToProcess="false" Frequency="70" NeutralDensity="{d}" PrintInk="true" '
        f'TrapOrder="{i + 1}" InkType="Normal"/>'
        for i, (c, a, d) in enumerate([("Cyan", 75, 0.61), ("Magenta", 15, 0.76),
                                       ("Yellow", 0, 0.16), ("Black", 45, 1.7)]))
    graphic = (
        f'{XML_DECL}<idPkg:Graphic {NS} DOMVersion="{DOM}">'
        '<Color Self="Color/Black" Model="Process" Space="CMYK" ColorValue="0 0 0 100" '
        'ColorOverride="Specialblack" AlternateSpace="NoAlternateColor" AlternateColorValue="" '
        'Name="Black" ColorEditable="false" ColorRemovable="false" Visible="true" '
        'SwatchCreatorID="7937" SwatchColorGroupReference="n"/>'
        '<Color Self="Color/Paper" Model="Process" Space="CMYK" ColorValue="0 0 0 0" '
        'ColorOverride="Specialpaper" AlternateSpace="NoAlternateColor" AlternateColorValue="" '
        'Name="Paper" ColorEditable="true" ColorRemovable="false" Visible="true" '
        'SwatchCreatorID="7937" SwatchColorGroupReference="n"/>'
        '<Color Self="Color/Registration" Model="Registration" Space="CMYK" '
        'ColorValue="100 100 100 100" ColorOverride="Specialregistration" '
        'AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Registration" '
        'ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937" '
        f'SwatchColorGroupReference="n"/>{cores}{tintas}'
        '<Swatch Self="Swatch/None" Name="None" ColorEditable="false" ColorRemovable="false" '
        'Visible="true" SwatchCreatorID="7937" SwatchColorGroupReference="n"/>'
        '<StrokeStyle Self="StrokeStyle/$ID/Solid" Name="$ID/Solid"/></idPkg:Graphic>')

    pest = []
    for nome, (fonte, estilo, corpo, entre, cor, alin, extra) in est.items():
        attrs = "".join(f' {k}="{v}"' for k, v in extra.items())
        pest.append(
            f'<ParagraphStyle Self="ParagraphStyle/{_sid(nome)}" Name={quoteattr(nome)} '
            f'Imported="false" NextStyle="ParagraphStyle/{_sid(nome)}" KeyboardShortcut="0 0" '
            f'FontStyle="{estilo}" PointSize="{_num(corpo)}" FillColor="{_cor(cor)}" '
            f'Justification="{alin}"{attrs}><Properties>'
            '<BasedOn type="object">ParagraphStyle/$ID/NormalParagraphStyle</BasedOn>'
            '<PreviewColor type="enumeration">Nothing</PreviewColor>'
            f'<AppliedFont type="string">{fonte}</AppliedFont>'
            f'<Leading type="unit">{_num(entre)}</Leading></Properties></ParagraphStyle>')
    styles = (
        f'{XML_DECL}<idPkg:Styles {NS} DOMVersion="{DOM}">'
        '<RootCharacterStyleGroup Self="uCharRoot">'
        '<CharacterStyle Self="CharacterStyle/$ID/[No character style]" Imported="false" '
        'Name="$ID/[No character style]"/></RootCharacterStyleGroup>'
        '<RootParagraphStyleGroup Self="uParaRoot">'
        '<ParagraphStyle Self="ParagraphStyle/$ID/[No paragraph style]" Imported="false" '
        'Name="$ID/[No paragraph style]"/>'
        '<ParagraphStyle Self="ParagraphStyle/$ID/NormalParagraphStyle" Imported="false" '
        'Name="$ID/NormalParagraphStyle" NextStyle="ParagraphStyle/$ID/NormalParagraphStyle" '
        'KeyboardShortcut="0 0"><Properties>'
        '<BasedOn type="string">$ID/[No paragraph style]</BasedOn>'
        '<PreviewColor type="enumeration">Nothing</PreviewColor></Properties></ParagraphStyle>'
        f'{"".join(pest)}</RootParagraphStyleGroup>'
        '<TOCStyle Self="TOCStyle/$ID/DefaultTOCStyleName" Title="Contents" '
        'TitleStyle="ParagraphStyle/$ID/[No paragraph style]" RunIn="false" '
        'IncludeHidden="false" IncludeBookDocuments="false" CreatePDFBookmarks="true" '
        'MakeAnchor="false" Name="$ID/DefaultTOCStyleName"/>'
        '<RootCellStyleGroup Self="uCellRoot"><CellStyle Self="CellStyle/$ID/[None]" '
        'AppliedParagraphStyle="ParagraphStyle/$ID/[No paragraph style]" Name="$ID/[None]"/>'
        '</RootCellStyleGroup>'
        '<RootTableStyleGroup Self="uTableRoot"><TableStyle Self="TableStyle/$ID/[No table style]" '
        'Name="$ID/[No table style]"/><TableStyle Self="TableStyle/$ID/[Basic Table]" '
        'Name="$ID/[Basic Table]"/></RootTableStyleGroup>'
        '<RootObjectStyleGroup Self="uObjRoot">'
        '<ObjectStyle Self="ObjectStyle/$ID/[None]" Name="$ID/[None]"/>'
        '<ObjectStyle Self="ObjectStyle/$ID/[Normal Graphics Frame]" '
        'Name="$ID/[Normal Graphics Frame]"/>'
        '<ObjectStyle Self="ObjectStyle/$ID/[Normal Text Frame]" Name="$ID/[Normal Text Frame]"/>'
        '</RootObjectStyleGroup></idPkg:Styles>')

    s = _num(BLEED * MM)
    prefs = (
        f'{XML_DECL}<idPkg:Preferences {NS} DOMVersion="{DOM}">'
        f'<DocumentPreference PageHeight="{_num(PAGE_H * MM)}" PageWidth="{_num(PAGE_W * MM)}" '
        'PagesPerDocument="1" FacingPages="false" '
        f'DocumentBleedTopOffset="{s}" DocumentBleedBottomOffset="{s}" '
        f'DocumentBleedInsideOrLeftOffset="{s}" DocumentBleedOutsideOrRightOffset="{s}" '
        'DocumentBleedUniformSize="true" PageBinding="LeftToRight" ColumnDirection="Horizontal" '
        'Intent="PrintIntent" StartPageNumber="6" OverprintBlack="true"/>'
        f'{margem}'
        '<ViewPreference HorizontalMeasurementUnits="Millimeters" '
        'VerticalMeasurementUnits="Millimeters" RulerOrigin="PageOrigin" ShowRulers="true" '
        'ShowFrameEdges="true" GuideSnaptoZone="4" CursorKeyIncrement="0.2834645669"/>'
        '</idPkg:Preferences>')

    camadas = "".join(
        f'<Layer Self="{camada_id[n]}" Name="{n}" Visible="true" Locked="false" '
        f'IgnoreWrap="false" ShowGuides="true" LockGuides="false" UI="true" Expendable="true" '
        f'Printable="true"><Properties><LayerColor type="enumeration">'
        f'{["LightBlue", "Red", "Green"][i]}</LayerColor></Properties></Layer>'
        for i, n in reversed(list(enumerate(CAMADAS))))   # 1ª da lista = camada do topo
    designmap = (
        XML_DECL +
        '<?aid style="50" type="document" readerVersion="6.0" featureSet="257" product="18.0(52)" ?>\n'
        f'<Document {NS} DOMVersion="{DOM}" Self="d" '
        f'StoryList="{" ".join(sid for sid, _ in historias)}" Name={quoteattr(titulo)} '
        f'ZeroPoint="0 0" ActiveLayer="{camada_id["Textos"]}" '
        'CMYKProfile="Coated FOGRA39 (ISO 12647-2:2004)" RGBProfile="sRGB IEC61966-2.1" '
        'SolidColorIntent="UseColorSettings" AfterBlendingIntent="UseColorSettings" '
        'DefaultImageIntent="UseColorSettings" RGBPolicy="PreserveEmbeddedProfiles" '
        'CMYKPolicy="CombinationOfPreserveAndSafeCMYK" AccurateLABSpots="false">'
        '<idPkg:Graphic src="Resources/Graphic.xml"/>'
        '<idPkg:Styles src="Resources/Styles.xml"/>'
        '<idPkg:Preferences src="Resources/Preferences.xml"/>'
        f'{camadas}<idPkg:Spread src="Spreads/Spread_uSpread.xml"/>'
        '<Section Self="uSection" Length="1" Name="" ContinueNumbering="false" '
        'IncludeSectionPrefix="false" PageNumberStyle="Arabic" PageStart="uPage" '
        'SectionPrefix="" Marker="" PageNumberStart="6"/>'
        + "".join(f'<idPkg:Story src="Stories/Story_{sid}.xml"/>' for sid, _ in historias) +
        '</Document>')
    container = (
        XML_DECL + '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="designmap.xml" media-type="text/xml"/></rootfiles></container>')

    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destino, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/vnd.adobe.indesign-idml-package",
                   compress_type=zipfile.ZIP_STORED)
        for nome, txt in [("META-INF/container.xml", container), ("designmap.xml", designmap),
                          ("Resources/Graphic.xml", graphic), ("Resources/Styles.xml", styles),
                          ("Resources/Preferences.xml", prefs), ("Spreads/Spread_uSpread.xml", spread),
                          *[(f"Stories/Story_{sid}.xml", x) for sid, x in historias]]:
            z.writestr(nome, txt.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)


# ---------------------------------------------------------------------------
# Prévia HTML (fontes Montserrat e Carlito ≈ Calibri)
# ---------------------------------------------------------------------------
def _css_classe(nome):
    return "s-" + _sid(nome).replace(" ", "-")


# Ponto focal de cada imagem nas prévias, em % da largura e da altura
# (arquivo -> (x, y)); padrão: centro. Em molduras estreitas, como a foto
# sangrada do modelo B, desloca o recorte para o que importa na foto
# (ex.: a frente de um veículo). Definido por --foco.
FOCO: dict[str, tuple[float, float]] = {}


def gerar_previa(layout, est, destino: Path, imagens: Path | None, titulo: str, numero="6"):
    pesos = {"Regular": 400, "Italic": 400, "Medium": 500, "SemiBold": 600, "Bold": 700, "ExtraBold": 800}
    alins = {"LeftAlign": "left", "CenterAlign": "center", "RightAlign": "right", "LeftJustified": "justify"}
    css = []
    for nome, (fonte, estilo, corpo, entre, cor, alin, extra) in est.items():
        fam = "'Montserrat'" if fonte == "Montserrat" else "'Calibri','Carlito'"
        css.append(
            f".{_css_classe(nome)}{{font-family:{fam},sans-serif;font-weight:{pesos[estilo]};"
            f"font-style:{'italic' if 'Italic' in estilo else 'normal'};font-size:{corpo}pt;"
            f"line-height:{entre}pt;color:{RGB[cor]};text-align:{alins[alin]};"
            f"letter-spacing:{extra.get('Tracking', 0) / 1000}em;"
            f"text-transform:{'uppercase' if extra.get('Capitalization') == 'AllCaps' else 'none'};"
            f"margin-bottom:{extra.get('SpaceAfter', 0)}pt}}")
    valign = {"CenterAlign": "center", "TopAlign": "flex-start", "BottomAlign": "flex-end"}
    divs = []
    ordem = {"forma": 0, "imagem": 1, "texto": 2}          # Fundo < Imagens < Textos
    for e in sorted(layout, key=lambda e: ordem[e["tipo"]]):
        xs = [p[0] for p in e["pts"]]
        ys = [p[1] for p in e["pts"]]
        x, y, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
        caixa = f"left:{x}mm;top:{y}mm;width:{w}mm;height:{h}mm;"
        if e["tipo"] == "forma":
            clip = ""
            if not (len(e["pts"]) == 4 and e["pts"][0][0] == e["pts"][1][0]):
                clip = "clip-path:polygon(" + ",".join(
                    f"{(px - x) / w * 100:.3f}% {(py - y) / h * 100:.3f}%" for px, py in e["pts"]) + ");"
            borda = f"border:{e['peso']}pt solid {RGB[e['stroke']]};" if e["stroke"] else ""
            divs.append(f'<div title="{html.escape(e["nome"])}" style="{caixa}{clip}'
                        f'background:{RGB.get(e["fill"], "transparent")};{borda}'
                        f'border-radius:{e["raio"]}mm;box-sizing:border-box"></div>')
        elif e["tipo"] == "imagem":
            src = (imagens / e["arq"]).resolve() if imagens else None
            ajuste = ("100% 100%" if e.get("escudo") else
                      "contain" if e["arq"] == "brasao.png" else "cover")
            fx, fy = FOCO.get(e["arq"], (50, 50))
            fundo = (f"background:url('{src.as_uri()}') {fx}% {fy}%/{ajuste} no-repeat"
                     if src and src.exists() else "background:#dcd9cf")
            borda = f"box-shadow:inset 0 0 0 {e['borda']}mm #fff;" if e["borda"] else ""
            if e.get("escudo"):
                borda += "clip-path:polygon(" + ",".join(
                    f"{(px - x) / w * 100:.3f}% {(py - y) / h * 100:.3f}%"
                    for px, py in _bezier_poligono(e["pts"])) + ");"
            divs.append(f'<div title="{html.escape(e["nome"])}" style="{caixa}{fundo};{borda}'
                        f'border-radius:{e["raio"]}mm"></div>')
        else:
            ps = "".join(f'<p class="{_css_classe(s)}">{numero if t == PAGINA else html.escape(t)}</p>'
                         for s, t in e["pars"])
            aj = AJUSTE.get(e["rotulo"])
            dados = (f' data-min="{aj[0]}" data-max="{aj[1]}" data-razao="{aj[2]}"' if aj else "")
            divs.append(f'<div title="{html.escape(e["nome"])}"{dados} style="{caixa}'
                        f'background:{RGB.get(e["fill"], "transparent")};border-radius:{e["raio"]}mm;'
                        f'padding:{e["inset"]}mm;box-sizing:border-box;display:flex;flex-direction:column;'
                        f'justify-content:{valign[e["valign"]]};overflow:hidden">{ps}</div>')
    destino.write_text(f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>{html.escape(titulo)}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap">
<style>@page{{size:{PAGE_W}mm {PAGE_H}mm;margin:0}}html,body{{margin:0;background:#fff}}
.pagina{{position:relative;width:{PAGE_W}mm;height:{PAGE_H}mm;overflow:hidden;background:#fff}}
.pagina>div{{position:absolute}}p{{margin:0}}{''.join(css)}</style></head>
<body><div class="pagina">{''.join(divs)}</div>
<script>
// mesma regra do ajustar_textos.jsx: maior corpo que cabe na moldura
document.fonts.ready.then(function(){{
  document.querySelectorAll('[data-min]').forEach(function(d){{
    var p=d.querySelector('p'), lo=+d.dataset.min, hi=+d.dataset.max, r=+d.dataset.razao, ok=lo;
    function cabe(c){{ p.style.fontSize=c+'pt'; p.style.lineHeight=(c*r)+'pt';
      var cs=getComputedStyle(d), alt=d.clientHeight-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom);
      var h=0; d.querySelectorAll('p').forEach(function(q){{h+=q.getBoundingClientRect().height;}});
      return h<=alt+0.5 && p.scrollWidth<=p.clientWidth+0.5; }}
    for(var i=0;i<14;i++){{ var m=(lo+hi)/2; if(cabe(m)){{ok=m;lo=m;}} else hi=m; }}
    cabe(Math.floor(ok*4)/4);
  }});
  window.__ajustado=true;
}});
</script></body></html>""", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    base = Path(__file__).resolve().parent
    ap.add_argument("--saida", type=Path, default=base, help="Pasta dos .idml")
    ap.add_argument("--previas", type=Path, default=None, help="Pasta para as prévias HTML")
    ap.add_argument("--imagens", type=Path, default=None,
                    help="Pasta com foto1.png, foto2.png, foto3.png, cmila.png, om.png, brasao.png (prévias)")
    ap.add_argument("--modelos", default="ABC")
    ap.add_argument("--foco", action="append", default=[], metavar="ARQ=X,Y",
                    help="Ponto focal de uma imagem nas prévias, em %% (ex.: foto1.png=19,50)")
    a = ap.parse_args()
    for f in a.foco:
        arq, xy = f.split("=")
        FOCO[arq] = tuple(float(v) for v in xy.split(","))
    gerar_jsx(a.saida / "ajustar_textos.jsx")
    print(f"Script InDesign: {a.saida / 'ajustar_textos.jsx'}")
    for chave in a.modelos:
        arq, titulo, fn = MODELOS[chave]
        layout, est = fn()
        gerar_idml(layout, est, a.saida / f"{arq}.idml", titulo)
        print(f"IDML: {a.saida / (arq + '.idml')}")
        if a.previas:
            a.previas.mkdir(parents=True, exist_ok=True)
            gerar_previa(layout, est, a.previas / f"{arq}.html", a.imagens, titulo)


if __name__ == "__main__":
    main()
