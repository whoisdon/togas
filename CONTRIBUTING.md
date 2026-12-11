# Como contribuir

Toda contribuição entra por pull request e passa por validação automática. Os arquivos em `api/v1/` são gerados e não devem ser editados à mão.

Toda afirmação sobre uma pessoa precisa de um link público que a comprove: diário oficial, ato de nomeação ou posse, ou página oficial do órgão.

## Preparar o ambiente

O projeto usa apenas a biblioteca padrão do Python 3.11 ou superior. Não há dependências a instalar.

```
git clone https://github.com/whoisdon/togas.git
cd togas
python -m unittest discover -s tests
```

## Corrigir a grafia de um nome

A fonte costuma publicar nomes sem acento. Para exibir a grafia correta, acrescente uma linha em `contribuicoes/grafias.csv`:

```
id,nome_exibicao
TJAM-00042,José da Conceição Araújo
```

A grafia só pode diferir do nome da fonte em acentos, caixa e pontuação. Para um nome diferente, use um apelido.

## Registrar outra forma do mesmo nome

Nome de casada, forma abreviada usada nos autos ou nome anterior. Acrescente em `contribuicoes/apelidos.csv`:

```
id,apelido,fonte_url
TJAM-00042,José C. Araújo,https://link-oficial
```

O apelido passa a levar ao mesmo identificador no índice do órgão. Ele não pode coincidir com o nome de outra pessoa do mesmo órgão.

## Incluir quem ainda não aparece na fonte

A fonte publica os dados com atraso de dois a três meses. Para incluir quem acabou de tomar posse:

```
python -m togas incluir --orgao TJAM --nome "Nome Completo" --cargo "Juiz Substituto" --fonte-url https://link-do-ato
```

Para membros do Ministério Público, acrescente `--categoria membro_mp`. O comando reserva o próximo identificador do órgão. Quando o nome chegar pela fonte, a sincronização mantém esse mesmo identificador.

## Unir ou separar registros

**A mesma pessoa em dois identificadores**, por exemplo após mudança de nome: acrescente em `contribuicoes/mesclagens.csv`. O identificador duplicado continua existindo e passa a redirecionar para o vigente.

```
id_duplicado,id_canonico,fonte_url,justificativa
TJAM-00311,TJAM-00042,https://link-oficial,mudança de nome após casamento
```

**Duas pessoas no mesmo identificador**: os casos suspeitos ficam em `dados/revisao/homonimos.csv`. Abra uma issue com os links que distinguem as duas pessoas. A separação cria um identificador novo e é feita por quem mantém o projeto.

## Antes de abrir o pull request

```
python -m togas validar
python -m togas publicar
```

Inclua no commit os arquivos alterados em `contribuicoes/` e a pasta `api/` regenerada.

## Atualização mensal

No dia 5 de cada mês, um workflow baixa os dados novos, atualiza o registro e abre um pull request. Quem mantém o projeto revisa os novos identificadores e os casos de homônimos antes do merge.

## O que não aceitamos

Remuneração, CPF, endereço, dados de familiares ou de pensionistas, e qualquer vínculo entre pessoas e processos judiciais. O catálogo registra apenas a identificação funcional de agentes públicos.
