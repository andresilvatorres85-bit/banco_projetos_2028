# Modelos da página de projeto — cartilha PLOA 2028

Três modelos de página de projeto, **editáveis no Adobe InDesign**, com
paleta de **baixa carga de tinta**: fundos claros ou tintas suaves, cores
médias só em blocos pequenos e tons escuros apenas no texto.

![Visão geral dos três modelos](visao-geral-modelos.png)

| Modelo | Conceito | Arquivo IDML | Prévia |
|---|---|---|---|
| **A — Institucional** | Evolução do primeiro modelo: cabeçalho claro em verde-suave, selo "PLOA 2028" em ouro, foto de destaque + 2 fotos, dados em grade e valor total em bloco verde-médio. | `modelo-A-institucional.idml` | `previa-modelo-A-institucional.png` |
| **B — Editorial** | Meia página com **foto sangrada**, faixa vertical verde-ouro-azul e duas fotos com moldura branca "sobrepostas". Na coluna de dados: título grande, objetivo, cartão da OM com distintivo, bloco **"Classificação orçamentária"** (UO e Ação; Função, Subfunção, Programa e Modalidade), **valor total em faixa de destaque** e GND3/GND4 em células próprias. Selo "PLOA 2028" em ouro no topo. | `modelo-B-editorial.idml` | `previa-modelo-B-editorial.png` |
| **C — Painel** | Topo areia com **faixa diagonal** verde e filete ouro trazendo "PLOA 2028" e a **funcional programática** completa; **tira de 3 fotos**; embaixo, objetivo e cartão da OM à esquerda e, à direita, a mesma disposição de dados do modelo B: **"Classificação orçamentária"** em células, **valor total em faixa de destaque** e GND3/GND4 em células próprias. | `modelo-C-painel.idml` | `previa-modelo-C-painel.png` |

`previas-modelos-2028.pdf` reúne as três prévias. As fotos e logotipos das
prévias são do projeto "Ônibus e equipamentos de apoio" (cartilha do Acre),
só para ilustrar; nos IDML as molduras de imagem vêm vazias.

## O que vem em cada IDML

- Página A4 paisagem (297 × 210 mm), sangria de 3 mm, margens de 12 mm,
  réguas em milímetros, número de página automático (começa em 6).
- Camadas **Textos**, **Imagens** e **Fundo** (nessa ordem, de cima para baixo).
- Rodapé com brasão do Exército, "Exército Brasileiro / Braço Forte – Mão Amiga"
  e número da página.
- Molduras **nomeadas** (painel Camadas) e com **Rótulo de script** igual à
  coluna da planilha de controle que as alimenta (Janela › Utilitários ›
  Rótulo de script): `Objeto`, `Justificativa do Objeto`, `Beneficiário`,
  `Cidade + Estado`, `Ação`, `Função`, `Subfunção`, `Programa`,
  `Valor GND3`, `Valor GND4`, `Valor Total`, `Funcional Programática`,
  `Cmdo Mil Área (logo)`, `Foto 1` a `Foto 3` etc.
- Molduras de imagem configuradas para **Preencher proporcionalmente**.
- Molduras do **brasão do C Mil A** e do **distintivo da OM** em **forma de
  escudo** (topo e laterais retos, base curva em ponta): o InDesign recorta a
  imagem pelo contorno, e só o brasão aparece sobre fundos coloridos, sem as
  pontas retas do arquivo. Se um brasão tiver outro formato, ajuste os pontos
  da moldura com a Ferramenta de seleção direta (ou use um PNG com fundo
  transparente).
- Amostras CMYK e estilos de parágrafo com prefixo **EB**.

## Paleta (CMYK) — baixa carga de tinta

| Amostra | C M Y K | Carga total | Uso |
|---|---|---|---|
| EB Verde Claro | 12 0 10 0 | 22% | fundos de cabeçalho, cartões, rodapé |
| EB Areia | 3 4 12 0 | 19% | fundos de células e do topo (C) |
| EB Azul Claro | 15 5 0 0 | 20% | faixa da funcional (C) |
| EB Ouro Claro | 0 6 30 0 | 36% | reserva para destaques |
| EB Ouro | 0 25 90 0 | 115% | selos (A, B), filetes, diagonal (C), círculo da página (C) |
| EB Verde Médio | 65 10 55 0 | 130% | valor total (A), diagonal (C), detalhes |
| EB Verde Bandeira | 90 5 100 0 | 195% | só filetes finos |
| EB Azul | 90 55 0 0 | 145% | filetes e textos de destaque |
| EB Verde | 80 25 70 10 | 185% | títulos e rótulos (texto) |
| EB Texto | 70 50 60 55 | 235% | só texto corrido |
| EB Cinza | 45 30 40 5 | 120% | textos secundários |

Nenhum fundo grande passa de 130% de carga total. O tom mais escuro aparece
só em texto.

## Tipografia

Montserrat (títulos, rótulos, valores) e Calibri (objetivo, legendas), as
mesmas fontes já usadas nas cartilhas. Principais estilos:

| Estilo | A | B | C |
|---|---|---|---|
| EB Título | Montserrat Bold 18/20,5 | Montserrat ExtraBold 21/23,5 | Montserrat Bold 19/22 |
| EB Título Longo (títulos com mais de ~90 caracteres) | 15/17 | 17/19,5 | 15,5/18 |
| EB Objetivo (Calibri, justificado) | 11/13,5 | 10,5/13 | 10,5/13 |
| EB Total Valor (Montserrat ExtraBold) | 20 pt, branco | **27 pt**, verde | 24 pt, verde |
| EB Célula Rótulo / Valor | 6,5 / 12 pt | 6,5 / 11 pt | 6,5 / 11 pt |

Os três modelos foram testados nas prévias com os textos mais longos da base
atual (870 projetos): título de 104 caracteres (com `EB Título Longo`),
objetivo de 399 caracteres, nome de OM de 98 caracteres e valor de
R$ 31.800.000,00. Tudo coube nas molduras.

## Objeto e objetivo sempre com a maior fonte possível

O script **`ajustar_textos.jsx`** deixa o **Objeto** (título) e a
**Justificativa do Objeto** (objetivo) de cada página com o **maior corpo que
cabe na moldura**: textos curtos crescem, textos longos diminuem até caber.
Ele encontra as molduras pelo Rótulo de script, em todas as páginas do
documento, e ajusta a entrelinha junto com o corpo.

| Moldura (Rótulo de script) | Corpo mínimo | Corpo máximo | Entrelinha |
|---|---|---|---|
| Objeto | 12 pt | 34 pt | 114% do corpo |
| Justificativa do Objeto | 8 pt | 20 pt | 123% do corpo |

Para usar: copie `ajustar_textos.jsx` para a pasta de scripts do InDesign
(Janela › Utilitários › Scripts › clique com o botão direito em "Usuário" ›
Mostrar no Explorer/Finder), abra a cartilha e dê clique duplo no script.
Rode de novo sempre que um texto mudar. Ctrl+Z desfaz tudo de uma vez. Se
algum texto não couber nem no corpo mínimo, o script avisa. As prévias usam
a mesma regra. Os limites ficam na tabela `AJUSTE` de `gerar_modelo_pagina.py`.

## Como usar no InDesign

1. Abra o `.idml` do modelo escolhido (Arquivo › Abrir) e salve como `.indd`.
2. Para cada projeto, duplique a página e substitua textos e imagens; os
   estilos já estão aplicados. Ao final, rode `ajustar_textos.jsx`.
3. Para preencher em lote, use **Mesclagem de dados** com um arquivo exportado
   da planilha de controle (só as propostas "Aguardando Cadastramento"),
   trocando o texto de exemplo de cada moldura pelo campo indicado no Rótulo
   de script.

## Observações

- Os IDML foram gerados por script e **ainda não foram abertos no InDesign**.
  Na primeira abertura, confira se estilos, cores e camadas vieram como
  descritos aqui.
- O ETL atual do app (`etl/build.py`) lê o texto das páginas **no layout
  antigo**. Páginas nestes novos layouts exigem ajustar essa leitura ou ler os
  dados direto da planilha de controle, como planejado para o PLOA 2028.
- Para mudar medidas, cores ou estilos em lote, edite `gerar_modelo_pagina.py`
  (funções `modelo_a`, `modelo_b`, `modelo_c` e a paleta `CORES`) e gere de novo:

  ```bash
  python3 cartilha/gerar_modelo_pagina.py --previas previas/ --imagens pasta-com-imagens/
  ```
