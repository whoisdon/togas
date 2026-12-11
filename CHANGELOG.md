# Histórico de versões

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as versões seguem o [Versionamento Semântico](https://semver.org/lang/pt-BR/). A versão da API (`api/v1`) só muda quando um campo é removido ou tem o significado alterado.

## [0.1.0] em 2026-12-11

### Adicionado

- Registro inicial com magistrados de 92 tribunais e membros de 30 Ministérios Públicos, a partir das folhas de pagamento publicadas pelo DadosJusBr entre janeiro de 2018 e setembro de 2026.
- Identificadores estáveis no formato `SIGLA-00000`, com redirecionamento para registros mesclados.
- API estática `v1` com consulta por órgão, por identificador e por nome normalizado.
- Identificação do tribunal a partir do número de processo no padrão CNJ.
- Publicação da API no GitHub Pages.
- Fluxo de contribuição para grafias, apelidos, inclusões e mesclagens, com validação automática.
- Atualização mensal por GitHub Actions.
