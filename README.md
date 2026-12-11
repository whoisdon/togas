# togas

Catálogo aberto de magistrados e membros do Ministério Público do Brasil, com identificadores estáveis e API pública.

[![validar](https://github.com/whoisdon/togas/actions/workflows/validar.yml/badge.svg)](https://github.com/whoisdon/togas/actions/workflows/validar.yml)
[![Dados: CC BY 4.0](https://img.shields.io/badge/dados-CC%20BY%204.0-blue)](LICENCA-DADOS.md)
[![Código: MIT](https://img.shields.io/badge/c%C3%B3digo-MIT-green)](LICENSE)

## Sobre

Sistemas jurídicos registram o nome de juízes, desembargadores, promotores e procuradores como texto livre. O mesmo nome aparece com e sem acento, abreviado, com título ou com erro de digitação, e cada variação vira um cadastro diferente.

O togas atribui a cada pessoa um identificador estável, como `TJAM-00042`, a partir das folhas de pagamento que os próprios órgãos publicam. O identificador não muda quando a grafia do nome muda, nunca é reaproveitado e, quando dois registros se revelam a mesma pessoa, o duplicado passa a redirecionar para o vigente.

## Cobertura

| | |
|---|---|
| Pessoas | 58.436 |
| Magistrados | 43.983 |
| Membros do Ministério Público | 14.453 |
| Órgãos | 122 (92 tribunais e 30 Ministérios Públicos) |
| Período | janeiro de 2018 a outubro de 2026 |
| Atualização | mensal |

Estão incluídos os tribunais superiores, federais, do trabalho, eleitorais, militares e estaduais, além dos 26 Ministérios Públicos estaduais, do MPDFT, do MPF, do MPT e do MPM. A fonte não tem dados anteriores a 2018. Detalhes por órgão estão em [docs/metodologia.md](docs/metodologia.md).

## Uso

A API é formada por arquivos JSON estáticos, sem cadastro nem chave de acesso.

```
https://whoisdon.github.io/togas/api/v1/
```

O mesmo conteúdo está disponível pelo jsDelivr em `https://cdn.jsdelivr.net/gh/whoisdon/togas@main/api/v1/`, arquivo por arquivo.

| Recurso | Conteúdo |
|---|---|
| `index.json` | Versão, mês de referência e totais |
| `orgaos.json` | Órgãos, com tipo, segmento, UF e códigos da numeração CNJ |
| `orgaos/{sigla}.json` | Órgão e lista completa de pessoas |
| `indices/{sigla}.json` | Nome normalizado para identificador |
| `pessoas/{sigla}/{id}.json` | Ficha de uma pessoa |
| `pessoas.json` | Todas as pessoas em formato de tabela |
| `cnj.json` | Conversão do número do processo no tribunal |
| `redirecionamentos.json` | Identificadores mesclados |

Para identificar uma pessoa a partir do órgão e do nome:

```python
import json, urllib.request

BASE = "https://whoisdon.github.io/togas/api/v1/"

indice = json.load(urllib.request.urlopen(BASE + "indices/tjam.json"))
identificador = indice["nomes"].get("NOME COMPLETO DA PESSOA")

pessoa = json.load(urllib.request.urlopen(BASE + f"pessoas/tjam/{identificador}.json"))
```

O número do processo no padrão CNJ indica o tribunal, mas não o magistrado. A tabela em `cnj.json` faz essa conversão:

```
0601234-56.2024.8.04.0001  →  8.04  →  TJAM
```

A referência completa, com as regras de normalização de nomes, está em [docs/api.md](docs/api.md). O significado de cada campo está em [docs/dicionario_de_dados.md](docs/dicionario_de_dados.md).

## Dados

```
dados/
  pessoas.csv            registro principal, uma linha por pessoa
  orgaos.csv             órgãos cobertos e mês mais recente da fonte
  revisao/homonimos.csv  casos que aguardam análise humana
contribuicoes/           correções enviadas pela comunidade
api/v1/                  API gerada a partir de dados/ e contribuicoes/
```

Os arquivos CSV estão descritos em [datapackage.json](datapackage.json), no padrão Frictionless Data.

O catálogo contém apenas a identificação funcional: nome, órgão, cargo, lotação, matrícula quando publicada e o período em que a pessoa constou na fonte. Não contém remuneração, CPF, pensionistas, servidores nem vínculos entre pessoas e processos.

## Contribuição

Grafias com acento, outras formas do nome, inclusão de quem tomou posse recentemente e correção de duplicidades são bem-vindas. Toda alteração exige um link público que a comprove. O passo a passo está em [CONTRIBUTING.md](CONTRIBUTING.md).

Para gerar o catálogo localmente, basta Python 3.11 ou superior:

```
python -m togas sincronizar --desde 2018-01
python -m togas validar
python -m togas publicar
python -m togas processo 0601234-56.2024.8.04.0001
```

## Licença

Os dados estão sob a licença [Creative Commons Atribuição 4.0](LICENCA-DADOS.md) e derivam do [DadosJusBr](https://dadosjusbr.org), mantido pela Transparência Brasil. O código está sob a licença [MIT](LICENSE).

Ao usar os dados, cite o togas e o DadosJusBr. O arquivo [CITATION.cff](CITATION.cff) traz a referência completa.
