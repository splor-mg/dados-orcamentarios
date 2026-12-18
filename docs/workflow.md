O ETL roda no GitHub Actions, pelo workflow [`.github/workflows/etl.yaml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/.github/workflows/etl.yaml).

## Quando roda

- **Agendado**: todos os dias, às 2h13 UTC (`cron: "13 02 * * *"`).

- **Manual** (`workflow_dispatch`), pelo botão **Run workflow** do [Actions](https://github.com/splor-mg/dados-orcamentarios/actions/workflows/etl.yaml), com duas opções:

    - `package`: qual datapackage executar (ou todos).

    - `year` (opcional): ano de exercício.

As opções de `package` ficam fixas no `etl.yaml`: ao criar um datapackage, inclua-o na lista `options`.

## O que faz

O workflow roda em um runner self-hosted, em dois jobs.

O job `all`:

1. Gera o token do **GitHub App**, com acesso aos repositórios [`dados-orcamentarios`](https://github.com/splor-mg/dados-orcamentarios) e [`bo-cli`](https://github.com/splor-mg/bo-cli).

2. Faz o checkout, instala Python, Poetry e as dependências.

3. Define o `ETL_DESCRIPTOR` com o script [`src/select_packages.py`](https://github.com/splor-mg/dados-orcamentarios/blob/main/src/select_packages.py), a partir do pacote escolhido.

    - O bloco `etl` de cada `raw_datapackage.yaml` define os meses em que o datapackage roda no agendamento (`months`) e quais datapackages devem rodar antes (`depends_on`).

    - Se um `year` foi escolhido, os placeholders dos descriptors usam esse ano. Caso contrário, usa o ano atual.

4. Roda o ETL (**`task extract`**, **`task transform`** e **`task load`**), entre as duas etapas do [`src/check_siafi.py`](https://github.com/splor-mg/dados-orcamentarios/blob/main/src/check_siafi.py), que procura os anos do SIAFI com dados alterados (veja [Check SIAFI](datapackages/check_siafi.md)). Se a extração falhar, o workflow espera 10 segundos e tenta mais uma vez.

Já o job `siafi` roda só se houver anos divergentes: para cada um, roda o ETL do `dados_siafi` com `YEAR=<ano>`, um ano por vez.

Se algo falhar, abre um **issue** com a label `bug` e com o link do log da execução.

## Variáveis e secrets

Configuradas em **Settings → Secrets and variables → Actions** do repositório.

| Nome | Tipo | Usada para |
| --- | --- | --- |
| `BO_USER`, `BO_PASSWORD` | secret | acesso ao BusinessObjects (`bocli`) |
| `BO_AUTH`, `BO_BASE_URL`, `BO_VERIFY_SSL` | variável | conexão com o BusinessObjects (`bocli`) |
| `BOCLI_MAX_REQUESTS_PER_MINUTE`, `BOCLI_REQUEST_DELAY`, `BOCLI_NETWORK_RETRIES` | variável | limite de requisições, intervalo e tentativas do `bocli` |
| `DATABASE_URL` | secret | conexão com o datalake (Impala) |
| `TENANT_ID`, `CLIENT_ID` | variável | acesso ao SharePoint |
| `CLIENT_SECRET` | secret | acesso ao SharePoint |
| `ANONYMIZE_SECRET_KEY` | secret | chave da anonimização `aes_siv` |
| `GH_APP_ID`, `GH_APP_PRIVATE_KEY` | secret | GitHub App: token do workflow e autenticação do `dpetl load` |

Para rodar localmente, defina as mesmas variáveis em um arquivo `.env`.

## Documentação

O site é gerado com `task docs` e publicado no GitHub Pages pelo workflow [`.github/workflows/docs.yaml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/.github/workflows/docs.yaml), a cada push na `main` que altere a pasta `docs/`, ou manualmente.

Se o build falhar, o workflow abre uma issue com o label `bug`.

```bash
task serve   # testa o site localmente
task docs    # gera o site em site/
```
