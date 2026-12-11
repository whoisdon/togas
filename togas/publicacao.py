"""Geração da API estática em api/v1 a partir do registro e das contribuições.

Os arquivos são JSON servidos diretamente pelo GitHub ou pelo jsDelivr, sem servidor.
A pasta api/v1 é apagada e recriada a cada execução, de modo que o conteúdo depende
apenas dos arquivos em dados/ e contribuicoes/.
"""
from __future__ import annotations

import shutil
from collections import Counter, defaultdict

from . import __version__
from .cnj import RE_NUMERO, SEGMENTOS, TRIBUNAL_POR_CODIGO
from .registro import (
    CATEGORIAS,
    ORIGENS,
    TIPOS_ORGAO,
    Caminhos,
    gravar_json,
    ler_csv,
    mes_seguinte,
    normalizar_nome,
    ordem_id,
)

VERSAO_API = "1"
FONTE = {
    "nome": "DadosJusBr",
    "url": "https://dadosjusbr.org",
    "licenca": "CC-BY-4.0",
    "descricao": "Dados de pessoal publicados nos portais de transparência de tribunais e Ministérios Públicos.",
}
LICENCA = {"dados": "CC-BY-4.0", "codigo": "MIT"}
PADRAO_MES = r"^\d{4}-(0[1-9]|1[0-2])$"


def _resolver(id_: str, redirecionamentos: dict[str, str]) -> str:
    vistos: set[str] = set()
    while id_ in redirecionamentos and id_ not in vistos:
        vistos.add(id_)
        id_ = redirecionamentos[id_]
    return id_


def _esquema_pessoa() -> dict:
    texto = {"type": "string"}
    texto_ou_nulo = {"type": ["string", "null"]}
    mes = {"type": ["string", "null"], "pattern": PADRAO_MES}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "pessoa.schema.json",
        "title": "Pessoa",
        "description": "Magistrado ou membro do Ministério Público.",
        "type": "object",
        "required": ["id", "orgao", "categoria", "nome", "nome_normalizado", "situacao", "origem"],
        "properties": {
            "id": {"type": "string", "pattern": r"^[A-Z0-9]+-\d{5}$",
                   "description": "Identificador estável formado pela sigla do órgão e uma sequência."},
            "orgao": {**texto, "description": "Sigla do órgão."},
            "categoria": {"enum": list(CATEGORIAS)},
            "nome": {**texto, "description": "Nome para exibição, com acentos quando houver grafia aprovada."},
            "nome_fonte": {**texto, "description": "Nome como publicado pela fonte."},
            "nome_normalizado": {**texto, "description": "Chave de comparação: maiúsculas, sem acentos e sem títulos."},
            "cargo": {**texto_ou_nulo, "description": "Cargo no último mês em que apareceu na fonte."},
            "lotacao": {**texto_ou_nulo, "description": "Local de trabalho informado pelo órgão."},
            "matricula": {**texto_ou_nulo, "description": "Matrícula funcional, quando o órgão a publica."},
            "situacao": {"enum": ["na_fonte", "fora_da_fonte"]},
            "fora_da_fonte_desde": {**mes, "description": "Primeiro mês em que deixou de aparecer na fonte."},
            "primeiro_mes": mes,
            "ultimo_mes": mes,
            "apelidos": {"type": "array", "items": texto},
            "origem": {"enum": list(ORIGENS)},
            "homonimo_suspeito": {"type": "boolean"},
            "redirecionado_para": {**texto, "description": "Presente apenas em ids mesclados: id que passou a valer."},
        },
    }


def _esquema_orgao() -> dict:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "orgao.schema.json",
        "title": "Órgão",
        "type": "object",
        "required": ["sigla", "nome", "tipo", "total"],
        "properties": {
            "sigla": {"type": "string"},
            "nome": {"type": "string"},
            "tipo": {"enum": list(TIPOS_ORGAO)},
            "segmento": {"type": ["string", "null"]},
            "uf": {"type": ["string", "null"]},
            "codigos_cnj": {"type": "array", "items": {"type": "string", "pattern": r"^\d\.\d{2}$"}},
            "ultimo_mes_fonte": {"type": ["string", "null"], "pattern": PADRAO_MES},
            "total": {"type": "integer"},
            "na_fonte": {"type": "integer"},
            "por_categoria": {"type": "object", "additionalProperties": {"type": "integer"}},
            "arquivos": {"type": "object"},
        },
    }


def publicar(caminhos: Caminhos) -> dict:
    registro = ler_csv(caminhos.pessoas)
    orgaos = {o["sigla"]: o for o in ler_csv(caminhos.orgaos)}
    grafias = {g["id"]: g["nome_exibicao"].strip() for g in ler_csv(caminhos.grafias)}
    apelidos: defaultdict[str, list[str]] = defaultdict(list)
    for a in ler_csv(caminhos.apelidos):
        apelidos[a["id"]].append(a["apelido"].strip())
    redirecionamentos = {m["id_duplicado"]: m["id_canonico"] for m in ler_csv(caminhos.mesclagens)}

    # Os nomes de ids mesclados passam a ser apelidos do id canônico.
    for r in registro:
        if r["id"] in redirecionamentos:
            apelidos[_resolver(r["id"], redirecionamentos)].append(r["nome_fonte"])

    if caminhos.api.exists():
        shutil.rmtree(caminhos.api)

    por_orgao: defaultdict[str, list[dict]] = defaultdict(list)
    compacto = []
    for r in sorted(registro, key=lambda x: ordem_id(x["id"])):
        sigla = r["orgao"]
        pasta = caminhos.api / "pessoas" / sigla.lower()
        if r["id"] in redirecionamentos:
            gravar_json(pasta / f"{r['id']}.json", {
                "id": r["id"], "orgao": sigla,
                "redirecionado_para": _resolver(r["id"], redirecionamentos),
            }, compacto=True)
            continue
        ultimo_fonte = orgaos.get(sigla, {}).get("ultimo_mes_fonte")
        na_fonte = r["origem"] != "dadosjusbr" or not ultimo_fonte or r["ultimo_mes"] >= ultimo_fonte
        item = {
            "id": r["id"],
            "orgao": sigla,
            "categoria": r["categoria"],
            "nome": grafias.get(r["id"]) or r["nome_fonte"],
            "nome_fonte": r["nome_fonte"],
            "nome_normalizado": r["nome_normalizado"],
            "cargo": r["cargo"] or None,
            "lotacao": r["lotacao"] or None,
            "matricula": r["matricula"] or None,
            "situacao": "na_fonte" if na_fonte else "fora_da_fonte",
            "fora_da_fonte_desde": None if na_fonte else mes_seguinte(r["ultimo_mes"]),
            "primeiro_mes": r["primeiro_mes"] or None,
            "ultimo_mes": r["ultimo_mes"] or None,
            "apelidos": sorted(set(apelidos.get(r["id"], []))),
            "origem": r["origem"],
            "homonimo_suspeito": r["homonimo_suspeito"] == "1",
        }
        por_orgao[sigla].append(item)
        compacto.append([item["id"], sigla, item["categoria"], item["nome"], item["cargo"], item["situacao"]])
        gravar_json(pasta / f"{r['id']}.json", item, compacto=True)

    lista = []
    for sigla in sorted(set(orgaos) | set(por_orgao)):
        info = orgaos.get(sigla, {})
        itens = por_orgao.get(sigla, [])
        meta = {
            "sigla": sigla,
            "nome": info.get("nome") or sigla,
            "tipo": info.get("tipo") or None,
            "segmento": info.get("segmento") or None,
            "uf": info.get("uf") or None,
            "codigos_cnj": (info.get("codigos_cnj") or "").split(),
            "ultimo_mes_fonte": info.get("ultimo_mes_fonte") or None,
            "total": len(itens),
            "na_fonte": sum(1 for it in itens if it["situacao"] == "na_fonte"),
            "por_categoria": dict(sorted(Counter(it["categoria"] for it in itens).items())),
            "arquivos": {
                "pessoas": f"orgaos/{sigla.lower()}.json",
                "indice": f"indices/{sigla.lower()}.json",
            },
        }
        lista.append(meta)

        # Índice leve para a consulta mais comum: órgão e nome levam ao id.
        nomes: dict[str, str] = {}
        for it in itens:
            nomes.setdefault(it["nome_normalizado"], it["id"])
            for apelido in it["apelidos"]:
                nomes.setdefault(normalizar_nome(apelido), it["id"])
        gravar_json(caminhos.api / "indices" / f"{sigla.lower()}.json",
                    {"orgao": sigla, "nomes": dict(sorted(nomes.items()))}, compacto=True)
        gravar_json(caminhos.api / "orgaos" / f"{sigla.lower()}.json",
                    {"orgao": meta, "fonte": FONTE, "pessoas": itens}, compacto=True)

    pessoas = [p for itens in por_orgao.values() for p in itens]
    na_fonte = sum(1 for p in pessoas if p["situacao"] == "na_fonte")
    referencia = max((o["ultimo_mes_fonte"] for o in lista if o["ultimo_mes_fonte"]), default=None)

    gravar_json(caminhos.api / "orgaos.json", {"orgaos": lista})
    gravar_json(caminhos.api / "pessoas.json", {
        "colunas": ["id", "orgao", "categoria", "nome", "cargo", "situacao"],
        "linhas": compacto,
    }, compacto=True)
    gravar_json(caminhos.api / "redirecionamentos.json", {
        "redirecionamentos": {k: _resolver(k, redirecionamentos) for k in sorted(redirecionamentos)},
    })
    gravar_json(caminhos.api / "cnj.json", {
        "formato": "NNNNNNN-DD.AAAA.J.TR.OOOO",
        "expressao_regular": RE_NUMERO.pattern,
        "descricao": "Os campos J (segmento) e TR (tribunal) identificam o tribunal do processo. "
                     "A chave J.TR, por exemplo 8.04, leva à sigla do órgão.",
        "segmentos": SEGMENTOS,
        "tribunais": TRIBUNAL_POR_CODIGO,
    })
    gravar_json(caminhos.api / "schemas" / "pessoa.schema.json", _esquema_pessoa())
    gravar_json(caminhos.api / "schemas" / "orgao.schema.json", _esquema_orgao())
    gravar_json(caminhos.api / "index.json", {
        "nome": "togas",
        "versao_api": VERSAO_API,
        "versao_pacote": __version__,
        "referencia": referencia,
        "totais": {
            "orgaos": dict(sorted(Counter(o["tipo"] for o in lista).items())),
            "pessoas": len(pessoas),
            "por_categoria": dict(sorted(Counter(p["categoria"] for p in pessoas).items())),
            "na_fonte": na_fonte,
            "fora_da_fonte": len(pessoas) - na_fonte,
            "mesclados": len(redirecionamentos),
        },
        "licenca": LICENCA,
        "fonte": FONTE,
        "recursos": {
            "orgaos": "orgaos.json",
            "orgao": "orgaos/{sigla}.json",
            "indice": "indices/{sigla}.json",
            "pessoa": "pessoas/{sigla}/{id}.json",
            "pessoas": "pessoas.json",
            "redirecionamentos": "redirecionamentos.json",
            "cnj": "cnj.json",
            "esquemas": ["schemas/pessoa.schema.json", "schemas/orgao.schema.json"],
        },
    })
    return {"pessoas": len(pessoas), "orgaos": len(lista), "mesclados": len(redirecionamentos)}
