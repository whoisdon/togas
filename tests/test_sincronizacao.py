import unittest

from togas.sincronizacao import categoria, corrigir_codificacao, limpar_cargo, limpar_matricula, limpar_texto


class TestCategoria(unittest.TestCase):
    def test_pensionistas_ficam_fora_em_qualquer_orgao(self):
        for cargo in ("PENSIONISTA", "Pensão Civil", "PENSIONISTA DE MAGISTRADO", "INATIVOS E PENSIONISTAS"):
            self.assertIsNone(categoria(cargo, "tribunal"), cargo)
            self.assertIsNone(categoria(cargo, "ministerio_publico"), cargo)

    def test_membros_do_mp_so_entram_pelo_proprio_ministerio_publico(self):
        for cargo in ("PROMOTOR ELEITORAL", "PROCURADOR DA REPÚBLICA", "Procurador-Chefe MPT/RJ"):
            self.assertIsNone(categoria(cargo, "tribunal"), cargo)
        self.assertEqual(categoria("PROMOTOR DE JUSTIÇA DE ENTRÂNCIA FINAL", "ministerio_publico"), "membro_mp")
        self.assertEqual(categoria("MEMBRO", "ministerio_publico"), "membro_mp")

    def test_servidores_ficam_fora(self):
        for cargo in ("ASSESSOR JURIDICO PROC.DE JUSTICA", "TECNICO MINISTERIAL", "ASS.DE PROM.DE JUST.DE ENT.INICIAL",
                      "Técnico Judiciário", "CHEFE DE SECRETARIA"):
            self.assertIsNone(categoria(cargo, "ministerio_publico"), cargo)
            self.assertIsNone(categoria(cargo, "tribunal"), cargo)

    def test_membro_em_funcao_de_chefia_continua(self):
        self.assertEqual(categoria("CHEFE DE GABINETE, 1º PROMOTOR(A) DE JUSTICA", "ministerio_publico"), "membro_mp")
        self.assertEqual(categoria("SERVIDOR/MAGISTRADO APOSENTADO", "tribunal"), "magistrado")
        self.assertEqual(categoria("JUIZ AUXILIAR", "tribunal"), "magistrado")

    def test_magistrados(self):
        for cargo in ("JUIZ DE DIREITO DE ENTRÂNCIA FINAL", "DESEMBARGADOR", "MINISTRO", "JUIZ ELEITORAL",
                      "JURISTA", "PRETOR", "TOGADO CLASSISTA", "APOSENTADO", ""):
            self.assertEqual(categoria(cargo, "tribunal"), "magistrado", cargo)


class TestLimpeza(unittest.TestCase):
    def test_texto_sem_quebras_nem_espacos_repetidos(self):
        self.assertEqual(limpar_texto(" FULANO\r\nDE  TAL\t"), "FULANO DE TAL")
        self.assertEqual(limpar_texto(None), "")

    def test_cargo_sem_conteudo(self):
        for cargo in ("0", "-", "30980068", "DESCONHECIDO", "Sem cargo", ""):
            self.assertEqual(limpar_cargo(cargo), "", cargo)
        self.assertEqual(limpar_cargo(" Juiz Federal "), "Juiz Federal")

    def test_matricula_sem_conteudo(self):
        self.assertEqual(limpar_matricula("000"), "")
        self.assertEqual(limpar_matricula(" 12345 "), "12345")


if __name__ == "__main__":
    unittest.main()


class TestCorrigirCodificacao(unittest.TestCase):
    def test_prefere_a_leitura_que_ja_existe_no_orgao(self):
        quebrado = "LINDOMAR COQUEIRO JÃ\u0160NIOR"
        self.assertEqual(corrigir_codificacao(quebrado, {"LINDOMAR COQUEIRO JUNIOR"}), "LINDOMAR COQUEIRO JÚNIOR")
        self.assertEqual(corrigir_codificacao("RONALDO DESTÃ\u0160RRO", {"RONALDO DESTERRO"}), "RONALDO DESTÊRRO")

    def test_nome_correto_passa_direto(self):
        self.assertEqual(corrigir_codificacao("JOÃO DA SILVA", set()), "JOÃO DA SILVA")
