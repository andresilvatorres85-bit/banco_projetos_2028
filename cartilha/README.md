# Modelo da página de projeto — cartilha PLOA 2028

Novo layout da página de projeto da cartilha, **editável no Adobe InDesign**.

| Arquivo | O que é |
|---|---|
| `modelo-pagina-projeto-2028.idml` | Modelo para o InDesign (abra com **Arquivo › Abrir** e salve como `.indd`) |
| `previa-pagina-projeto-2028.png` / `.pdf` | Prévia do layout preenchido com um projeto do Acre (fotos e logos só na prévia) |
| `gerar_modelo_pagina.py` | Gera o IDML e a prévia a partir das medidas definidas no próprio script |

![Prévia](previa-pagina-projeto-2028.png)

## O que vem no IDML

- **Página** A4 paisagem (297 × 210 mm), sangria de 3 mm, margens de 12 mm,
  réguas em milímetros, número de página automático (começa em 6).
- **Camadas:** `Fundo` (faixas, filetes, cartões), `Imagens` (molduras vazias)
  e `Textos`.
- **Molduras nomeadas** no painel Camadas (ex.: "Título", "Foto 1",
  "Valor total") e com **Rótulo de script** igual à coluna da planilha de
  controle que as alimenta (Janela › Utilitários › Rótulo de script).
- **Amostras CMYK** e **estilos de parágrafo** com prefixo `EB`.

As molduras de imagem já estão configuradas para **Preencher
proporcionalmente** ao receber uma foto.

## Composição (medidas em mm)

| Bloco | Posição (x, y) | Tamanho | Conteúdo / coluna da planilha |
|---|---|---|---|
| Faixa do cabeçalho | 0, 0 (com sangria) | 297 × 42 | fundo `EB Verde Escuro` |
| Filete tricolor | y 42 | altura 1,6 | verde 0–170 · ouro 170–240 · azul 240–297 |
| Logo do C Mil A | 12, 8 | 19 × 26 | **Cmdo Mil Área** |
| Chamada | 37, 9 | 205 × 5 | texto fixo |
| Título | 37, 15 | 205 × 17 | **Objeto** (até 2 linhas; acima de ~90 caracteres use `EB Título Longo`) |
| Município | 37, 33 | 205 × 5,5 | **Cidade** + **Estado** |
| Selo PLOA 2028 | 250, 10 | 35 × 21 | contorno `EB Ouro` |
| Foto 1 (destaque) | 12, 51 | 138 × 78 | cantos de 3 mm |
| Fotos 2 e 3 | 12 e 82,5; 132 | 67,5 × 46 cada | cantos de 3 mm |
| Objetivo | 158, 56 | 127 × 29,5 | **Justificativa do Objeto** (até ~400 caracteres) |
| Cartão da OM | 158, 87 | 127 × 19 | **Beneficiário** + distintivo (11,5 × 16) |
| Grade de dados | 158, 108 | 3 colunas de 41,3 (calha 1,5) | UO · Ação · Modalidade / Função · Subfunção · Programa |
| GND3 e GND4 | 158, 143 | 2 colunas de 62,75 | **Valor GND3**, **Valor GND4** (0 → "-") |
| Valor total | 158, 159,5 | 127 × 18,5 | **Valor Total** em destaque |
| Rodapé | y 188–210 | — | brasão, "Exército Brasileiro / Braço Forte – Mão Amiga", nº da página |

A Unidade Orçamentária vem do 2º segmento da **Funcional Programática**
(`52121 - Comando do Exército`) e a Modalidade de Aplicação é fixa (**90**).

## Tipografia (estilos de parágrafo)

| Estilo | Fonte | Corpo / entrelinha | Cor |
|---|---|---|---|
| EB Chamada | Montserrat SemiBold, caixa alta, tracking 150 | 7,5 / 9 pt | EB Ouro |
| EB Título | Montserrat Bold, caixa alta | 18 / 20,5 pt | Papel (branco) |
| EB Título Longo | Montserrat Bold, caixa alta | 15 / 17 pt | Papel (branco) |
| EB Município | Montserrat SemiBold, caixa alta | 9 / 11 pt | EB Verde Texto Claro |
| EB Rótulo | Montserrat Bold, caixa alta, tracking 120 | 7,5 / 9 pt | EB Verde |
| EB Objetivo | Calibri Regular, justificado | 11 / 13,5 pt | EB Texto |
| EB OM | Montserrat SemiBold | 9 / 11 pt | EB Texto |
| EB Célula Rótulo | Montserrat SemiBold, caixa alta | 6,5 / 8 pt | EB Cinza |
| EB Célula Valor / Valor Menor | Montserrat Bold | 12 / 14 pt · 9 / 11 pt | EB Texto |
| EB Total Rótulo / Total Valor | Montserrat Bold / ExtraBold | 7,5 / 9 pt · 20 / 22 pt | EB Ouro / Papel |
| EB Selo PLOA / Selo Ano | Montserrat SemiBold / ExtraBold | 7 pt · 22 pt | Papel / EB Ouro |
| EB Legenda Imagem, EB Rodapé | Calibri Italic | 7–7,5 pt | EB Cinza |
| EB Rodapé Forte, EB Rodapé Centro, EB Nº Página | Montserrat Bold / Medium / Bold | 7,5 · 7 · 11 pt | — |

Montserrat e Calibri já são usadas nas cartilhas atuais.

## Cores (CMYK)

| Amostra | C M Y K | Uso |
|---|---|---|
| EB Verde Escuro | 88 50 80 60 | cabeçalho, marcador da página |
| EB Verde | 85 35 75 25 | valor total, rótulos |
| EB Verde Claro | 12 0 10 0 | cartão da OM |
| EB Verde Texto Claro | 20 0 15 0 | município sobre o verde |
| EB Verde Bandeira | 95 15 100 5 | filetes |
| EB Ouro | 5 25 90 0 | filetes, selo, rótulos sobre o verde |
| EB Azul | 100 75 10 5 | filetes |
| EB Papel | 3 3 8 0 | células da grade |
| EB Texto | 75 55 65 70 | textos |
| EB Cinza | 45 30 40 10 | rótulos das células, legendas |

## Como usar no InDesign

1. Abra o `.idml` e salve como `.indd` (o modelo).
2. Para cada projeto, duplique a página e substitua textos e imagens; os
   estilos já estão aplicados.
3. Para preencher em lote, use **Janela › Utilitários › Mesclagem de dados**
   com um arquivo exportado da planilha de controle (só as propostas
   "Aguardando Cadastramento"), trocando o texto de exemplo de cada moldura
   pelo campo correspondente indicado no Rótulo de script.

## Observações

- O IDML foi gerado por script e **ainda não foi aberto no InDesign**.
  Confira na primeira abertura se estilos, cores e camadas vieram como
  descritos aqui.
- O ETL atual do app (`etl/build.py`) lê o texto das páginas **no layout
  antigo**. Páginas neste novo layout exigem ajustar a leitura, ou ler os
  dados direto da planilha de controle, como planejado para o PLOA 2028.
- Para mudar medidas, cores ou estilos em lote, edite as listas no início de
  `gerar_modelo_pagina.py` e gere de novo:

  ```bash
  python3 cartilha/gerar_modelo_pagina.py --previa previa.html --imagens pasta-com-imagens/
  ```
