"""Règles de détection de l'IDS.

Ce fichier ne dépend ni de Scapy ni de Prometheus : on peut donc le tester
sans carte réseau et sans droits root (voir tests/test_detection.py).
"""
import time
from collections import defaultdict, deque

# Valeur des flags TCP (un bit par flag : FIN=0x01, SYN=0x02, PSH=0x08, URG=0x20)
XMAS = 0x29   # FIN + PSH + URG
NULL = 0x00   # aucun flag
SYN = 0x02    # SYN seul : demande de connexion

TYPES_ATTAQUE = ("XMAS", "NULL", "SYN_FLOOD")


class Detecteur:
    """Dit si un paquet TCP est suspect.

    XMAS et NULL n'existent pas dans un trafic normal : un seul paquet suffit.
    Un SYN est normal (toute connexion commence par là) : on ne lève une alerte
    que si la même IP en envoie plus de `seuil_syn` en `fenetre` secondes.
    """

    def __init__(self, seuil_syn=20, fenetre=5.0, max_ip=10000, horloge=time.monotonic):
        self.seuil_syn = seuil_syn
        self.fenetre = fenetre
        self.max_ip = max_ip
        self.horloge = horloge
        self.syn_par_ip = defaultdict(deque)

    def analyser(self, ip_source, flags):
        """Renvoie "XMAS", "NULL", "SYN_FLOOD", ou None si le paquet est normal."""
        flags = int(flags)
        if flags == XMAS:
            return "XMAS"
        if flags == NULL:
            return "NULL"
        if flags == SYN:
            return self._compter_syn(ip_source)
        return None

    def _compter_syn(self, ip_source):
        maintenant = self.horloge()
        if len(self.syn_par_ip) >= self.max_ip:
            self._oublier_anciennes_ip(maintenant)

        dates = self.syn_par_ip[ip_source]
        dates.append(maintenant)
        while maintenant - dates[0] > self.fenetre:
            dates.popleft()

        if len(dates) > self.seuil_syn:
            dates.clear()   # une alerte par rafale, pas une par paquet
            return "SYN_FLOOD"
        return None

    def _oublier_anciennes_ip(self, maintenant):
        """Évite que la mémoire grossisse si l'attaquant change d'IP à chaque paquet."""
        for ip in list(self.syn_par_ip):
            dates = self.syn_par_ip[ip]
            if not dates or maintenant - dates[-1] > self.fenetre:
                del self.syn_par_ip[ip]
        if len(self.syn_par_ip) >= self.max_ip:
            self.syn_par_ip.clear()
