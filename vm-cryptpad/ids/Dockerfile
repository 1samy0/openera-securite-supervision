FROM python:3.13-slim

# libpcap : pour lire le trafic réseau. libcap2-bin : pour la commande setcap plus bas.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpcap-dev libcap2-bin \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./

# Sécurité : le programme ne tourne pas en root.
# Python reçoit un seul droit spécial, celui d'écouter le réseau.
RUN setcap cap_net_raw+ep "$(readlink -f /usr/local/bin/python3)" \
    && useradd --create-home ids
USER ids

# Dans un conteneur, la carte réseau s'appelle toujours eth0
ENV IDS_INTERFACE=eth0

EXPOSE 5000 8000
CMD ["python", "ids_dashboard.py"]
