#!/usr/bin/env python3
"""Même IDS que ids_prometheus.py, avec en plus une petite page web.

Usage : sudo python3 ids_dashboard.py [interface]
Page web : port 5000    État en JSON : /etat    Métriques Prometheus : port 8000
"""
import os
import threading
from collections import deque
from datetime import datetime

from flask import Flask, jsonify, render_template_string
from prometheus_client import REGISTRY, start_http_server

import ids_prometheus as ids

PORT_WEB = int(os.environ.get("IDS_PORT_WEB", "5000"))

app = Flask(__name__)   # NOSONAR : page en lecture seule, sans formulaire à protéger
journal = deque(maxlen=50)   # les 50 dernières alertes
totaux = {type_attaque: 0 for type_attaque in ids.TYPES_ATTAQUE}

PAGE = """
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="2">
    <title>OPENERA - IDS</title>
    <style>
        body { background: #0f0f0f; color: #00ff41; font-family: monospace; padding: 20px; }
        h1 { border-bottom: 2px solid #00ff41; padding-bottom: 10px; }
        .compteurs { display: flex; gap: 20px; flex-wrap: wrap; }
        .compteur { border: 1px solid #333; padding: 20px; min-width: 140px; text-align: center; background: #1a1a1a; }
        .valeur { font-size: 3em; font-weight: bold; }
        .rouge { color: #ff5555; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        td, th { border: 1px solid #333; padding: 10px; text-align: left; }
        th { background: #1a1a1a; }
    </style>
</head>
<body>
    <h1>OPENERA - Détection d'intrusion</h1>
    <p>{{ "Écoute active" if etat.actif else "ÉCOUTE ARRÊTÉE" }} sur {{ etat.interface }}</p>
    <div class="compteurs">
        <div class="compteur">Paquets<div class="valeur">{{ etat.paquets }}</div></div>
        {% for type, total in etat.attaques.items() %}
        <div class="compteur rouge">{{ type }}<div class="valeur">{{ total }}</div></div>
        {% endfor %}
    </div>
    <table>
        <tr><th>Heure</th><th>IP source</th><th>Attaque</th></tr>
        {% for ligne in etat.journal %}
        <tr><td>{{ ligne.heure }}</td><td>{{ ligne.ip }}</td><td class="rouge">{{ ligne.type }}</td></tr>
        {% endfor %}
    </table>
</body>
</html>
"""


def noter_alerte(type_attaque, ip_source):
    totaux[type_attaque] += 1
    journal.appendleft({
        "heure": datetime.now().strftime("%H:%M:%S"),
        "ip": ip_source,
        "type": type_attaque,
    })


def etat_actuel():
    return {
        "interface": ids.INTERFACE,
        "actif": REGISTRY.get_sample_value("ids_sniffer_actif") == 1,
        "paquets": int(REGISTRY.get_sample_value("ids_packets_total")),
        "attaques": dict(totaux),
        "journal": list(journal),
        "seuil_syn": ids.SEUIL_SYN,
        "fenetre": ids.FENETRE,
    }


@app.route("/")
def accueil():
    return render_template_string(PAGE, etat=etat_actuel())


@app.route("/etat")
def etat():
    return jsonify(etat_actuel())


if __name__ == "__main__":
    start_http_server(ids.PORT)
    threading.Thread(target=ids.ecouter, args=(noter_alerte,), daemon=True).start()
    app.run(host="0.0.0.0", port=PORT_WEB)   # NOSONAR : il faut écouter partout pour être joignable dans Docker
