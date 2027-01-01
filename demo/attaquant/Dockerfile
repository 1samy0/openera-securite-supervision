FROM python:3.13-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends libcap2-bin \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN pip install --no-cache-dir "scapy>=2.6,<3"
COPY attaque.py .
# Pas de root : Python reçoit seulement le droit d'envoyer des paquets réseau
RUN setcap cap_net_raw+ep "$(readlink -f /usr/local/bin/python3)" \
    && useradd --create-home attaquant
USER attaquant
CMD ["python", "attaque.py"]
