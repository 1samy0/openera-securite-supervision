#!/usr/bin/env python3
"""Générateur de trafic de test pour la démo (équivalent de hping3).

La cible est fixée au démarrage : on ne peut pas la choisir depuis la requête.
"""
import json
import os
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from scapy.all import IP, TCP, RandShort, send

CIBLE = os.environ.get("CIBLE", "ids")
PORT_CIBLE = 80

# nom : (flags TCP, nombre de paquets)
SCENARIOS = {
    "xmas": ("FPU", 5),      # flags allumés "comme un sapin de Noël"
    "null": ("", 5),         # aucun flag
    "syn": ("S", 63),        # rafale de demandes de connexion
    "normal": ("S", 3),      # quelques connexions : l'IDS ne doit rien dire
}


def lancer(nom):
    flags, nombre = SCENARIOS[nom]
    adresse = socket.gethostbyname(CIBLE)
    paquets = [IP(dst=adresse) / TCP(sport=RandShort(), dport=PORT_CIBLE, flags=flags) for _ in range(nombre)]
    send(paquets, verbose=False)
    return {"scenario": nom, "paquets": nombre, "cible": CIBLE}


class Requete(BaseHTTPRequestHandler):
    def do_POST(self):
        nom = self.path.strip("/")
        if nom not in SCENARIOS:
            self.repondre(404, {"erreur": "scénario inconnu"})
            return
        try:
            self.repondre(200, lancer(nom))
        except OSError as erreur:
            self.repondre(503, {"erreur": str(erreur)})

    def repondre(self, code, contenu):
        corps = json.dumps(contenu).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)


if __name__ == "__main__":
    # HTTP suffit, ce service reste dans le réseau interne de Docker
    ThreadingHTTPServer(("0.0.0.0", 9000), Requete).serve_forever()  # NOSONAR
