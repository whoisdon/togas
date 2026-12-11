import unittest

from togas.cnj import TRIBUNAL_POR_CODIGO, digito_verificador_valido, formatar, tribunal_do_processo


def numero_valido(sequencial: str, ano: str, j: str, tr: str, origem: str) -> str:
    """Monta um número CNJ com dígito verificador correto (módulo 97)."""
    dv = 98 - int(sequencial + ano + j + tr + origem + "00") % 97
    return f"{sequencial}-{dv:02d}.{ano}.{j}.{tr}.{origem}"


class TestCnj(unittest.TestCase):
    def test_tribunal_estadual(self):
        info = tribunal_do_processo(numero_valido("0601234", "2024", "8", "04", "0001"))
        self.assertEqual(info["tribunal"], "TJAM")
        self.assertEqual(info["orgao_origem"], "0001")
        self.assertTrue(info["digito_valido"])

    def test_aceita_numero_sem_mascara(self):
        numero = numero_valido("1000001", "2023", "5", "11", "0012")
        info = tribunal_do_processo(numero.replace("-", "").replace(".", ""))
        self.assertEqual(info["tribunal"], "TRT11")
        self.assertEqual(info["numero"], numero)

    def test_segmentos_especiais(self):
        casos = {"8.07": "TJDFT", "4.06": "TRF6", "6.26": "TRESP", "9.13": "TJMMG", "7.03": "STM", "1.00": "STF"}
        for codigo, sigla in casos.items():
            self.assertEqual(TRIBUNAL_POR_CODIGO[codigo], sigla)

    def test_digito_invalido_e_sinalizado(self):
        numero = numero_valido("0601234", "2024", "8", "04", "0001")
        errado = numero[:8] + ("00" if numero[8:10] != "00" else "01") + numero[10:]
        self.assertFalse(tribunal_do_processo(errado)["digito_valido"])
        self.assertFalse(digito_verificador_valido(errado))

    def test_numero_invalido(self):
        self.assertIsNone(formatar("123"))
        self.assertIsNone(tribunal_do_processo("0000000-00.2024.8.99.0001"))


if __name__ == "__main__":
    unittest.main()
