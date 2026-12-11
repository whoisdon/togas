# Dicionário de dados

## dados/pessoas.csv

Registro principal. Cada linha é uma pessoa em um órgão. As linhas nunca são removidas.

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | texto | Identificador estável no formato `SIGLA-00000` |
| `orgao` | texto | Sigla do órgão, igual ao prefixo do identificador |
| `categoria` | texto | `magistrado` ou `membro_mp` |
| `nome_fonte` | texto | Nome como publicado na fonte, em maiúsculas |
| `nome_normalizado` | texto | Nome sem acentos, títulos e pontuação, usado como chave de comparação |
| `cargo` | texto | Cargo no último mês em que a pessoa constou na fonte; vazio quando a fonte não informa |
| `lotacao` | texto | Local de trabalho informado pelo órgão no mesmo mês |
| `matricula` | texto | Matrícula funcional, quando o órgão a publica |
| `primeiro_mes` | AAAA-MM | Primeiro mês em que a pessoa constou na fonte |
| `ultimo_mes` | AAAA-MM | Último mês em que a pessoa constou na fonte |
| `origem` | texto | `dadosjusbr` para registros da fonte, `contribuicao` para inclusões manuais |
| `homonimo_suspeito` | texto | `1` quando o mesmo nome apareceu mais de uma vez no órgão em um mesmo mês |

## dados/orgaos.csv

| Coluna | Tipo | Descrição |
|---|---|---|
| `sigla` | texto | Sigla do órgão |
| `nome` | texto | Nome oficial |
| `tipo` | texto | `tribunal` ou `ministerio_publico` |
| `segmento` | texto | Estadual, Federal, Trabalho, Eleitoral, Militar ou Superior |
| `uf` | texto | Unidade da federação, vazia para órgãos de abrangência nacional |
| `codigos_cnj` | texto | Códigos `J.TR` da numeração de processos que pertencem ao tribunal, separados por espaço |
| `ultimo_mes_fonte` | AAAA-MM | Mês mais recente publicado pela fonte para o órgão |

## dados/revisao/homonimos.csv

Casos que aguardam análise humana.

| Coluna | Descrição |
|---|---|
| `id` | Identificador afetado |
| `orgao` | Sigla do órgão |
| `nome_normalizado` | Nome repetido |
| `motivo` | Razão da marcação |

## contribuicoes/

| Arquivo | Colunas | Uso |
|---|---|---|
| `grafias.csv` | `id`, `nome_exibicao` | Nome com acentos para exibição. Só pode diferir do nome da fonte em acentos, caixa e pontuação |
| `apelidos.csv` | `id`, `apelido`, `fonte_url` | Outras formas do nome que levam ao mesmo identificador |
| `mesclagens.csv` | `id_duplicado`, `id_canonico`, `fonte_url`, `justificativa` | Identificadores que representam a mesma pessoa |
| `inclusoes.csv` | `id`, `fonte_url` | Comprovação das inclusões manuais |

## Campos calculados na API

| Campo | Descrição |
|---|---|
| `nome` | Grafia aprovada em `grafias.csv` ou, na falta dela, `nome_fonte` |
| `situacao` | `na_fonte` quando `ultimo_mes` é igual ao último mês publicado pelo órgão; caso contrário, `fora_da_fonte`. Inclusões manuais são sempre `na_fonte` |
| `fora_da_fonte_desde` | Mês seguinte a `ultimo_mes`, quando a situação é `fora_da_fonte` |
| `apelidos` | Apelidos aprovados e nomes de identificadores mesclados |
| `redirecionado_para` | Presente apenas em identificadores mesclados |
