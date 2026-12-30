"""Tests des règles de l'IDS : python3 -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "vm-cryptpad" / "ids"))
from detection import Detecteur  # noqa: E402

SYN, SYN_ACK, ACK, PSH_ACK, FIN_ACK, RST = 0x02, 0x12, 0x10, 0x18, 0x11, 0x04


class TestDetecteur(unittest.TestCase):
    def setUp(self):
        self.heure = 0.0
        self.ids = Detecteur(seuil_syn=20, fenetre=5, max_ip=100, horloge=lambda: self.heure)

    def test_scan_xmas(self):
        self.assertEqual(self.ids.analyser("10.0.0.5", 0x29), "XMAS")

    def test_scan_null(self):
        self.assertEqual(self.ids.analyser("10.0.0.5", 0), "NULL")

    def test_trafic_normal_ignore(self):
        for flags in (SYN, SYN_ACK, ACK, PSH_ACK, FIN_ACK, RST):
            self.assertIsNone(self.ids.analyser("10.0.0.5", flags))

    def test_syn_flood_au_dela_du_seuil(self):
        resultats = [self.ids.analyser("10.0.0.5", SYN) for _ in range(21)]
        self.assertEqual(resultats[:20], [None] * 20)
        self.assertEqual(resultats[20], "SYN_FLOOD")

    def test_une_alerte_par_rafale(self):
        resultats = [self.ids.analyser("10.0.0.5", SYN) for _ in range(63)]
        self.assertEqual(resultats.count("SYN_FLOOD"), 3)

    def test_navigation_lente_sans_alerte(self):
        for _ in range(200):
            self.heure += 0.5   # 2 connexions par seconde : un utilisateur actif
            self.assertIsNone(self.ids.analyser("10.0.0.5", SYN))

    def test_les_ip_sont_comptees_separement(self):
        for i in range(50):
            self.assertIsNone(self.ids.analyser(f"10.0.0.{i}", SYN))

    def test_memoire_bornee(self):
        for i in range(5000):
            self.ids.analyser(f"10.{i // 256}.{i % 256}.1", SYN)
        self.assertLessEqual(len(self.ids.syn_par_ip), 100)


if __name__ == "__main__":
    unittest.main()
