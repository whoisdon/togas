import unittest

from togas.registro import (
    chave_compacta,
    mes_seguinte,
    nome_identifica,
    normalizar_nome,
    ordem_id,
    reparar_codificacao,
)


class TestNormalizacao(unittest.TestCase):
    def test_remove_acentos_titulos_e_pontuacao(self):
        self.assertEqual(normalizar_nome("Des. José da Silva-Souza"), "JOSE DA SILVA SOUZA")
        self.assertEqual(normalizar_nome("Dra.  Ana   Conceição"), "ANA CONCEICAO")
        self.assertEqual(normalizar_nome("Min. João D'Ávila"), "JOAO D AVILA")

    def test_titulo_dentro_do_nome_nao_e_removido(self):
        self.assertEqual(normalizar_nome("Mindelo Juizado"), "MINDELO JUIZADO")

    def test_nome_que_identifica(self):
        self.assertTrue(nome_identifica("ANA SOUZA"))
        self.assertFalse(nome_identifica("ANA"))

    def test_meses_e_ids(self):
        self.assertEqual(mes_seguinte("2026-12"), "2027-01")
        self.assertEqual(ordem_id("TRT11-00042"), ("TRT11", 42))


if __name__ == "__main__":
    unittest.main()


class TestCodificacao(unittest.TestCase):
    def test_nome_correto_nao_e_alterado(self):
        self.assertEqual(reparar_codificacao("JOÃO MAGALHÃES"), [])

    def test_texto_utf8_lido_como_cp1252_em_maiusculas(self):
        self.assertIn("MAGALHÃES", reparar_codificacao("MAGALHÃ\u0191ES"))
        self.assertIn("JOSÉ", reparar_codificacao("JOSÃ\u2030"))
        self.assertIn("GONÇALVES", reparar_codificacao("GONÃ\u2021ALVES"))

    def test_byte_sem_caractere_no_cp1252(self):
        self.assertIn("CÁSSIA", reparar_codificacao("CÃ\x81SSIA"))

    def test_leitura_ambigua_traz_as_duas_opcoes(self):
        leituras = reparar_codificacao("JÃ\u0160NIOR")
        self.assertIn("JÚNIOR", leituras)
        self.assertIn("JÊNIOR", leituras)


class TestChaveCompacta(unittest.TestCase):
    def test_hifen_e_apostrofo(self):
        self.assertEqual(chave_compacta(normalizar_nome("Abi-Ramia")), chave_compacta(normalizar_nome("ABIRAMIA")))
        self.assertEqual(chave_compacta(normalizar_nome("D'Amico")), chave_compacta(normalizar_nome("D AMICO")))
