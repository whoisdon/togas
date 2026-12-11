"""Identificação do tribunal a partir da numeração única de processos do CNJ.

O número segue o formato NNNNNNN-DD.AAAA.J.TR.OOOO (Resolução CNJ 65/2008):
J é o segmento do Judiciário, TR o tribunal dentro do segmento e OOOO a unidade
de origem. Os campos J e TR bastam para saber o tribunal com certeza.
"""
from __future__ import annotations

import re

# Códigos TR das unidades da federação, usados pelos segmentos estadual (8) e eleitoral (6).
UF_POR_CODIGO = {
    "01": "AC", "02": "AL", "03": "AP", "04": "AM", "05": "BA", "06": "CE", "07": "DF",
    "08": "ES", "09": "GO", "10": "MA", "11": "MT", "12": "MS", "13": "MG", "14": "PA",
    "15": "PB", "16": "PR", "17": "PE", "18": "PI", "19": "RJ", "20": "RN", "21": "RS",
    "22": "RO", "23": "RR", "24": "SC", "25": "SE", "26": "SP", "27": "TO",
}

SEGMENTOS = {
    "1": "Supremo Tribunal Federal",
    "2": "Conselho Nacional de Justiça",
    "3": "Superior Tribunal de Justiça",
    "4": "Justiça Federal",
    "5": "Justiça do Trabalho",
    "6": "Justiça Eleitoral",
    "7": "Justiça Militar da União",
    "8": "Justiça dos Estados e do Distrito Federal",
    "9": "Justiça Militar Estadual",
}

RE_NUMERO = re.compile(r"^(\d{7})-?(\d{2})\.?(\d{4})\.?(\d)\.?(\d{2})\.?(\d{4})$")


def _tabela() -> dict[str, str]:
    """Mapa "J.TR" para a sigla do tribunal no catálogo."""
    t = {"1.00": "STF", "3.00": "STJ", "5.00": "TST", "6.00": "TSE", "7.00": "STM"}
    for n in range(1, 7):
        t[f"4.{n:02d}"] = f"TRF{n}"
    for n in range(1, 25):
        t[f"5.{n:02d}"] = f"TRT{n}"
    for codigo, uf in UF_POR_CODIGO.items():
        t[f"8.{codigo}"] = "TJDFT" if uf == "DF" else f"TJ{uf}"
        t[f"6.{codigo}"] = f"TRE{uf}"
    # Justiça Militar da União: as auditorias (TR = circunscrição) integram o STM.
    for n in range(1, 13):
        t[f"7.{n:02d}"] = "STM"
    t.update({"9.13": "TJMMG", "9.21": "TJMRS", "9.26": "TJMSP"})
    return dict(sorted(t.items(), key=lambda kv: (int(kv[0][0]), kv[0])))


TRIBUNAL_POR_CODIGO = _tabela()


def apenas_digitos(numero: str) -> str:
    return re.sub(r"\D", "", numero or "")


def formatar(numero: str) -> str | None:
    """Devolve o número no formato NNNNNNN-DD.AAAA.J.TR.OOOO, ou None se não tiver 20 dígitos."""
    d = apenas_digitos(numero)
    if len(d) != 20:
        return None
    return f"{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}"


def digito_verificador_valido(numero: str) -> bool:
    """Confere os dígitos DD pelo módulo 97 (ISO 7064), como define a Resolução CNJ 65/2008."""
    d = apenas_digitos(numero)
    if len(d) != 20:
        return False
    base = d[:7] + d[9:] + d[7:9]
    return int(base) % 97 == 1


def tribunal_do_processo(numero: str) -> dict | None:
    """Tribunal de um processo a partir do número CNJ.

    Retorna {"numero", "segmento", "codigo", "tribunal", "orgao_origem", "digito_valido"}
    ou None quando o número não tem 20 dígitos ou o código não corresponde a um tribunal.
    """
    formatado = formatar(numero)
    if not formatado:
        return None
    d = apenas_digitos(numero)
    codigo = f"{d[13]}.{d[14:16]}"
    sigla = TRIBUNAL_POR_CODIGO.get(codigo)
    if not sigla:
        return None
    return {
        "numero": formatado,
        "segmento": SEGMENTOS.get(d[13]),
        "codigo": codigo,
        "tribunal": sigla,
        "orgao_origem": d[16:],
        "digito_valido": digito_verificador_valido(d),
    }
