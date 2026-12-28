<!-- --8<-- [start:site] -->
# Dados Orçamentários

O **dados-orcamentarios** tem como objetivo centralizar o processo de ETL (_Extract_, _Transform_, _Load_) dos pacotes de dados orçamentários da SPLOR-MG.

Para isso, utiliza os padrões espeficiados de [Data Package](https://datapackage.org/), além da ferramenta [frictionless](https://framework.frictionlessdata.io/) e do pacote [dpetl](https://github.com/splor-mg/dpetl).


## Instalação

1. Clone o repositório:

    ```bash
    git clone git@github.com:splor-mg/dados-orcamentarios.git
    cd dados-orcamentarios
    ```

2. Instale as dependências do projeto com Poetry:

    ```bash
    poetry install
    ```

3. Execute manualmente todo o processo de ETL:

    ```bash
    task etl
    ```


## Como funciona

O **dados-orcamentarios** gerencia os metadados dos pacotes de dados da SPLOR-MG na pasta [`datapackages/`](https://github.com/splor-mg/dados-orcamentarios/tree/main/datapackages). Os dados processados não ficam aqui, e sim no repositório de cada pacote.

Cada pacote tem a sua própria pasta, com:

  - `raw_datapackage.yaml`: a lista de todos os seus recursos.

  - `schemas/`: a lista de todos os campos, para cada recurso.

O arquivo [`datapackages/fields.yaml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/fields.yaml), compartilhado por todos os pacotes, completa esses campos com descrição e restrições.

Nos _descriptors_, os parâmetros `dpetl_extract`, `dpetl_transform` e `dpetl_load` configuram como o `dpetl` extrai, transforma e carrega cada recurso.

Além do `dpetl`, _scripts_ auxiliares na pasta [`src/`](https://github.com/splor-mg/dados-orcamentarios/tree/main/src) preparam os _descriptors_ antes de cada fase. A ordem de execução está na `task etl`, definida no [`pyproject.toml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/pyproject.toml):

  1. `extract`: gera o `datapackage.yaml` a partir do `raw_datapackage.yaml` e baixa os dados brutos.

  2. `transform`: escreve os dados processados.

  3. `load`: atualiza o `datapackage.json` e publica os dados no repositório do pacote.

O processo roda automaticamente todos os dias, pelo _workflow_ [`etl.yaml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/.github/workflows/etl.yaml) do GitHub Actions, e também pode ser disparado manualmente.
<!-- --8<-- [end:site] -->

## Documentação

Consulte a documentação completa, que explica as fases do ETL, os _scripts_ auxiliares e as configurações de cada pacote, em https://splor-mg.github.io/dados-orcamentarios/.
