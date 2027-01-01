FROM python:3.13-slim

# Scapy utilise libpcap pour appliquer le filtre "tcp" au plus près du noyau
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpcap-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./

# Dans un conteneur, la carte réseau s'appelle toujours eth0
ENV IDS_INTERFACE=eth0

EXPOSE 5000 8000
CMD ["python", "ids_dashboard.py"]
