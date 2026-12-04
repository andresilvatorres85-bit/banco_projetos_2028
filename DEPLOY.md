# DEPLOY.md — Publicação no GitHub Pages

O site é publicado **gratuitamente** pelo GitHub Pages em
`https://andresilvatorres85-bit.github.io/banco_projetos_2028/` e é
**reconstruído automaticamente todos os dias** a partir do repositório do
gerador das cartilhas (`cartilhas_2028`: planilha **Propostas_2028**, banco
de imagens e brasões).

## Como os dados chegam ao app

```
cartilhas_2028 (privado)                      banco_projetos_2028 (este)
  Propostas_2028.xlsx ─┐
  banco-de-imagens/  ──┼─ gerador/gerar_cartilhas.py ─► saida/propostas.json ─┐
  imagens/cmil, om/  ──┘                                saida/.paginas/*.pdf ─┴─ etl/build_gerador.py
                                                                                   ► site/data/projects.json
                                                                                   ► site/pdfs, site/previews
                                                                                   ► site/img (fotos do banco)
```

- As fotos de cada projeto vêm do **banco de imagens** do `cartilhas_2028`
  (as mesmas da página da cartilha): o build converte as 3 fotos de cada
  objeto para WebP em `site/img/<objeto>/` (1280 px para o detalhe e uma
  versão de 640 px para os cartões), respeitando o ponto focal do catálogo.
- Cada proposta vira um projeto com **id = Nr Proposta** (o número aparece no
  cartão e no detalhe; o link `#projeto=20270007` abre direto a proposta).
- O que faltou na geração (brasão ou distintivo ausente, distintivo
  provisório, imagem, campo vazio, Valor Total ≠ GND3 + GND4, texto que não
  coube) vai em `pendencias` e aparece no app como **⚠ N pendências** no
  cartão e como lista ao abrir o detalhe. Ao enviar o item que falta para o
  `cartilhas_2028`, o próximo build regera a página e a pendência some.

## 1. Habilitar o GitHub Pages (fonte: GitHub Actions)

1. No repositório, vá em **Settings → Pages**.
2. Em **Build and deployment → Source**, escolha **"GitHub Actions"**
   (não "Deploy from a branch").

## 2. Dar acesso ao repositório de dados (segredo `CARTILHAS_TOKEN`)

O `cartilhas_2028` é privado (contém a planilha), então o workflow precisa de
um token para cloná-lo:

1. Em **GitHub → Settings (do seu perfil) → Developer settings → Personal
   access tokens → Fine-grained tokens → Generate new token**:
   - *Repository access*: **Only select repositories → `cartilhas_2028`**;
   - *Permissions → Repository permissions → Contents*: **Read-only**.
2. Copie o token e, **neste** repositório, vá em **Settings → Secrets and
   variables → Actions → New repository secret**: nome `CARTILHAS_TOKEN`,
   valor = o token.

Sem o segredo, o build para logo no início com a mensagem
"Falta o segredo CARTILHAS_TOKEN".

> Só os dados de cada página (os mesmos impressos nas cartilhas) e os PDFs
> das páginas vão para o site; a planilha não é publicada.

## 3. Rodar o primeiro build

1. Em **Settings → Actions → General**, deixe "Allow all actions and reusable
   workflows". Em **Workflow permissions**, "Read repository contents" basta —
   o deploy usa as permissões declaradas no próprio workflow
   (`pages: write`, `id-token: write`).
2. Na aba **Actions**, abra **"Build e Deploy (GitHub Pages) — PLOA 2028"** e
   clique em **Run workflow**.
3. O build leva alguns minutos (clona o `cartilhas_2028`, gera as páginas com
   o Chromium e monta os PDFs e imagens de cada projeto). O endereço aparece
   no job **deploy**.

O passo "Publicar relatório de build no log" imprime o `build_report.json`
com o total de projetos, quantos têm pendências (por tipo) e as propostas
que ficaram fora das cartilhas.

> Se um push rodar o workflow antes de o Pages estar habilitado, o job
> `deploy` falha; basta habilitar o Pages (passo 1) e rodar o workflow de novo.

## 4. Atualizações automáticas

O workflow roda **todos os dias às 06:00 (Brasília)**, a cada push na `main`
e sob demanda (**Actions → Run workflow**).

### Disparo instantâneo a partir do `cartilhas_2028` (opcional)

O `cartilhas_2028` já tem o workflow `.github/workflows/notificar-app.yml`,
que avisa este app a cada push (planilha, imagens ou brasões novos). Ele só
age se existir, **no `cartilhas_2028`**, o segredo `APP_DISPATCH_TOKEN`: um
*fine-grained token* com acesso ao `banco_projetos_2028` e **Contents:
Read and write**. Sem o segredo, o app é atualizado pelo agendamento diário.

## 5. Abertura (vinheta) e brasão

- A vinheta de abertura (brasão em redemoinho líquido → "BANCO DE PROJETOS"
  → PLOA 2028) toca uma vez por sessão do navegador; o botão **Rever vinheta**
  repete. Não toca com `?semvinheta`, no modo embutido (`?embed=1`) nem para
  quem ativou "reduzir movimento" no sistema.
- O efeito líquido é desenhado em WebGL sobre `site/assets/brasao-hd.webp`;
  sem WebGL, o brasão entra com um giro simples.
- `site/assets/brasao-hd.webp` (720 px) e `brasao.webp` (200 px) foram gerados
  do brasão oficial em alta definição (PSD). Para trocar, substitua os dois
  arquivos mantendo o fundo transparente.

## 6. Links e estado na URL

- Filtros, busca, ordenação e modo lista ficam na URL
  (ex.: `?uf=SP&orgao=DEC&vista=lista`), então o link copiado abre a mesma
  seleção.
- `#projeto=20270007` abre direto o detalhe; `#projeto=20270007&pdf` abre
  também a página da cartilha. O botão Voltar do navegador/celular fecha o
  visor e depois o detalhe.

## 7. Órgão gestor

Vem da coluna **ODS** da planilha Propostas_2028 (normalizada por
`etl/config/orgao_gestor.json → ods_planilha.normalizar`, ex.: "E M E" →
"EME"). Proposta sem ODS usa a regra pela Ação. Órgãos adicionais por UO e
por palavra no título seguem `orgao_gestor.json`.

> `etl/build.py` e `etl/importar_ods.py` são o fluxo da edição 2027 (leitura
> das cartilhas em PDF) e continuam disponíveis como referência.

## 8. Antes de publicar como edição oficial

- Esvazie `aviso_edicao` em `etl/config/app.json`.
- Confira no relatório de build se não restam pendências.

## 9. Testar localmente

Requisitos: Python 3.10+, `poppler-utils` (`pdftoppm`), Node com
`playwright` (Chromium) e `pip install -r etl/requirements.txt`.

```bash
python3 ../cartilhas_2028/gerador/gerar_cartilhas.py           # gera as páginas
python3 etl/build_gerador.py --saida ../cartilhas_2028/saida   # monta o site/
cd site && python3 -m http.server 8000                         # abra http://localhost:8000
```

## 10. Solução de problemas

| Sintoma | Causa provável / solução |
|---|---|
| Página 404 após o deploy | Confira **Settings → Pages → Source = GitHub Actions** e se o job `deploy` terminou verde. |
| "Falta o segredo CARTILHAS_TOKEN" | Crie o segredo (seção 2). |
| Falha em "Baixar o gerador…" | Token vencido ou sem acesso ao `cartilhas_2028`: gere outro e atualize o segredo. |
| Falha em "Gerar as páginas…" | Veja o log; em geral é coluna renomeada na planilha (aba **SIOPLEx**). |
| Proposta não aparece | Só entram "Aguardando Cadastramento" e "Emenda Individual"; veja `foraDasCartilhas` no relatório. |
| Cartões sem foto (fundo verde) | Objeto sem fotos em `banco-de-imagens/objetos/<id>/` no `cartilhas_2028`; o relatório de build lista "objeto …: sem fotos". |
| Mudança não apareceu | O agendamento roda 1×/dia. Force com Actions → Run workflow, ou configure o disparo instantâneo. |
