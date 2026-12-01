#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera o MODELO DA PÁGINA DE PROJETO da cartilha do PLOA 2028 em IDML
(InDesign Markup Language), editável no Adobe InDesign, e uma prévia HTML
com o mesmo layout.

  python3 cartilha/gerar_modelo_pagina.py                 # gera o .idml
  python3 cartilha/gerar_modelo_pagina.py --previa x.html --imagens pasta/

O IDML abre no InDesign (Arquivo > Abrir) como documento novo; salve-o como
.indd. Ele traz:
  - página A4 paisagem (297 × 210 mm), sangria de 3 mm, réguas em mm;
  - camadas "Fundo", "Imagens" e "Textos";
  - amostras CMYK nomeadas "EB …" e estilos de parágrafo "EB …";
  - molduras nomeadas (painel Camadas) e com Rótulo de Script igual à
    coluna da planilha de controle que as alimenta (Janela > Utilitários >
    Rótulo de script), prontas para Mesclagem de Dados ou automação;
  - número de página automático no rodapé.

Todas as medidas estão em milímetros nas listas abaixo: altere aqui e gere
de novo, ou edite direto no InDesign.
"""

import argparse
import html
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

MM = 72 / 25.4                      # pontos por milímetro
PAGE_W, PAGE_H = 297.0, 210.0       # A4 paisagem
BLEED = 3.0
MARGEM = 12.0
DOM = "18.0"

# ---------------------------------------------------------------------------
# Identidade visual (CMYK para impressão; RGB só para a prévia)
# ---------------------------------------------------------------------------
CORES = {
    #  nome                      CMYK               RGB (prévia)
    "EB Verde Escuro":     ((88, 50, 80, 60), "#0c2b22"),
    "EB Verde":            ((85, 35, 75, 25), "#1f6a50"),
    "EB Verde Claro":      ((12, 0, 10, 0),   "#e3efe8"),
    "EB Verde Texto Claro": ((20, 0, 15, 0),  "#cfe3d8"),
    "EB Verde Bandeira":   ((95, 15, 100, 5), "#00923f"),
    "EB Ouro":             ((5, 25, 90, 0),   "#e8be30"),
    "EB Azul":             ((100, 75, 10, 5), "#1d4f91"),
    "EB Papel":            ((3, 3, 8, 0),     "#f6f4ee"),
    "EB Texto":            ((75, 55, 65, 70), "#14211b"),
    "EB Cinza":            ((45, 30, 40, 10), "#6e7a73"),
}
RGB = {k: v[1] for k, v in CORES.items()}
RGB["Paper"] = "#ffffff"

# ---------------------------------------------------------------------------
# Estilos de parágrafo (fontes já usadas nas cartilhas: Montserrat e Calibri)
# ---------------------------------------------------------------------------
ESTILOS = {
    # nome: fonte, estilo, corpo(pt), entrelinha(pt), cor, alinhamento, extras
    "EB Chamada":        ("Montserrat", "SemiBold", 7.5, 9, "EB Ouro", "LeftAlign", {"Tracking": 150, "Capitalization": "AllCaps"}),
    "EB Título":         ("Montserrat", "Bold", 18, 20.5, "Paper", "LeftAlign", {"Capitalization": "AllCaps", "Hyphenation": "false"}),
    # para títulos que não cabem em 2 linhas no estilo acima (≈ acima de 90 caracteres)
    "EB Título Longo":   ("Montserrat", "Bold", 15, 17, "Paper", "LeftAlign", {"Capitalization": "AllCaps", "Hyphenation": "false"}),
    "EB Município":      ("Montserrat", "SemiBold", 9, 11, "EB Verde Texto Claro", "LeftAlign", {"Tracking": 40, "Capitalization": "AllCaps"}),
    "EB Selo PLOA":      ("Montserrat", "SemiBold", 7, 8.5, "Paper", "CenterAlign", {"Tracking": 300}),
    "EB Selo Ano":       ("Montserrat", "ExtraBold", 22, 22, "EB Ouro", "CenterAlign", {}),
    "EB Rótulo":         ("Montserrat", "Bold", 7.5, 9, "EB Verde", "LeftAlign", {"Tracking": 120, "Capitalization": "AllCaps"}),
    "EB Objetivo":       ("Calibri", "Regular", 11, 13.5, "EB Texto", "LeftJustified", {"Hyphenation": "false"}),
    "EB OM":             ("Montserrat", "SemiBold", 9, 11, "EB Texto", "LeftAlign", {"Hyphenation": "false"}),
    "EB Célula Rótulo":  ("Montserrat", "SemiBold", 6.5, 8, "EB Cinza", "LeftAlign", {"Tracking": 80, "Capitalization": "AllCaps", "SpaceAfter": 1.5}),
    "EB Célula Valor":   ("Montserrat", "Bold", 12, 14, "EB Texto", "LeftAlign", {}),
    "EB Célula Valor Menor": ("Montserrat", "Bold", 9, 11, "EB Texto", "LeftAlign", {"Hyphenation": "false"}),
    "EB Total Rótulo":   ("Montserrat", "Bold", 7.5, 9, "EB Ouro", "LeftAlign", {"Tracking": 150, "Capitalization": "AllCaps", "SpaceAfter": 1}),
    "EB Total Valor":    ("Montserrat", "ExtraBold", 20, 22, "Paper", "LeftAlign", {}),
    "EB Legenda Imagem": ("Calibri", "Italic", 7, 8.5, "EB Cinza", "RightAlign", {}),
    "EB Rodapé Forte":   ("Montserrat", "Bold", 7.5, 9, "EB Verde Escuro", "LeftAlign", {"Tracking": 60, "Capitalization": "AllCaps"}),
    "EB Rodapé":         ("Calibri", "Italic", 7.5, 9, "EB Cinza", "LeftAlign", {}),
    "EB Rodapé Centro":  ("Montserrat", "Medium", 7, 9, "EB Cinza", "CenterAlign", {"Tracking": 40}),
    "EB Nº Página":      ("Montserrat", "Bold", 11, 13, "Paper", "CenterAlign", {}),
}

PAGINA = "\x00PAGINA\x00"   # marcador do número de página automático

# ---------------------------------------------------------------------------
# Layout (mm, origem no canto superior esquerdo da página)
#   ("forma", nome, camada, x, y, w, h, {fill, stroke, raio})
#   ("imagem", nome, x, y, w, h, raio, rótulo, arquivo_previa)
#   ("texto", nome, x, y, w, h, [(estilo, texto)], {fill, raio, inset, valign, rotulo})
# ---------------------------------------------------------------------------
L, R = MARGEM, PAGE_W - MARGEM           # 12 … 285
COL_D = 158.0                            # coluna direita (dados)
W_D = R - COL_D                          # 127
G = 1.5                                  # calha das células
CEL3 = (W_D - 2 * G) / 3
CEL2 = (W_D - G) / 2

LAYOUT = [
    # ---- Fundo -------------------------------------------------------------
    ("forma", "Faixa do cabeçalho", "Fundo", -BLEED, -BLEED, PAGE_W + 2 * BLEED, 42 + BLEED, {"fill": "EB Verde Escuro"}),
    ("forma", "Filete verde", "Fundo", -BLEED, 42, 170 + BLEED, 1.6, {"fill": "EB Verde Bandeira"}),
    ("forma", "Filete ouro", "Fundo", 170, 42, 70, 1.6, {"fill": "EB Ouro"}),
    ("forma", "Filete azul", "Fundo", 240, 42, 57 + BLEED, 1.6, {"fill": "EB Azul"}),
    ("forma", "Selo PLOA (contorno)", "Fundo", 250, 10, 35, 21, {"stroke": "EB Ouro", "peso": 0.75, "raio": 2.5}),
    ("forma", "Cartão da OM", "Fundo", COL_D, 87, W_D, 19, {"fill": "EB Verde Claro", "raio": 2}),
    ("forma", "Fio do rodapé", "Fundo", L, 188, R - L, 0.35, {"fill": "EB Ouro"}),
    ("forma", "Rodapé verde", "Fundo", -BLEED, 207.6, 170 + BLEED, 2.4 + BLEED, {"fill": "EB Verde Bandeira"}),
    ("forma", "Rodapé ouro", "Fundo", 170, 207.6, 70, 2.4 + BLEED, {"fill": "EB Ouro"}),
    ("forma", "Rodapé azul", "Fundo", 240, 207.6, 57 + BLEED, 2.4 + BLEED, {"fill": "EB Azul"}),
    ("forma", "Marcador da página", "Fundo", 271, 190.5, 14, 14, {"fill": "EB Verde Escuro", "raio": 2}),

    # ---- Imagens -----------------------------------------------------------
    ("imagem", "Logo do C Mil A", L, 8, 19, 26, 0, "Cmdo Mil Área (logo)", "cmila.png"),
    ("imagem", "Foto 1 (destaque)", L, 51, 138, 78, 3, "Foto 1", "foto1.png"),
    ("imagem", "Foto 2", L, 132, (138 - 3) / 2, 46, 3, "Foto 2", "foto3.png"),
    ("imagem", "Foto 3", L + (138 + 3) / 2, 132, (138 - 3) / 2, 46, 3, "Foto 3", "foto2.png"),
    ("imagem", "Distintivo da OM", COL_D + 3.5, 88.5, 11.5, 16, 0, "Beneficiário (distintivo)", "om.png"),
    ("imagem", "Brasão EB", L, 191, 9, 12.5, 0, "Brasão EB", "brasao.png"),

    # ---- Textos ------------------------------------------------------------
    ("texto", "Chamada", 37, 9, 205, 5, [("EB Chamada", "Emenda parlamentar · Banco de Projetos")], {}),
    ("texto", "Título", 37, 15, 205, 17,
        [("EB Título", "Ônibus e equipamentos de apoio")], {"rotulo": "Objeto"}),
    ("texto", "Município", 37, 33, 205, 5.5,
        [("EB Município", "Município: Cruzeiro do Sul - AC")], {"rotulo": "Cidade + Estado"}),
    ("texto", "Selo PLOA", 250, 10, 35, 21,
        [("EB Selo PLOA", "PLOA"), ("EB Selo Ano", "2028")], {"valign": "CenterAlign"}),
    ("texto", "Rótulo Objetivo", COL_D, 51, W_D, 4.5, [("EB Rótulo", "Objetivo")], {}),
    ("texto", "Objetivo", COL_D, 56, W_D, 29.5,
        [("EB Objetivo", "Apoiar o transporte dos militares da Unidade para missões e realização de "
                         "Ações Cívico-Sociais (ACISO) ou em ações junto à Defesa Civil.")],
        {"rotulo": "Justificativa do Objeto"}),
    ("texto", "Rótulo OM", COL_D + 18, 89, W_D - 21, 4.5, [("EB Rótulo", "OM beneficiada")], {}),
    ("texto", "OM beneficiada", COL_D + 18, 93.5, W_D - 21, 12,
        [("EB OM", "Comando de Fronteira Juruá / 61º Batalhão de Infantaria de Selva "
                   "(Cmdo Fron Juruá / 61º BIS)")], {"rotulo": "Beneficiário"}),
    # grade de dados (cada célula = moldura de texto com fundo)
    *[("texto", f"Célula {rot}", COL_D + i * (CEL3 + G), y, CEL3, alt,
       [("EB Célula Rótulo", rot), (est, val)],
       {"fill": "EB Papel", "raio": 1.5, "inset": 2.5, "valign": "CenterAlign", "rotulo": col})
      for y, alt, linha in [
          (108, 17, [("Unidade orçamentária", "EB Célula Valor Menor", "52121 - Comando do Exército", "Funcional Programática (UO)"),
                 ("Ação", "EB Célula Valor", "21A0", "Ação"),
                 ("Modalidade de aplicação", "EB Célula Valor", "90", "(fixo: 90)")]),
          (126.5, 15, [("Função", "EB Célula Valor", "05", "Função"),
                   ("Subfunção", "EB Célula Valor", "153", "Subfunção"),
                   ("Programa", "EB Célula Valor", "6112", "Programa")]),
      ]
      for i, (rot, est, val, col) in enumerate(linha)],
    ("texto", "Célula GND3", COL_D, 143, CEL2, 15,
        [("EB Célula Rótulo", "GND3 · custeio"), ("EB Célula Valor", "-")],
        {"fill": "EB Papel", "raio": 1.5, "inset": 2.5, "valign": "CenterAlign", "rotulo": "Valor GND3"}),
    ("texto", "Célula GND4", COL_D + CEL2 + G, 143, CEL2, 15,
        [("EB Célula Rótulo", "GND4 · investimento"), ("EB Célula Valor", "R$ 982.000,00")],
        {"fill": "EB Papel", "raio": 1.5, "inset": 2.5, "valign": "CenterAlign", "rotulo": "Valor GND4"}),
    ("texto", "Valor total", COL_D, 159.5, W_D, 18.5,
        [("EB Total Rótulo", "Valor total"), ("EB Total Valor", "R$ 982.000,00")],
        {"fill": "EB Verde", "raio": 2, "inset": 3.5, "valign": "CenterAlign", "rotulo": "Valor Total"}),
    ("texto", "Legenda das imagens", L, 179.5, 138, 4, [("EB Legenda Imagem", "Imagens ilustrativas.")], {}),
    ("texto", "Rodapé EB", L + 11, 192.2, 80, 4.2, [("EB Rodapé Forte", "Exército Brasileiro")], {}),
    ("texto", "Rodapé lema", L + 11, 196.6, 80, 4.2, [("EB Rodapé", "Braço Forte – Mão Amiga")], {}),
    ("texto", "Rodapé centro", 90, 195, 117, 4.2,
        [("EB Rodapé Centro", "Banco de Projetos de Emendas Parlamentares · PLOA 2028")], {}),
    ("texto", "Número da página", 271, 190.5, 14, 14, [("EB Nº Página", PAGINA)], {"valign": "CenterAlign"}),
]

CAMADAS = ["Fundo", "Imagens", "Textos"]


# ---------------------------------------------------------------------------
# IDML
# ---------------------------------------------------------------------------
def _num(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def _sid(nome):
    """Identificador sem acentos para o atributo Self."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", nome)
                   if unicodedata.category(c) != "Mn").replace("º", "o")


def _cor(nome):
    if nome is None:
        return "Swatch/None"
    if nome == "Paper":
        return "Color/Paper"
    return f"Color/{_sid(nome)}"


def _path(x, y, w, h):
    y0 = PAGE_H * MM / 2
    x1, y1 = x * MM, y * MM - y0
    x2, y2 = (x + w) * MM, (y + h) * MM - y0
    pts = [(x1, y1), (x1, y2), (x2, y2), (x2, y1)]
    linhas = "".join(
        f'<PathPointType Anchor="{_num(a)} {_num(b)}" LeftDirection="{_num(a)} {_num(b)}" '
        f'RightDirection="{_num(a)} {_num(b)}"/>' for a, b in pts)
    return ('<PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>'
            f"{linhas}</PathPointArray></GeometryPathType></PathGeometry>")


def _cantos(raio):
    if not raio:
        return ""
    r = _num(raio * MM)
    return "".join(f' {c}CornerOption="RoundedCorner" {c}CornerRadius="{r}"'
                   for c in ("TopLeft", "TopRight", "BottomLeft", "BottomRight"))


def _props(x, y, w, h, rotulo=None):
    label = (f'<Label><KeyValuePair Key="Label" Value={quoteattr(rotulo)}/></Label>'
             if rotulo else "")
    return f"<Properties>{label}{_path(x, y, w, h)}</Properties>"


XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
NS = 'xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging"'


def gerar_idml(destino: Path):
    camada_id = {nome: f"uLayer{i}" for i, nome in enumerate(CAMADAS)}
    itens, historias = [], []
    for n, el in enumerate(LAYOUT):
        tipo, nome = el[0], el[1]
        if tipo == "forma":
            _, _, camada, x, y, w, h, o = el
            itens.append(
                f'<Rectangle Self="uR{n}" Name={quoteattr(nome)} ContentType="Unassigned" '
                f'ItemLayer="{camada_id[camada]}" Visible="true" Locked="false" '
                f'FillColor="{_cor(o.get("fill"))}" StrokeColor="{_cor(o.get("stroke"))}" '
                f'StrokeWeight="{_num(o.get("peso", 0))}" '
                f'AppliedObjectStyle="ObjectStyle/$ID/[None]" ItemTransform="1 0 0 1 0 0"'
                f'{_cantos(o.get("raio"))}>{_props(x, y, w, h)}</Rectangle>')
        elif tipo == "imagem":
            _, _, x, y, w, h, raio, rotulo, _arq = el
            itens.append(
                f'<Rectangle Self="uI{n}" Name={quoteattr(nome)} ContentType="GraphicType" '
                f'ItemLayer="{camada_id["Imagens"]}" Visible="true" Locked="false" '
                f'FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0" '
                f'AppliedObjectStyle="ObjectStyle/$ID/[Normal Graphics Frame]" '
                f'ItemTransform="1 0 0 1 0 0"{_cantos(raio)}>{_props(x, y, w, h, rotulo)}'
                f'<FrameFittingOption FittingOnEmptyFrame="FillProportionally" '
                f'FittingAlignment="CenterAnchor"/></Rectangle>')
        else:
            _, _, x, y, w, h, paragrafos, o = el
            sid = f"uS{n}"
            inset = _num(o.get("inset", 0) * MM)
            itens.append(
                f'<TextFrame Self="uT{n}" Name={quoteattr(nome)} ParentStory="{sid}" '
                f'PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
                f'ItemLayer="{camada_id["Textos"]}" Visible="true" Locked="false" '
                f'FillColor="{_cor(o.get("fill"))}" StrokeColor="Swatch/None" StrokeWeight="0" '
                f'AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
                f'ItemTransform="1 0 0 1 0 0"{_cantos(o.get("raio"))}>'
                f'{_props(x, y, w, h, o.get("rotulo"))}'
                f'<TextFramePreference TextColumnCount="1" AutoSizingType="Off" '
                f'VerticalJustification="{o.get("valign", "TopAlign")}" '
                f'FirstBaselineOffset="AscentOffset" IgnoreWrap="false">'
                f'<Properties><InsetSpacing type="list">'
                + "".join(f'<ListItem type="unit">{inset}</ListItem>' for _ in range(4)) +
                '</InsetSpacing></Properties></TextFramePreference></TextFrame>')
            partes = []
            for i, (estilo, texto) in enumerate(paragrafos):
                conteudo = ("<?ACE 18?>" if texto == PAGINA else escape(texto))
                fim = "<Br/>" if i < len(paragrafos) - 1 else ""
                partes.append(
                    f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{_sid(estilo)}">'
                    f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">'
                    f'<Content>{conteudo}</Content>{fim}</CharacterStyleRange></ParagraphStyleRange>')
            historias.append((sid, (
                f'{XML_DECL}<idPkg:Story {NS} DOMVersion="{DOM}">'
                f'<Story Self="{sid}" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" '
                f'TrackChanges="false" StoryTitle={quoteattr(nome)} AppliedNamedGrid="n">'
                f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" '
                f'FrameType="TextFrameType" StoryOrientation="Horizontal" '
                f'StoryDirection="LeftToRightDirection"/>{"".join(partes)}</Story></idPkg:Story>')))

    m = _num(MARGEM * MM)
    spread = (
        f'{XML_DECL}<idPkg:Spread {NS} DOMVersion="{DOM}">'
        f'<Spread Self="uSpread" PageCount="1" BindingLocation="0" AllowPageShuffle="true" '
        f'ItemTransform="1 0 0 1 0 0" ShowMasterItems="true" PageTransitionType="None">'
        f'<Page Self="uPage" Name="6" AppliedMaster="n" OverrideList="" TabOrder="" '
        f'GeometricBounds="0 0 {_num(PAGE_H * MM)} {_num(PAGE_W * MM)}" '
        f'ItemTransform="1 0 0 1 0 {_num(-PAGE_H * MM / 2)}" '
        f'MasterPageTransform="1 0 0 1 0 0" GridStartingPoint="TopOutside" UseMasterGrid="true">'
        f'<MarginPreference ColumnCount="1" ColumnGutter="{_num(5 * MM)}" Top="{m}" Bottom="{m}" '
        f'Left="{m}" Right="{m}" ColumnDirection="Horizontal" '
        f'ColumnsPositions="0 {_num((PAGE_W - 2 * MARGEM) * MM)}"/></Page>'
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
        '<StrokeStyle Self="StrokeStyle/$ID/Solid" Name="$ID/Solid"/>'
        '</idPkg:Graphic>')

    pest = []
    for nome, (fonte, estilo, corpo, entre, cor, alin, extra) in ESTILOS.items():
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

    sangria = _num(BLEED * MM)
    prefs = (
        f'{XML_DECL}<idPkg:Preferences {NS} DOMVersion="{DOM}">'
        f'<DocumentPreference PageHeight="{_num(PAGE_H * MM)}" PageWidth="{_num(PAGE_W * MM)}" '
        'PagesPerDocument="1" FacingPages="false" '
        f'DocumentBleedTopOffset="{sangria}" DocumentBleedBottomOffset="{sangria}" '
        f'DocumentBleedInsideOrLeftOffset="{sangria}" DocumentBleedOutsideOrRightOffset="{sangria}" '
        'DocumentBleedUniformSize="true" PageBinding="LeftToRight" '
        'ColumnDirection="Horizontal" Intent="PrintIntent" StartPageNumber="6" '
        'OverprintBlack="true"/>'
        f'<MarginPreference ColumnCount="1" ColumnGutter="{_num(5 * MM)}" Top="{m}" '
        f'Bottom="{m}" Left="{m}" Right="{m}" ColumnDirection="Horizontal" '
        f'ColumnsPositions="0 {_num((PAGE_W - 2 * MARGEM) * MM)}"/>'
        '<ViewPreference HorizontalMeasurementUnits="Millimeters" '
        'VerticalMeasurementUnits="Millimeters" RulerOrigin="PageOrigin" ShowRulers="true" '
        'ShowFrameEdges="true" GuideSnaptoZone="4" CursorKeyIncrement="0.2834645669"/>'
        '</idPkg:Preferences>')

    camadas = "".join(
        f'<Layer Self="{camada_id[n]}" Name="{n}" Visible="true" Locked="false" '
        f'IgnoreWrap="false" ShowGuides="true" LockGuides="false" UI="true" Expendable="true" '
        f'Printable="true"><Properties><LayerColor type="enumeration">'
        f'{["LightBlue", "Red", "Green"][i]}</LayerColor></Properties></Layer>'
        for i, n in enumerate(CAMADAS))
    lista = " ".join(sid for sid, _ in historias)
    designmap = (
        XML_DECL +
        '<?aid style="50" type="document" readerVersion="6.0" featureSet="257" product="18.0(52)" ?>\n'
        f'<Document {NS} DOMVersion="{DOM}" Self="d" StoryList="{lista}" '
        'Name="Modelo pagina de projeto PLOA 2028" ZeroPoint="0 0" '
        f'ActiveLayer="{camada_id["Textos"]}" '
        'CMYKProfile="Coated FOGRA39 (ISO 12647-2:2004)" RGBProfile="sRGB IEC61966-2.1" '
        'SolidColorIntent="UseColorSettings" AfterBlendingIntent="UseColorSettings" '
        'DefaultImageIntent="UseColorSettings" RGBPolicy="PreserveEmbeddedProfiles" '
        'CMYKPolicy="CombinationOfPreserveAndSafeCMYK" AccurateLABSpots="false">'
        '<idPkg:Graphic src="Resources/Graphic.xml"/>'
        '<idPkg:Styles src="Resources/Styles.xml"/>'
        '<idPkg:Preferences src="Resources/Preferences.xml"/>'
        f'{camadas}'
        '<idPkg:Spread src="Spreads/Spread_uSpread.xml"/>'
        '<Section Self="uSection" Length="1" Name="" ContinueNumbering="false" '
        'IncludeSectionPrefix="false" PageNumberStyle="Arabic" PageStart="uPage" '
        'SectionPrefix="" Marker="" PageNumberStart="6"/>'
        + "".join(f'<idPkg:Story src="Stories/Story_{sid}.xml"/>' for sid, _ in historias) +
        '</Document>')
    container = (
        XML_DECL + '<container version="1.0" '
        'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
        '<rootfile full-path="designmap.xml" media-type="text/xml"/></rootfiles></container>')

    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destino, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/vnd.adobe.indesign-idml-package",
                   compress_type=zipfile.ZIP_STORED)
        def add(nome, texto):
            z.writestr(nome, texto.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        add("META-INF/container.xml", container)
        add("designmap.xml", designmap)
        add("Resources/Graphic.xml", graphic)
        add("Resources/Styles.xml", styles)
        add("Resources/Preferences.xml", prefs)
        add("Spreads/Spread_uSpread.xml", spread)
        for sid, xml in historias:
            add(f"Stories/Story_{sid}.xml", xml)


# ---------------------------------------------------------------------------
# Prévia HTML (mesmo layout; fontes Montserrat e Carlito ≈ Calibri)
# ---------------------------------------------------------------------------
def gerar_previa(destino: Path, imagens: Path | None, numero="6"):
    css_est = []
    for nome, (fonte, estilo, corpo, entre, cor, alin, extra) in ESTILOS.items():
        peso = {"Regular": 400, "Italic": 400, "Medium": 500, "SemiBold": 600,
                "Bold": 700, "ExtraBold": 800}[estilo]
        fam = "'Montserrat'" if fonte == "Montserrat" else "'Calibri','Carlito'"
        css_est.append(
            f".s-{_sid(nome).replace(' ', '-')}{{font-family:{fam},sans-serif;font-weight:{peso};"
            f"font-style:{'italic' if 'Italic' in estilo else 'normal'};font-size:{corpo}pt;"
            f"line-height:{entre}pt;color:{RGB[cor]};"
            f"text-align:{ {'LeftAlign': 'left', 'CenterAlign': 'center', 'RightAlign': 'right', 'LeftJustified': 'justify'}[alin] };"
            f"letter-spacing:{extra.get('Tracking', 0) / 1000}em;"
            f"text-transform:{'uppercase' if extra.get('Capitalization') == 'AllCaps' else 'none'};"
            f"margin-bottom:{extra.get('SpaceAfter', 0)}pt}}")
    divs = []
    for el in LAYOUT:
        tipo = el[0]
        if tipo == "forma":
            _, nome, _, x, y, w, h, o = el
            borda = (f"border:{o.get('peso', 0)}pt solid {RGB[o['stroke']]};" if o.get("stroke") else "")
            divs.append(f'<div title="{html.escape(nome)}" style="left:{x}mm;top:{y}mm;width:{w}mm;'
                        f'height:{h}mm;background:{RGB.get(o.get("fill"), "transparent")};{borda}'
                        f'border-radius:{o.get("raio", 0)}mm;box-sizing:border-box"></div>')
        elif tipo == "imagem":
            _, nome, x, y, w, h, raio, rotulo, arq = el
            src = (imagens / arq).resolve() if imagens else None
            fundo = (f"background:url('{src.as_uri()}') center/{'cover' if raio else 'contain'} no-repeat"
                     if src and src.exists() else "background:#dcd9cf")
            divs.append(f'<div title="{html.escape(nome)}" style="left:{x}mm;top:{y}mm;width:{w}mm;'
                        f'height:{h}mm;{fundo};border-radius:{raio}mm"></div>')
        else:
            _, nome, x, y, w, h, pars, o = el
            ps = "".join(
                f'<p class="s-{_sid(est).replace(" ", "-")}">'
                f'{numero if txt == PAGINA else html.escape(txt)}</p>' for est, txt in pars)
            just = {"CenterAlign": "center", "TopAlign": "flex-start"}[o.get("valign", "TopAlign")]
            divs.append(f'<div title="{html.escape(nome)}" style="left:{x}mm;top:{y}mm;width:{w}mm;'
                        f'height:{h}mm;background:{RGB.get(o.get("fill"), "transparent")};'
                        f'border-radius:{o.get("raio", 0)}mm;padding:{o.get("inset", 0)}mm;'
                        f'box-sizing:border-box;display:flex;flex-direction:column;'
                        f'justify-content:{just};overflow:hidden">{ps}</div>')
    pagina = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Prévia — página de projeto PLOA 2028</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap">
<style>
@page{{size:{PAGE_W}mm {PAGE_H}mm;margin:0}}
html,body{{margin:0;background:#fff}}
.pagina{{position:relative;width:{PAGE_W}mm;height:{PAGE_H}mm;overflow:hidden;background:#fff}}
.pagina>div{{position:absolute}}
p{{margin:0}}
{''.join(css_est)}
</style></head><body><div class="pagina">{''.join(divs)}</div></body></html>"""
    destino.write_text(pagina, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    base = Path(__file__).resolve().parent
    ap.add_argument("--idml", type=Path, default=base / "modelo-pagina-projeto-2028.idml")
    ap.add_argument("--previa", type=Path, default=None, help="Gera também a prévia HTML")
    ap.add_argument("--imagens", type=Path, default=None,
                    help="Pasta com foto1.png, foto2.png, foto3.png, cmila.png, om.png, brasao.png (só prévia)")
    a = ap.parse_args()
    gerar_idml(a.idml)
    print(f"IDML: {a.idml}")
    if a.previa:
        gerar_previa(a.previa, a.imagens)
        print(f"Prévia: {a.previa}")


if __name__ == "__main__":
    main()
