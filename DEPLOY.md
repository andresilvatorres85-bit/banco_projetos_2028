# DEPLOY.md — Publicação no GitHub Pages

O site é publicado **gratuitamente** pelo GitHub Pages em
`https://andresilvatorres85-bit.github.io/banco_projetos_2028/` e é
**reconstruído automaticamente todos os dias** a partir das cartilhas.

## 1. Habilitar o GitHub Pages (fonte: GitHub Actions)

1. No repositório, vá em **Settings → Pages**.
2. Em **Build and deployment → Source**, escolha **"GitHub Actions"**
   (não "Deploy from a branch").

## 2. Rodar o primeiro build

1. Em **Settings → Actions → General**, deixe "Allow all actions and reusable
   workflows". Em **Workflow permissions**, "Read repository contents" basta —
   o deploy usa as permissões declaradas no próprio workflow
   (`pages: write`, `id-token: write`).
2. Na aba **Actions**, abra **"Build e Deploy (GitHub Pages) — PLOA 2028"** e
   clique em **Run workflow**.
3. O build leva alguns minutos (clona as cartilhas, extrai os projetos e gera
   os PDFs e imagens de página única). O endereço aparece no job **deploy**.

O passo "Publicar relatório de build no log" imprime o `build_report.json`
com **códigos de Ação não mapeados** e avisos de parsing — consulte-o após
cada build.

> Se um push rodar o workflow antes de o Pages estar habilitado, o job
> `deploy` falha; basta habilitar o Pages (passo 1) e rodar o workflow de novo.

## 3. Atualizações automáticas

O workflow roda **todos os dias às 06:00 (Brasília)**, a cada push na `main`
e sob demanda (**Actions → Run workflow**). Como os PDFs são lidos do
repositório de dados inteiro, cartilhas adicionadas, removidas ou renomeadas
entram no site sem alterar código.

### Disparo instantâneo a partir do repositório de dados (opcional)

No repositório das cartilhas, crie `.github/workflows/notificar-app-2028.yml`:

```yaml
name: Notificar app 2028
on:
  push:
    branches: [main]
jobs:
  disparar:
    runs-on: ubuntu-latest
    steps:
      - run: |
          curl -X POST \
            -H "Authorization: Bearer ${{ secrets.APP_DISPATCH_TOKEN }}" \
            -H "Accept: application/vnd.github+json" \
            https://api.github.com/repos/andresilvatorres85-bit/banco_projetos_2028/dispatches \
            -d '{"event_type":"cartilhas-atualizadas"}'
```

O segredo `APP_DISPATCH_TOKEN` (no repositório das cartilhas) deve ser um
*fine-grained personal access token* com **Contents: read-write** neste
repositório. O workflow já escuta `repository_dispatch: cartilhas-atualizadas`.

## 4. Antes de publicar como edição oficial

- Em `etl/config/app.json`, aponte `repo_dados` para o repositório das
  cartilhas do PLOA 2028 (e `REPO_DADOS` em
  `.github/workflows/build-deploy.yml`) e esvazie `aviso_edicao`.
- Revise `etl/config/orgao_gestor.json` e `etl/config/c_mil_a.json` caso as
  ações orçamentárias ou a articulação dos Comandos Militares de Área mudem.

## 5. Testar localmente

Requisitos: Python 3.10+, `poppler-utils` (`pdftotext`/`pdftoppm`) e
`pip install -r etl/requirements.txt`.

```bash
python3 etl/build.py                                  # baixa as cartilhas via API
python3 etl/build.py --local-dir /caminho/cartilhas   # ou usa PDFs já baixados
cd site && python3 -m http.server 8000                # abra http://localhost:8000
```

## 6. Solução de problemas

| Sintoma | Causa provável / solução |
|---|---|
| Página 404 após o deploy | Confira **Settings → Pages → Source = GitHub Actions** e se o job `deploy` terminou verde. |
| Build falha em "Rodar ETL" | Veja o log; confira se o repositório de dados continua público e se `REPO_DADOS` está correto. |
| Site no ar, mas sem projetos | Veja "Publicar relatório de build" — se `totalProjetos` for 0, o formato das cartilhas pode ter mudado. |
| Cartilha nova não apareceu | O agendamento roda 1×/dia. Force com Actions → Run workflow, ou configure o disparo instantâneo. |
