# dados_apoio_loa

Tabelas de apoio à geração dos volumes da [LOA](https://github.com/splor-mg/volumes-loa) e do [PPAG](https://github.com/splor-mg/volumes-ppag).

Roda automaticamente em setembro (`months: [9]`). Também pode ser executado manualmente pelo workflow `etl.yaml`, mas sem escolher o ano, pois ele depende do caminho do arquivo em `item`.

## Extract

Os arquivos vêm de uma pasta no SharePoint da DCPPN e são baixados no modo [`sharepoint`](https://splor-mg.github.io/dpetl/extract/#sharepoint-extractor):

```yaml
resources:
  - name: ficha_tecnica
    type: table
    path: data_raw/ficha_tecnica.xlsx
    scheme: file
    format: xlsx
    mediatype: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
    schema: schemas/ficha_tecnica.yaml
    dpetl_extract:
      mode: sharepoint
      site: https://cecad365.sharepoint.com/sites/SPLOR/
      drive: Documentos
      item: General/@dcppn/.../Dados para Volumes/ficha_tecnica.xlsx
    dpetl_transform:
      format: csv
```

- A autenticação usa as variáveis `TENANT_ID`, `CLIENT_ID` e `CLIENT_SECRET`.

- O caminho `item` aponta para a pasta do exercício e deve ser atualizado a cada ano.

## Transform

As planilhas `.xlsx` são convertidas para `csv` e as colunas são renomeadas conforme o `target` de cada campo no schema.

A exceção é a `memoria_calculo`, que é publicada sem transformação, pois possui duas abas na planilha com dados.
