"""Atualização do registro a partir da fonte.

Regras:
1. O registro só cresce. Nenhuma linha é apagada e nenhum id muda.
2. A identidade é o par órgão e nome normalizado. Apelidos aprovados em
   contribuicoes/apelidos.csv também levam ao mesmo id.
3. Quem deixa de aparecer na fonte continua no registro; a API informa desde
   quando a pessoa está fora da fonte.
4. Quando o mesmo nome aparece duas vezes no mesmo órgão e mês, não há como
   saber quem é quem. O registro é marcado como homônimo suspeito e entra na
   lista de revisão.
5. A fonte é a folha de pagamento dos órgãos. Pensionistas não entram no
   catálogo: são pessoas privadas que não atuam em processos. Promotores e
   procuradores que aparecem na folha de um tribunal (por exemplo, promotores
   eleitorais) são registrados apenas pelo próprio Ministério Público, para que
   a mesma pessoa não receba dois ids.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict

from . import fonte
from .cnj import TRIBUNAL_POR_CODIGO
from .registro import (
    COLUNAS_HOMONIMOS,
    COLUNAS_ORGAOS,
    COLUNAS_PESSOAS,
    Caminhos,
    chave_compacta,
    gravar_csv,
    ler_csv,
    nome_identifica,
    normalizar_nome,
    novo_id,
    ordem_id,
    reparar_codificacao,
)

_PENSIONISTA = re.compile(r"\bPENS(IONISTA|IONISTAS|AO)\b|\bINSTITUIDOR")
_MINISTERIO_PUBLICO = re.compile(r"\bPROMOTOR|\bPROCURADOR")
_SERVIDOR = re.compile(
    r"^(ASSESSOR|ASSISTENTE|ASS\.|TECNICO|AGENTE|ANALISTA|COMUNICADOR|CHEFE|AUXILIAR|MOTORISTA|ESTAGIARIO)"
)
# Membro que ocupa função de assessoria ou chefia: "CHEFE DE GABINETE, 1º PROMOTOR DE JUSTICA".
_MEMBRO_EM_FUNCAO = re.compile(r"MAGISTRADO|,.*\b(PROMOTOR|PROCURADOR|JUIZ|DESEMBARGADOR)")
_CARGO_SEM_CONTEUDO = re.compile(r"^(\d+|-+|DESCONHECIDO|SEM CARGO)?$")
_MATRICULA_SEM_CONTEUDO = re.compile(r"^0*$")

SEGMENTO_MP = {"mpf": "Federal", "mpt": "Trabalho", "mpm": "Militar"}


def _sem_acento(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in s if not unicodedata.combining(c)).upper().strip()


def categoria(cargo: str, tipo_orgao: str) -> str | None:
    """Categoria da pessoa, ou None quando a linha não entra no catálogo.

    Pensionistas e servidores ficam fora. Em tribunais, promotores e procuradores também ficam
    fora, porque já são registrados pelo Ministério Público de origem.
    """
    c = _sem_acento(cargo)
    if _PENSIONISTA.search(c):
        return None
    if _SERVIDOR.match(c) and not _MEMBRO_EM_FUNCAO.search(c):
        return None
    if tipo_orgao == "ministerio_publico":
        return "membro_mp"
    if _MINISTERIO_PUBLICO.search(c):
        return None
    return "magistrado"


def limpar_texto(texto: str | None) -> str:
    """Remove quebras de linha, tabulações e espaços repetidos que algumas fontes publicam."""
    return " ".join((texto or "").split())


def limpar_cargo(cargo: str) -> str:
    """Cargos sem conteúdo útil na fonte (zero, traço, número, "desconhecido") viram vazio."""
    cargo = limpar_texto(cargo)
    return "" if _CARGO_SEM_CONTEUDO.match(_sem_acento(cargo)) else cargo


def limpar_matricula(matricula: str) -> str:
    matricula = (matricula or "").strip()
    return "" if _MATRICULA_SEM_CONTEUDO.match(matricula) else matricula


def _metadados_orgao(o: dict, atual: dict) -> dict:
    sigla = o["id_orgao"].upper()
    uf = o.get("uf") if len(o.get("uf") or "") == 2 else ""
    if o["tipo"] == "tribunal":
        segmento = o.get("jurisdicao") or atual.get("segmento", "")
        codigos = " ".join(c for c, s in TRIBUNAL_POR_CODIGO.items() if s == sigla)
    else:
        segmento = SEGMENTO_MP.get(o["id_orgao"], "Estadual")
        codigos = ""
    return {
        "sigla": sigla,
        "nome": o.get("nome") or atual.get("nome", ""),
        "tipo": o["tipo"],
        "segmento": segmento,
        "uf": uf,
        "codigos_cnj": codigos,
        "ultimo_mes_fonte": atual.get("ultimo_mes_fonte", ""),
    }


def corrigir_codificacao(nome: str, conhecidos: set[str]) -> str:
    """Repara nomes com codificação quebrada na fonte.

    Quando há mais de uma leitura possível, prefere a que já existe no órgão.
    """
    leituras = reparar_codificacao(nome)
    if not leituras:
        return nome
    for leitura in leituras:
        if normalizar_nome(leitura) in conhecidos:
            return leitura
    return leituras[0]


def _observar(caminhos: Caminhos, orgao: str, tipo: str, meses: list[str],
              conhecidos: set[str] | None = None) -> tuple[dict, str | None, set]:
    """Lê do cache os meses de um órgão.

    Retorna as observações por nome normalizado, o último mês com dados e os nomes
    que apareceram repetidos dentro de um mesmo mês.
    """
    conhecidos = conhecidos or set()
    observacoes: dict[str, dict] = {}
    repetidos: set[str] = set()
    ultimo: str | None = None
    for mes in meses:
        linhas = fonte.ler_contracheque(caminhos.cache / orgao / f"{mes}.zip")
        if not linhas:
            continue
        ultimo = max(ultimo or mes, mes)
        no_mes: defaultdict[str, int] = defaultdict(int)
        for linha in linhas:
            nome = corrigir_codificacao(limpar_texto(linha.get("nome")), conhecidos)
            chave = normalizar_nome(nome)
            cargo = (linha.get("funcao") or "").strip()
            cat = categoria(cargo, tipo)
            if not nome_identifica(chave) or not cat:
                continue
            no_mes[chave] += 1
            obs = observacoes.setdefault(chave, {"meses": set()})
            obs["meses"].add(mes)
            if mes >= obs.get("referencia", ""):
                obs.update(
                    referencia=mes,
                    categoria=cat,
                    nome_fonte=limpar_texto(nome).upper(),
                    cargo=limpar_cargo(cargo),
                    lotacao=limpar_texto(linha.get("local_trabalho")),
                    matricula=limpar_matricula(linha.get("matricula")) or obs.get("matricula", ""),
                )
        repetidos.update(k for k, n in no_mes.items() if n > 1)
    return observacoes, ultimo, repetidos


def sincronizar(caminhos: Caminhos, desde: str, filtro: set[str] | None = None, paralelo: int = 8) -> dict:
    registro = ler_csv(caminhos.pessoas)
    por_id = {r["id"]: r for r in registro}
    por_chave: dict[tuple[str, str], dict] = {(r["orgao"], r["nome_normalizado"]): r for r in registro}
    for apelido in ler_csv(caminhos.apelidos):
        alvo = por_id.get(apelido["id"])
        if alvo:
            por_chave.setdefault((alvo["orgao"], normalizar_nome(apelido["apelido"])), alvo)

    # Registros mesclados: novas observações atualizam o identificador vigente.
    canonico = {m["id_duplicado"]: m["id_canonico"] for m in ler_csv(caminhos.mesclagens)}

    def vigente(r: dict) -> dict:
        vistos = set()
        while r["id"] in canonico and r["id"] not in vistos and canonico[r["id"]] in por_id:
            vistos.add(r["id"])
            r = por_id[canonico[r["id"]]]
        return r

    # Hífen e apóstrofo variam entre meses na fonte ("D'AMICO", "D AMICO", "DAMICO").
    por_compacta: dict[tuple[str, str], dict] = {}
    for (sigla_r, chave_r), r in sorted(por_chave.items(), key=lambda t: ordem_id(t[1]["id"])):
        por_compacta.setdefault((sigla_r, chave_compacta(chave_r)), vigente(r))

    def localizar(sigla: str, chave: str) -> dict | None:
        r = por_chave.get((sigla, chave)) or por_compacta.get((sigla, chave_compacta(chave)))
        return vigente(r) if r else None

    sequencia: defaultdict[str, int] = defaultdict(int)
    for r in registro:
        sigla, seq = ordem_id(r["id"])
        sequencia[sigla] = max(sequencia[sigla], seq)

    orgaos_csv = {o["sigla"]: o for o in ler_csv(caminhos.orgaos)}
    orgaos = fonte.listar_orgaos(filtro)
    for o in orgaos:
        sigla = o["id_orgao"].upper()
        orgaos_csv[sigla] = _metadados_orgao(o, orgaos_csv.get(sigla, {}))

    meses_cache = fonte.baixar_pacotes(caminhos.cache, [o["id_orgao"] for o in orgaos], desde, paralelo)

    novos_total = 0
    revisao: list[dict] = []
    for o in orgaos:
        orgao, sigla = o["id_orgao"], o["id_orgao"].upper()
        conhecidos = {c for (s_, c) in por_chave if s_ == sigla}
        observacoes, ultimo, repetidos = _observar(caminhos, orgao, o["tipo"], meses_cache.get(orgao, []), conhecidos)
        if ultimo:
            atual = orgaos_csv[sigla]["ultimo_mes_fonte"]
            orgaos_csv[sigla]["ultimo_mes_fonte"] = max(atual or ultimo, ultimo)

        novos = []
        for chave, obs in observacoes.items():
            primeiro, ultimo_obs = min(obs["meses"]), max(obs["meses"])
            existente = localizar(sigla, chave)
            if not existente:
                novos.append((primeiro, chave, obs, ultimo_obs))
                continue
            if ultimo_obs >= (existente["ultimo_mes"] or ""):
                existente.update(categoria=obs["categoria"], cargo=obs["cargo"], lotacao=obs["lotacao"],
                                 ultimo_mes=ultimo_obs, matricula=obs["matricula"] or existente["matricula"])
                if existente["nome_normalizado"] == chave:
                    existente["nome_fonte"] = obs["nome_fonte"]
            if not existente["primeiro_mes"] or primeiro < existente["primeiro_mes"]:
                existente["primeiro_mes"] = primeiro
            if chave in repetidos:
                existente["homonimo_suspeito"] = "1"

        # Ordem determinística: quem apareceu antes na fonte recebe o id menor.
        for primeiro, chave, obs, ultimo_obs in sorted(novos, key=lambda n: (n[0], n[1])):
            sequencia[sigla] += 1
            linha = {
                "id": novo_id(sigla, sequencia[sigla]),
                "orgao": sigla,
                "categoria": obs["categoria"],
                "nome_fonte": obs["nome_fonte"],
                "nome_normalizado": chave,
                "cargo": obs["cargo"],
                "lotacao": obs["lotacao"],
                "matricula": obs["matricula"],
                "primeiro_mes": primeiro,
                "ultimo_mes": ultimo_obs,
                "origem": "dadosjusbr",
                "homonimo_suspeito": "1" if chave in repetidos else "",
            }
            registro.append(linha)
            por_id[linha["id"]] = linha
            por_chave[(sigla, chave)] = linha
            por_compacta.setdefault((sigla, chave_compacta(chave)), linha)
        novos_total += len(novos)

        for chave in sorted(repetidos):
            alvo = localizar(sigla, chave)
            if alvo:
                revisao.append({"id": alvo["id"], "orgao": sigla, "nome_normalizado": chave,
                                "motivo": "mesmo nome mais de uma vez no mesmo mes"})
        print(f"{sigla}: {len(observacoes)} na fonte, {len(novos)} novos, ultimo mes {ultimo}", flush=True)

    registro.sort(key=lambda r: ordem_id(r["id"]))
    gravar_csv(caminhos.pessoas, registro, COLUNAS_PESSOAS)
    gravar_csv(caminhos.orgaos, sorted(orgaos_csv.values(), key=lambda t: t["sigla"]), COLUNAS_ORGAOS)
    # A lista de revisão acumula: um caso só sai quando alguém o resolve.
    unicos = {(r["id"], r["motivo"]): r for r in ler_csv(caminhos.homonimos) + revisao}
    gravar_csv(caminhos.homonimos, sorted(unicos.values(), key=lambda r: ordem_id(r["id"])), COLUNAS_HOMONIMOS)
    return {"pessoas": len(registro), "novos": novos_total, "orgaos": len(orgaos)}
