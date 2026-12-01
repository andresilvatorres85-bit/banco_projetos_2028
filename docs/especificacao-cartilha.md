# Especificação da cartilha (InDesign) — referência para o modelo 2028

Levantamento feito sobre a cartilha do **Acre** (edição PLOA 2027):
`01. Cartilha Acre ASSESSORES (17 SET 26).indd` e o PDF exportado desse
mesmo documento (Adobe InDesign 21.6, Windows).

> **Como foi medido.** O `.indd` é um formato binário fechado: dele foram
> lidos os metadados XMP (fontes, arquivos vinculados, amostras de cor,
> miniaturas e histórico). Estilos de parágrafo e as configurações de
> margem/grade não são legíveis sem o InDesign. Posições, tamanhos, fontes e
> cores da página de projeto foram medidos no PDF exportado, que reproduz o
> documento com exatidão. Valores em milímetros, a partir do canto superior
> esquerdo da página.

![Página de projeto com as medidas anotadas](especificacao-pagina-projeto.png)

## 1. Documento

| Item | Valor |
|---|---|
| Formato | A4 paisagem — **297 × 210 mm** (841,89 × 595,28 pt) |
| Sangria no PDF exportado | nenhuma (todas as caixas = 297 × 210 mm) |
| Criação / versões | criado em 19/03/2025 no InDesign 20.2; última gravação em 21/09/2026 no InDesign 21.6 |
| Amostras nomeadas | apenas as padrão (Preto, Papel, Registro). As cores de identidade vêm das artes vinculadas. |
| PDF de "assessores" | contém só as páginas de projeto (numeração 6 a 12 no Acre) |

## 2. Estrutura da cartilha (arquivos vinculados)

O documento é montado com peças vinculadas, todas em
`F:\ORÇAMENTO\2026\1. Estrutura\1. Estrutura Cartilhas Emendas Individuais\`:

| Ordem | Peça | Arquivo |
|---|---|---|
| 01 | Capa (por estado) | `01. Capas Emendas Individuais/01.01 Capa Estados/01.01 Capa Emenda Individual (Acre 2027).psd` |
| 02 | Folha de rosto | `02. Folha de Rosto 2027.psd` |
| 03 | Informações complementares | `03. Folha de Informação Complementares.psd` |
| 04 | Sumário (por estado) | `04. Sumário/04.01 Sumário Estados/04.01 Sumário (Acre).psd` |
| 05 | Folha coringa (capa esverdeada) | `05. Folha Coringa Capa Esverdeada 2027 (Emendas Individuais).pdf` |
| 06 | Mapa do estado (página direita) | `06. Folha Mapas (Direita)/06.01 Folha Mapa Acre.psd` |
| 07 | **Fundo da página de projeto** | `07. Layout página da emenda.ai` (29,7 × 21 cm) |
| 07.1 | **Tabela da página de projeto** | `2. Banco de Imagens 2027/07.1 Tabela página da emenda.ai` (29,7 × 21 cm) |
| 08 | Folha coringa branca (direita) | `08. Folha Coringa Branca (Direita).psd` |
| 09 | Fechamento (esquerda) | `09. Folha de Fechamento (Esquerda).psd` |
| 10 | Fechamento (direita) | `10. Folha de Fechamento (Direita).psd` |
| 11 | Contracapa | `11. Contra capa.psd` |

Imagens dos projetos, brasões e distintivos vêm de
`F:\ORÇAMENTO\2026\2. Banco de Imagens 2027\` (ex.: `CMA.png`,
`Cmdo Fron AC_4º BIS.png`, `Brasão EB.psd`) e de pastas locais.

Miniaturas guardadas no `.indd` (capa e folha de rosto):

![Capa e folha de rosto](miniaturas-capa-rosto.jpg)

## 3. Página de projeto — composição

Camadas:

1. **Fundo** (`07. Layout página da emenda.ai`): fios dourados e assinatura
   "Exército Brasileiro — Braço Forte · Mão Amiga".
2. **Tabela** (`07.1 Tabela página da emenda.ai`): os fundos das células são
   arte (imagem); só o texto por cima é editável.
3. **InDesign**: título, objetivo, textos da tabela, fotos nas molduras
   hexagonais, logo do C Mil A, distintivo da OM e número da página.

### 3.1 Posições e tamanhos

| Elemento | Posição (x, y) | Tamanho | Observação |
|---|---|---|---|
| Margens aparentes | 12,7 em todos os lados | área útil 12,7 → 284,3 × 12,7 → 197,3 | 12,7 mm = 0,5 pol (inferido pelos alinhamentos) |
| Fio superior | 0; 6,4 | 297 × 0,7 | dourado #FBB436 |
| Fios inferiores | 0–105 e 191,3–297; y 202,9 | espessura 0,7 | dourado #FBB436; nº da página entre os dois |
| Logo do C Mil A | 12,7; 12,7 | 18,9 × 26,0 | imagem |
| Título | 38,7; 10,7 | caixa até x 284,3 | ver tipografia |
| Objetivo | 38,7; 21,3 | caixa 38,7 → 284,3 | 1 a 2 linhas |
| Hexágono superior | 43,2; 53,7 | 59,9 × 68,5 | |
| Hexágono inferior esquerdo | 12,7; 105,8 | 59,9 × 68,5 | |
| Hexágono inferior direito | 73,5; 105,8 | 59,9 × 68,5 | |
| "Imagens Ilustrativas." | x ≈ 8; y ≈ 128 | — | texto vertical |
| Distintivo da OM | 201,7; 53,7 | 18,5 × 26,1 | centralizado sobre a tabela |
| Tabela | 138,0; 84,0 | 146,3 × 85,1 (até y 169,1) | ver 3.3 |
| Assinatura do Exército | 13,0; 182,0 | 36,4 × 15,3 | parte da arte .ai |
| Número da página | centralizado; y 197,3 | — | |

Hexágonos: regulares, com ponta para cima (largura/altura = 0,874 ≈ √3/2;
lado ≈ 34,25 mm), encaixados em colmeia com ≈0,9 mm entre eles.

### 3.2 Tipografia e cores

| Texto | Fonte | Tamanho | Cor | Alinhamento |
|---|---|---|---|---|
| Título | Calibri Bold | **20 pt**; **17 pt** em títulos longos (ajuste manual) | #616049 | esquerda, caixa alta |
| Objetivo | Calibri Regular | **16 pt**, entrelinha ≈19,3 pt (6,8 mm) | #6A644E | justificado; começa com "Objetivo:" |
| Município (tabela) | Nirmala UI Bold | 12 pt | #231F20 | centralizado |
| Rótulos da tabela (OM BENEFICIADA) | Nirmala UI Bold | 12 pt | dourado #EDAF3C | centralizado |
| Rótulos da tabela (UO, Ação, …) | Nirmala UI Bold | 9,5 pt | dourado #EDAF3C | centralizado |
| Nome da OM | Nirmala UI Bold | 9,5 pt | #17171C | centralizado |
| Valores da tabela | Nirmala UI Bold | 12 pt (UO: 9,5 pt) | #17171C / #231F20 | centralizado |
| Número da página | Minion Pro Regular | 18 pt | #231F20 | centralizado |
| "Imagens Ilustrativas." | Minion Pro Regular | 8 pt | #231F20 | vertical |

Cores em RGB conforme o PDF exportado (o documento trabalha em CMYK).

### 3.3 Tabela

- Largura total **146,3 mm**: 3 colunas de **48,3 mm**, com **0,7 mm** entre elas
  (x 138,0–186,3 · 187,0–235,3 · 236,0–284,3).
- 9 linhas de **8,4 mm** de altura, uma a cada **≈9,7 mm**
  (y 84,0 · 93,2 · 102,7 · 112,1 · 121,9 · 131,6 · 141,4 · 151,0 · 160,7).

| # | Conteúdo | Colunas | Fundo | Texto |
|---|---|---|---|---|
| 1 | `MUNICÍPIO: CIDADE - UF` | 1 (largura total) | cinza #D1D6DA | escuro, 12 pt |
| 2 | `OM BENEFICIADA` | 1 | preto #18171C | dourado, 12 pt |
| 3 | Nome da OM | 1 | dourado #FAB435 | escuro, 9,5 pt |
| 4 | `UNIDADE ORÇAMENTÁRIA` · `AÇÃO` · `MODALIDADE DE APLICAÇÃO` | 3 | preto | dourado, 9,5 pt |
| 5 | `52121 - Comando do Exército` · código da ação · modalidade | 3 | dourado | escuro, 9,5 / 12 pt |
| 6 | `FUNÇÃO` · `SUBFUNÇÃO` · `PROGRAMA` | 3 | preto | dourado, 9,5 pt |
| 7 | função · subfunção · programa | 3 | dourado | escuro, 12 pt |
| 8 | `GND3` · `GND4` · `TOTAL` | 3 | preto | dourado, 9,5 pt |
| 9 | valores em `R$ 0.000,00` (vazio = `-`) | 3 | dourado | escuro, 12 pt |

## 4. Fontes do documento

| Família | Estilos | Uso observado |
|---|---|---|
| Calibri | Light, Light Italic, Regular, Italic, Bold, Bold Italic | título e objetivo |
| Nirmala UI | Semilight, Regular, Bold | tabela |
| Minion Pro | Regular | número da página, "Imagens Ilustrativas." |
| Montserrat | Regular, Medium, SemiBold, Bold, ExtraBold, Black | presente no documento; pelas miniaturas, nas capas/folha de rosto/sumário |
| Swiss 721 BT | Roman, Black | presente no documento; pelas miniaturas, nas capas/folha de rosto/sumário |

## 5. Relação com o aplicativo (ETL)

O `etl/build.py` lê o texto de cada página com `pdftotext -layout`. Funciona
porque título, objetivo e valores da tabela são texto real; os fundos da
tabela são arte. Pontos que dependem deste layout:

- 1 projeto por página.
- Linha `MUNICÍPIO: CIDADE - UF` (o ETL a usa como âncora).
- Título e "Objetivo:" acima do município.
- Linha da UO no formato `52121 - Nome   AÇÃO   MODALIDADE`.
- Cabeçalhos `FUNÇÃO … SUBFUNÇÃO` e `GND3 … TOTAL`, com valores em `R$`.
- Em algumas páginas, o rótulo `OM BENEFICIADA` não aparece na camada de
  texto; o ETL já trata esse caso.

**Ao redesenhar a cartilha de 2028**, se mudar a ordem das linhas da tabela,
os rótulos ou o formato do município, o ETL precisa ser ajustado junto.
Converter textos em contornos ou incorporá-los à arte impede a extração.
