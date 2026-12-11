# Referência da API

A API é composta por arquivos JSON estáticos na pasta `api/v1`, gerados a partir de `dados/` e `contribuicoes/`. Não há servidor, autenticação nem limite de uso além do imposto pelo serviço de hospedagem.

## Endereço base

```
https://whoisdon.github.io/togas/api/v1/
```

A publicação no GitHub Pages é atualizada logo após cada mudança na branch `main`.

Endereços alternativos, que servem os mesmos arquivos:

| Serviço | Endereço | Observação |
|---|---|---|
| jsDelivr | `https://cdn.jsdelivr.net/gh/whoisdon/togas@main/api/v1/` | CDN com cache de até 12 horas. Aceita versões fixas, como `@v0.1.0`. Não lista o conteúdo das pastas |
| GitHub | `https://raw.githubusercontent.com/whoisdon/togas/main/api/v1/` | Sem cache, com limite de requisições |

## Recursos

| Recurso | Caminho | Conteúdo |
|---|---|---|
| Índice | `index.json` | Versão, mês de referência, totais, licença e lista de recursos |
| Órgãos | `orgaos.json` | Todos os órgãos com tipo, segmento, UF, códigos CNJ e totais |
| Órgão | `orgaos/{sigla}.json` | Metadados do órgão e lista completa de pessoas |
| Índice de nomes | `indices/{sigla}.json` | Mapa de nome normalizado para identificador |
| Pessoa | `pessoas/{sigla}/{id}.json` | Registro completo de uma pessoa |
| Todas as pessoas | `pessoas.json` | Tabela compacta com todas as pessoas |
| Redirecionamentos | `redirecionamentos.json` | Identificadores mesclados e o identificador vigente |
| Numeração CNJ | `cnj.json` | Tabela que converte o número de processo no órgão |
| Esquemas | `schemas/pessoa.schema.json`, `schemas/orgao.schema.json` | JSON Schema dos registros |

Siglas nos caminhos são sempre minúsculas (`tjam`, `mpf`, `trt11`). Identificadores mantêm a grafia original (`TJAM-00042`).

## Consultas comuns

### Identificar o órgão de um processo

O número CNJ tem o formato `NNNNNNN-DD.AAAA.J.TR.OOOO`. Os campos `J` e `TR` formam a chave usada em `cnj.json`:

```
0601234-56.2024.8.04.0001  →  chave 8.04  →  TJAM
```

```python
import json, re, urllib.request

BASE = "https://whoisdon.github.io/togas/api/v1/"
cnj = json.load(urllib.request.urlopen(BASE + "cnj.json"))

digitos = re.sub(r"\D", "", "0601234-56.2024.8.04.0001")
orgao = cnj["tribunais"][f"{digitos[13]}.{digitos[14:16]}"]   # "TJAM"
```

### Encontrar o identificador a partir do órgão e do nome

Normalize o nome com as mesmas regras do catálogo e consulte o índice do órgão:

```python
import unicodedata

TITULOS = r"\b(DR|DRA|DES|DESA|DESEMBARGADOR|DESEMBARGADORA|JUIZ|JUIZA|MINISTRO|MINISTRA|MIN|EXMO|EXMA)\b\.?"

def normalizar(nome):
    s = unicodedata.normalize("NFKD", nome)
    s = "".join(c for c in s if not unicodedata.combining(c)).upper()
    s = re.sub(TITULOS, " ", s)
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z ]+", " ", s)).strip()

indice = json.load(urllib.request.urlopen(BASE + "indices/tjam.json"))
identificador = indice["nomes"].get(normalizar("Des. Fulano de Tal"))
```

O índice também contém os apelidos aprovados e os nomes de identificadores mesclados, todos apontando para o identificador vigente.

### Ler o registro de uma pessoa

```python
pessoa = json.load(urllib.request.urlopen(BASE + "pessoas/tjam/TJAM-00042.json"))
if "redirecionado_para" in pessoa:
    vigente = pessoa["redirecionado_para"]
```

Sistemas que armazenam identificadores devem consultar `redirecionamentos.json` periodicamente e atualizar as referências mescladas.

## Formato dos registros

### Pessoa

```json
{
  "id": "TJAM-00042",
  "orgao": "TJAM",
  "categoria": "magistrado",
  "nome": "Nome Para Exibição",
  "nome_fonte": "NOME PARA EXIBICAO",
  "nome_normalizado": "NOME PARA EXIBICAO",
  "cargo": "JUIZ DE DIREITO DE ENTRANCIA FINAL",
  "lotacao": "JUIZ DA 2 ENTRANCIA",
  "matricula": null,
  "situacao": "na_fonte",
  "fora_da_fonte_desde": null,
  "primeiro_mes": "2018-01",
  "ultimo_mes": "2026-09",
  "apelidos": [],
  "origem": "dadosjusbr",
  "homonimo_suspeito": false
}
```

O significado de cada campo está no [dicionário de dados](dicionario_de_dados.md).

### Tabela compacta

`pessoas.json` traz todas as pessoas em formato de tabela, para carga em lote:

```json
{
  "colunas": ["id", "orgao", "categoria", "nome", "cargo", "situacao"],
  "linhas": [["TJAM-00001", "TJAM", "magistrado", "NOME", "DESEMBARGADOR", "na_fonte"]]
}
```

## Versionamento

A versão da API faz parte do caminho (`v1`). Campos novos podem ser acrescentados a qualquer momento sem mudança de versão. A remoção de um campo ou a alteração de seu significado gera uma nova versão (`v2`), e a anterior continua disponível por pelo menos seis meses.

Os dados são atualizados mensalmente. O campo `referencia` em `index.json` indica o mês mais recente presente no catálogo.
