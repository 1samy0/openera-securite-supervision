#!/usr/bin/env python3
from flask import Flask, render_template_string
import os
import sys
from scapy.all import sniff, TCP, IP
from prometheus_client import start_http_server, Counter
import threading
from collections import deque
from datetime import datetime
import logging

# --- CONFIGURATION ---
# Interface réseau : argument, variable IDS_INTERFACE, ou ens33 par défaut (vérifier avec "ip a")
INTERFACE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("IDS_INTERFACE", "ens33")
PORT_METRICS = 8000   # Port pour Prometheus
PORT_WEB = 5000       # Port du petit tableau de bord web de l'IDS

# --- MÉTRIQUES PROMETHEUS ---
ATTACK_COUNTER = Counter('ids_attacks_total', 'Nombre total d attaques détectées', ['type'])
PACKET_COUNTER = Counter('ids_packets_total', 'Nombre total de paquets scannés')

log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

app = Flask(__name__)
logs_securite = deque(maxlen=20)
stats = {"total_paquets": 0, "attaques": 0}


def sniffer_thread():
    print(f"🕵️  Sniffer actif sur l'interface : {INTERFACE}")

    def detecter(packet):
        try:
            stats["total_paquets"] += 1
            PACKET_COUNTER.inc()

            if packet.haslayer(IP) and packet.haslayer(TCP):
                src = packet[IP].src
                flags = packet[TCP].flags
                msg = ""
                type_attaque = ""

                if flags == 0x29:          # FIN + PUSH + URG
                    msg = "SCAN XMAS DÉTECTÉ (Flags: FPU)"
                    type_attaque = "XMAS"
                elif flags == 0:           # aucun flag
                    msg = "SCAN NULL DÉTECTÉ (No Flags)"
                    type_attaque = "NULL"

                if msg:
                    print(f"🚨 ALERTE: {msg} de {src}")
                    stats["attaques"] += 1
                    ATTACK_COUNTER.labels(type=type_attaque).inc()
                    logs_securite.appendleft({
                        "heure": datetime.now().strftime("%H:%M:%S"),
                        "ip": src,
                        "type": type_attaque,
                        "msg": msg,
                    })
        except Exception:
            pass

    try:
        sniff(iface=INTERFACE, filter="tcp", prn=detecter, store=0)
    except Exception as e:
        print(f"❌ Erreur critique sniffer : {e} (lancé avec sudo ?)")


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="2">
    <title>ESIEA IDS Center</title>
    <style>
        body { background-color: #0f0f0f; color: #00ff41; font-family: monospace; padding: 20px; }
        h1 { border-bottom: 2px solid #00ff41; padding-bottom: 10px; }
        .stat-box { display: flex; gap: 20px; margin-bottom: 20px; }
        .box { border: 1px solid #333; padding: 20px; width: 200px; text-align: center; background: #1a1a1a; }
        .big { font-size: 3em; font-weight: bold; }
        .red { color: #ff3333; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        td, th { border: 1px solid #333; padding: 10px; text-align: left; }
        th { background-color: #1a1a1a; }
    </style>
</head>
<body>
    <h1>🛡️ IDS DASHBOARD - ESIEA PROJECT</h1>
    <div class="stat-box">
        <div class="box">PAQUETS<div class="big">{{ stats.total_paquets }}</div></div>
        <div class="box red">ATTAQUES<div class="big">{{ stats.attaques }}</div></div>
    </div>
    <h2>LOGS TEMPS RÉEL (20 derniers)</h2>
    <table>
        <tr><th>HEURE</th><th>IP SOURCE</th><th>TYPE D'ATTAQUE</th></tr>
        {% for log in logs %}
        <tr><td>{{ log.heure }}</td><td>{{ log.ip }}</td><td class="red">{{ log.type }}</td></tr>
        {% endfor %}
    </table>
</body>
</html>
"""


@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE, stats=stats, logs=list(logs_securite))


if __name__ == '__main__':
    print(f"📈 Métriques Prometheus sur le port {PORT_METRICS}")
    start_http_server(PORT_METRICS)

    t = threading.Thread(target=sniffer_thread, daemon=True)
    t.start()

    print(f"🌐 Dashboard web sur http://0.0.0.0:{PORT_WEB}")
    app.run(host='0.0.0.0', port=PORT_WEB, debug=False, use_reloader=False)
