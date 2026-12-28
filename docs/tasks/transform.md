# Transform

A etapa de **transform** processa os dados brutos da pasta `data_raw/` e escreve os dados transformados na pasta `data/` de cada datapackage.

Ela deve ser executada após [`task extract`](extract.md).

## task transform

Executa o comando `dpetl $ETL_DESCRIPTOR --no-validate transform`, que roda o `dpetl transform` sem validar cada recurso depois de transformado.

Para cada recurso, o `dpetl transform`:

- Transforma os campos, como renomear (`target`), adicionar colunas (`join`) e anonimizar (`anonymize`).

- Grava um único arquivo em `data/` (padrão `csv.gz`).

- Se o recurso tiver o parâmetro `cli`, executa os comandos em seguida.

- Atualiza os metadados do recurso para refletir o arquivo transformado.

No fim, gera o `datapackage.json`.

??? note "Por que --no-validate?"
    Quando um recurso usa o modo cli do transform, o dpetl atualiza os metadados do recurso a partir do arquivo gerado pelo comando.

    Com isso, as colunas novas ficam só com os campos inferidos, sem descrição e `constraints`, que são completados depois, na task [pre_load](pre_load.md).

    Então, o transform não deve validar os recursos. A validação acontece no load, com `--validate-before`.

O transform é configurado no `raw_datapackage.yaml`, pela propriedade `dpetl_transform` do recurso e pelas propriedades dos campos do schema.

Por exemplo, no `datapackage.yaml`, o campo mantém o `name` original, para passar na validação do extract, e o `target` traz o nome para o qual ele será renomeado:

```yaml
--8<-- "docs/templates/ano.yaml:datapackage"
```

O transform lê esse descriptor, renomeia a coluna e retorna o `datapackage.json` com o campo usando o novo nome e sem o `target`:

```json
--8<-- "docs/templates/ano.yaml:json"
```

Os outros casos são exemplificados na página de cada datapackage. Para todas as opções, consulte a [documentação do dpetl](https://splor-mg.github.io/dpetl/transform/).
