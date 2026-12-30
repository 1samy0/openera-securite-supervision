#!/usr/bin/env python3
import os
from scapy.all import sniff, TCP, IP
from prometheus_client import start_http_server, Counter
import sys

# --- CONFIGURATION ---
# Interface réseau : argument, variable IDS_INTERFACE, ou ens33 par défaut (vérifier avec "ip a")
INTERFACE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("IDS_INTERFACE", "ens33")
PORT = 8000           # Port d'écoute pour Prometheus

# --- DÉFINITION DES MÉTRIQUES ---
# On compte les attaques par 'type' (XMAS, NULL, SYN_FLOOD)
ATTACK_COUNTER = Counter('ids_attacks_total', 'Attaques détectées', ['type'])


# --- FONCTION DE DÉTECTION ---


def traitement_paquet(packet):
    try:
        # On ne regarde que les paquets IP + TCP
        if packet.haslayer(IP) and packet.haslayer(TCP):
            flags = packet[TCP].flags
            src_ip = packet[IP].src
            type_attaque = None

            # 1. Détection SCAN XMAS (Flags: FIN, PUSH, URG = 0x29)
            if flags == 0x29:
                type_attaque = "XMAS"

            # 2. Détection SCAN NULL (Aucun flag = 0)
            elif flags == 0:
                type_attaque = "NULL"

            # 3. Détection SYN FLOOD / DDoS (Flag: SYN = 0x02)
            elif flags == 0x02:
                type_attaque = "SYN_FLOOD"

            # Si une attaque est identifiée, on l'enregistre
            if type_attaque:
                print(f"🚨 [ALERTE] Attaque {type_attaque} détectée depuis {src_ip}")
                ATTACK_COUNTER.labels(type=type_attaque).inc()

    except Exception:
        # On ignore les erreurs de lecture pour ne pas arrêter le script
        pass


# --- DÉMARRAGE ---


if __name__ == '__main__':
    print(f"--- Démarrage de l'IDS sur {INTERFACE} ---")
    print(f"📡 Métriques disponibles sur http://0.0.0.0:{PORT}/metrics")

    # 1. Serveur HTTP pour Prometheus (en arrière-plan)
    try:
        start_http_server(PORT)
    except OSError:
        print(f"❌ ERREUR : Le port {PORT} est déjà utilisé. Tue l'ancien script (sudo pkill -f ids_prometheus.py) !")
        sys.exit(1)

    # 2. Sniffer (bloquant), filtré sur TCP
    try:
        print("🔍 Surveillance du trafic en cours...")
        sniff(iface=INTERFACE, filter="tcp", prn=traitement_paquet, store=0)
    except PermissionError:
        print("❌ ERREUR : Tu dois lancer ce script avec 'sudo' !")
    except Exception as e:
        print(f"❌ Erreur critique : {e}")
