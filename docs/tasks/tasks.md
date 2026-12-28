# Tasks

As tasks ficam no `pyproject.toml` via [taskipy](https://github.com/taskipy/taskipy).

| Task | Executa | O que faz |
| --- | --- | --- |
| [`build`](pre_extract/build.md) | `python src/prepare_datapackages.py extract` | Gera o `datapackage.yaml` a partir do `raw_datapackage.yaml`. |
| [`bocache`](pre_extract/bocache.md) | `bo cache update` | Cria o cache do `bocli` (id e caminho dos objetos do BO). |
| `pre_extract` | `task build && task bocache` | Roda `build` e `bocache`, antes do `extract`. |
| [`extract`](extract.md) | `dpetl $ETL_DESCRIPTOR extract --delay 5` | Baixa os dados brutos (`dpetl extract`). |
| [`transform`](transform.md) | `dpetl $ETL_DESCRIPTOR --no-validate transform` | Escreve os dados processados (`dpetl transform`). |
| [`pre_load`](pre_load.md) | `python src/prepare_datapackages.py load` | Atualiza os campos do `datapackage.json`. |
| [`load`](load.md) | `dpetl --validate-before load` | Publica os dados no repositório do datapackage (`dpetl load`). |
| `etl` | `task extract && task transform && task load` | Roda `extract`, `transform` e `load`. |

> **Nota**: o taskipy roda automaticamente a task `pre_<nome>` antes de `<nome>`. Por exemplo, `task extract` executa `pre_extract` primeiro.

## Variável `ETL_DESCRIPTOR`

As tasks `extract` e `transform` usam `$ETL_DESCRIPTOR` para definir qual pacote terá o processo ETL executado.

```bash
ETL_DESCRIPTOR="-d datapackages/dados_classificadores/datapackage.yaml" task etl
```

Se estiver vazia, o `dpetl` processa todos os `datapackages/*/datapackage.yaml`.

> **Nota**: `task load` não usa essa variável, pois ele precisa do `datapackage.json`, que é gerado pelo `dpetl transform`.
