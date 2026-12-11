# Extract

A etapa de **extract** baixa os dados brutos para a pasta `data_raw/` de cada datapackage.

Ela é precedida pela `task pre_extract`, que roda [`build`](pre_extract/build.md) e [`bocache`](pre_extract/bocache.md).

## task extract

Executa o comando `dpetl $ETL_DESCRIPTOR extract --delay 5`, que roda o `dpetl extract`, com um intervalo de 5 segundos entre as extrações de cada recurso.

A forma de extração de cada recurso é definida na propriedade `dpetl_extract`, pelo `mode`. O mais comum é o `cli`, que executa os comandos listados em `arguments`, em geral um `bo export` do [bo-cli](https://github.com/splor-mg/bo-cli), que baixa uma consulta do BO para `data_raw/`:

```yaml
{% include "classificadores.yaml" %}
```

Os outros modos (`sql`, `sharepoint`...) são exemplificados na página de cada datapackage. Para todas as opções, consulte a [documentação do dpetl](https://splor-mg.github.io/dpetl/extract/).

> **Nota**: cada recurso tem seu schema validado após a sua extração, e caso algum esteja inválido, o processo é interrompido.
