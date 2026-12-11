# Metodologia

Este documento descreve de onde vêm os dados, como cada pessoa recebe um identificador e quais critérios definem quem entra no catálogo.

## Fonte

A fonte primária é o [DadosJusBr](https://dadosjusbr.org), projeto da Transparência Brasil que coleta mensalmente as folhas de pagamento publicadas nos portais de transparência de tribunais e Ministérios Públicos, padroniza o conteúdo e o disponibiliza sob a licença CC BY 4.0.

Para cada órgão e mês, o DadosJusBr publica um pacote com o arquivo `contracheque.csv`. O catálogo usa apenas as colunas de identificação:

| Coluna da fonte | Campo no catálogo |
|---|---|
| `nome` | `nome_fonte` e `nome_normalizado` |
| `funcao` | `cargo` |
| `local_trabalho` | `lotacao` |
| `matricula` | `matricula`, quando publicada |

Valores de remuneração, descontos e benefícios não são lidos nem armazenados.

## Cobertura

O catálogo reúne 92 tribunais (estaduais, federais, do trabalho, eleitorais, militares e superiores) e 30 Ministérios Públicos (os 26 estaduais, o do Distrito Federal e Territórios, o Federal, o do Trabalho e o Militar).

A série começa em janeiro de 2018, primeiro ano disponível na fonte. O Supremo Tribunal Federal tem dados a partir de julho de 2020 e o Tribunal Regional Federal da 6ª Região a partir de setembro de 2022, ano de sua instalação. O mês mais recente de cada órgão aparece em `ultimo_mes_fonte`; em geral há atraso de dois a três meses em relação ao mês corrente, e alguns órgãos estão mais atrasados.

## Quem entra no catálogo

A folha de pagamento inclui pessoas que não atuam em processos. O critério de inclusão considera o cargo informado e o tipo de órgão.

| Situação | Tratamento |
|---|---|
| Magistrado em tribunal | Entra com a categoria `magistrado` |
| Membro de Ministério Público | Entra com a categoria `membro_mp`, registrado pelo próprio Ministério Público |
| Promotor ou procurador na folha de um tribunal, como promotores eleitorais | Não entra pelo tribunal, pois já consta no Ministério Público de origem |
| Pensionista ou instituidor de pensão | Não entra. São pessoas privadas, sem atuação processual, e sua inclusão não atenderia à finalidade do catálogo |
| Magistrado aposentado que ainda aparece na folha | Entra como `magistrado`, pois pode figurar em processos antigos |

Juízes da classe dos juristas nos tribunais eleitorais, juízes classistas e pretores são magistrados e entram como tal.

## Identificador

Cada pessoa recebe um identificador no formato `SIGLA-00000`, em que `SIGLA` é o órgão e o número é sequencial dentro dele. Exemplos: `TJAM-00042`, `MPF-01234`, `TRT11-00007`.

A identidade é o par formado pelo órgão e pelo nome normalizado. A normalização converte o nome para maiúsculas, remove acentos, títulos como Dr., Des. e Min., pontuação e espaços repetidos.

Na carga inicial, os identificadores foram atribuídos pela ordem de primeira aparição na fonte e, em caso de empate, pela ordem alfabética do nome normalizado. Daí em diante, cada pessoa nova recebe o próximo número livre do órgão.

O identificador obedece a três regras permanentes:

1. Nunca é alterado nem removido. A validação automática rejeita qualquer mudança que elimine um identificador existente.
2. Quando duas entradas se revelam a mesma pessoa, uma delas passa a redirecionar para a outra, sem desaparecer.
3. A mesma pessoa em órgãos diferentes tem identificadores diferentes. Um juiz promovido a desembargador em outro tribunal, ou um membro do Ministério Público que se torna magistrado, recebe um novo identificador no novo órgão.

## Homônimos

Dentro de um mesmo órgão, nomes completos idênticos são raros. Quando o mesmo nome aparece mais de uma vez no mesmo órgão e no mesmo mês, não é possível distinguir as pessoas apenas pelo nome. O registro recebe a marca `homonimo_suspeito` e passa a constar em `dados/revisao/homonimos.csv`, onde aguarda análise humana com base em cargo, lotação, matrícula e atos oficiais.

## Situação

O campo `situacao` indica se a pessoa constava no último mês publicado pelo órgão.

| Valor | Significado |
|---|---|
| `na_fonte` | Constava no último mês publicado |
| `fora_da_fonte` | Deixou de constar; `fora_da_fonte_desde` informa o primeiro mês de ausência |

A ausência pode decorrer de aposentadoria, remoção, exoneração, falecimento ou falha de publicação do órgão. O catálogo não infere o motivo.

## Contribuições

Grafias com acentos, apelidos, inclusões de pessoas recém empossadas e mesclagens de duplicatas entram por pull request, sempre acompanhadas de um link público que comprove a informação. As regras estão em [CONTRIBUTING.md](../CONTRIBUTING.md).

## Limitações

A fonte não traz identificador nacional de magistrados. Os tribunais, em geral, não publicam matrícula; os Ministérios Públicos, em sua maioria, publicam.

A lotação varia de órgão para órgão. Alguns informam apenas a entrância, outros a comarca e poucos a vara ou o gabinete.

A maior parte dos órgãos publica nomes sem acentos, e a grafia correta depende de contribuições.

O catálogo não relaciona pessoas a processos. Essa relação depende de fontes processuais e cabe aos sistemas que consomem o catálogo.
