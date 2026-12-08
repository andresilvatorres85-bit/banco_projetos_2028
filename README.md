# Banco de Projetos — Emendas Parlamentares ao PLOA 2028

Aplicativo web estático para consulta e visualização do **Banco de Projetos de
Emendas Parlamentares do Exército Brasileiro** na edição do **PLOA 2028**,
gerado automaticamente a partir das cartilhas em PDF.

Nova edição do app do PLOA 2027
([`banco-projetos-emendas`](https://github.com/andresilvatorres85-bit/banco-projetos-emendas)):
**mesma estrutura e funcionamento, novo layout e design**.

**Como publicar:** siga o passo a passo em [`DEPLOY.md`](DEPLOY.md).

**Modelos da página de projeto (InDesign, PLOA 2028):** três opções em [`cartilha/`](cartilha/README.md).

**Layout das cartilhas (InDesign):** medidas, fontes e cores da página de
projeto em [`docs/especificacao-cartilha.md`](docs/especificacao-cartilha.md).

## O que o app faz

- Lista os projetos extraídos página a página das cartilhas, com título,
  cidade/UF, OM beneficiada, valor total, órgão gestor e Comando Militar de
  Área.
- **6 filtros combináveis** (OM → Cidade → Estado → Ação Orçamentária →
  C Mil A → Órgão Gestor); as opções de cada filtro se restringem conforme os
  demais.
- **Página de detalhe** com todos os campos extraídos (objetivo, unidade
  orçamentária, função/subfunção/programa, GND3/GND4/total).
- **Espelho LEXOR de cada proposta** (visualização e download em PDF no
  detalhe do projeto), no mesmo layout do "Relatório de espelho de Emendas"
  da aba LEXOR do App Gestão A4.6. Gerado por `etl/gerar_espelhos.py` a
  partir da planilha; tabela de ações em `etl/config/lexor_acoes.json` e
  cabeçalho (PLN/PLOA) em `etl/config/espelho_lexor.json`.
- **Download e visualização do PDF da página do projeto** (não da cartilha
  inteira), inclusive no app instalado na tela de início.
- Filtros e projeto aberto refletidos na URL (links compartilháveis); modo
  embutido (`?embed=1`) para uso dentro de outros sistemas.
- Estado 100% no navegador de cada usuário (site estático, sem backend).

## Novo layout e design (edição 2028)

- Identidade visual própria: base clara, verde-floresta institucional e as
  cores do brasão (verde, amarelo-ouro e azul) como acentos; **tema escuro**
  automático conforme o sistema do usuário.
- Cabeçalho com selo **PLOA 2028** e faixa de aviso de edição configurável.
- **Indicadores** que acompanham os filtros: nº de projetos, valor total,
  custeio (GND3) e investimento (GND4).
- **Filtros em coluna lateral fixa** no computador e em **painel inferior**
  no celular; filtros ativos aparecem como *chips* removíveis.
- Cartões com barra proporcional custeio × investimento.
- Detalhe do projeto em **gaveta lateral** (tela cheia no celular).
- Ícones próprios; o PWA "Emendas EB 2028" instala separado do app de 2027.

## Parâmetros da edição

`etl/config/app.json`:

| Campo | Uso |
|---|---|
| `exercicio` | Ano do PLOA exibido no selo e no rodapé (gravado no `projects.json`). |
| `repo_dados` | Repositório (dono/nome) com as cartilhas em PDF. |
| `aviso_edicao` | Texto da faixa de aviso no topo; `""` oculta a faixa. |

> Enquanto as cartilhas do PLOA 2028 não forem publicadas, `repo_dados`
> aponta para o repositório atual (`andresilvatorres85-bit/cartilhas`) e a
> faixa de aviso informa que os projetos exibidos são a base de referência.
> Quando houver um repositório próprio para 2028, troque `repo_dados` aqui e
> `REPO_DADOS` em `.github/workflows/build-deploy.yml`.

## Regras de classificação

- **C Mil A por UF**, com a exceção de **MG por município**: Uberlândia e
  Araguari → CMP; demais municípios mineiros → CML (`etl/config/c_mil_a.json`).
- **Órgão Gestor pela coluna ODS da planilha de controle** das propostas: o
  script `etl/importar_ods.py` casa cada página das cartilhas com a proposta
  "Aguardando Cadastramento" correspondente e grava só o ODS de cada página em
  `etl/config/ods_planilha.json` (a planilha não vai para o repositório).
- **IMBEL como filtro adicional**: projetos da Unidade Orçamentária `52221`
  (Indústria de Material Bélico — as cartilhas da IMBEL) aparecem também no
  filtro **IMBEL**, mantendo o ODS como órgão principal
  (`orgaos_adicionais_por_uo` em `etl/config/orgao_gestor.json`).
- **Páginas sem par na planilha** (ex.: proposta que mudou de status depois
  da impressão, ou cartilha nova ainda não importada) usam a regra pela
  **Ação Orçamentária** (`etl/config/orgao_gestor.json`), com a regra especial
  da Ação `2000` (UO `52221` → **IMBEL**; caso contrário → **SEF**) e a regra
  por título (cursos profissionalizantes → **COTER**). O detalhe do projeto
  indica "definido pela ação orçamentária" nesses casos, e o
  `build_report.json` lista essas páginas.
- **Códigos de Ação não mapeados** nunca recebem classificação inferida: o
  projeto aparece com selo **"⚠ a confirmar"** e o código é listado no
  `build_report.json`.

## Estrutura

```
├── etl/
│   ├── build.py                 # pipeline: lista PDFs → extrai → classifica → divide
│   ├── importar_ods.py          # lê a planilha de controle e gera config/ods_planilha.json
│   ├── requirements.txt
│   └── config/
│       ├── app.json             # exercício, repositório de dados, aviso de edição
│       ├── ods_planilha.json    # órgão gestor (ODS) por página — gerado por importar_ods.py
│       ├── orgao_gestor.json    # tabela Ação → Órgão Gestor (editável)
│       └── c_mil_a.json         # tabela UF → C Mil A + regra de MG (editável)
├── site/
│   ├── index.html               # aplicativo (HTML+CSS+JS em arquivo único)
│   ├── manifest.webmanifest     # PWA "Emendas EB 2028"
│   ├── icon-*.png, assets/brasao.png
│   ├── data/                    # gerado pelo ETL (projects.json, build_report.json)
│   └── pdfs/, previews/         # gerados pelo ETL (1 página por projeto)
├── cartilha/                      # 3 modelos da página de projeto (IDML + prévias)
├── docs/especificacao-cartilha.md   # medidas e formatação da cartilha (InDesign)
├── .github/workflows/build-deploy.yml  # build diário + deploy no GitHub Pages
└── DEPLOY.md
```

## Desenvolvimento local

```bash
pip install -r etl/requirements.txt   # requer também poppler-utils (pdftotext/pdftoppm)
python3 etl/build.py                  # ou --local-dir <pasta-com-pdfs>
cd site && python3 -m http.server 8000
```
