#!/usr/bin/env python3
"""IDS : écoute le réseau, détecte les scans et expose les compteurs à Prometheus.

Usage : sudo python3 ids_prometheus.py [interface]
"""
import os
import sys
import time

from prometheus_client import Counter, Gauge, start_http_server
from scapy.all import IP, TCP, sniff

from detection import TYPES_ATTAQUE, Detecteur

# --- CONFIGURATION ---
# Interface réseau : argument, variable IDS_INTERFACE, ou ens33 par défaut (vérifier avec "ip a")
INTERFACE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("IDS_INTERFACE", "ens33")
PORT = int(os.environ.get("IDS_PORT_METRIQUES", "8000"))
SEUIL_SYN = int(os.environ.get("IDS_SEUIL_SYN", "20"))      # nombre de SYN par IP...
FENETRE = float(os.environ.get("IDS_FENETRE", "5"))         # ...sur ce nombre de secondes

# --- MÉTRIQUES PROMETHEUS ---
ATTAQUES = Counter("ids_attacks_total", "Attaques détectées", ["type"])
PAQUETS = Counter("ids_packets_total", "Paquets TCP analysés")
ACTIF = Gauge("ids_sniffer_actif", "1 si l'écoute réseau fonctionne, 0 sinon")

# On crée chaque compteur à 0 dès le départ. Sinon la série n'existe pas avant la
# première attaque, et increase() dans Grafana rate justement cette première attaque.
for _type in TYPES_ATTAQUE:
    ATTAQUES.labels(type=_type)

detecteur = Detecteur(SEUIL_SYN, FENETRE)


def traiter_paquet(paquet, sur_alerte=None):
    """Appelée par Scapy pour chaque paquet TCP capturé."""
    if not (paquet.haslayer(IP) and paquet.haslayer(TCP)):
        return
    PAQUETS.inc()
    ip_source = paquet[IP].src
    type_attaque = detecteur.analyser(ip_source, paquet[TCP].flags)
    if type_attaque:
        ATTAQUES.labels(type=type_attaque).inc()
        print(f"[ALERTE] {type_attaque} depuis {ip_source}", flush=True)
        if sur_alerte:
            sur_alerte(type_attaque, ip_source)


def ecouter(sur_alerte=None):
    """Écoute l'interface. Relance l'écoute si elle s'arrête (interface coupée, etc.)."""
    while True:
        try:
            print(f"[INFO] Écoute sur {INTERFACE}", flush=True)
            sniff(
                iface=INTERFACE, filter="tcp", store=False,
                prn=lambda paquet: traiter_paquet(paquet, sur_alerte),
                started_callback=lambda: ACTIF.set(1),
            )
        except PermissionError:
            sys.exit("[ERREUR] Droits insuffisants : relancer avec sudo.")
        except Exception as erreur:   # l'IDS doit survivre à une coupure réseau
            print(f"[ERREUR] Écoute interrompue : {erreur}", flush=True)
        ACTIF.set(0)
        time.sleep(5)


if __name__ == "__main__":
    try:
        start_http_server(PORT)
    except OSError:
        sys.exit(f"[ERREUR] Port {PORT} déjà utilisé : un autre IDS tourne peut-être déjà.")
    print(f"[INFO] Métriques sur le port {PORT}", flush=True)
    ecouter()
