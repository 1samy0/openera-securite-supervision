# Installer OPENERA sur deux serveurs

C'est l'installation utilisée pendant le projet. Pour un simple essai, `docker compose up -d --build` suffit (voir le [README](../README.md)).

Le domaine `openera.example.com` et l'adresse `10.0.0.100` sont des exemples à remplacer.

## Serveur 1 : CryptPad

```bash
sudo apt install nginx python3-scapy python3-prometheus-client python3-flask
sudo bash scripts/generate_ssl.sh openera.example.com
sudo cp vm-cryptpad/nginx/cryptpad.conf /etc/nginx/sites-enabled/
sudo mkdir -p /var/www/openera && sudo cp vm-cryptpad/nginx/portail/index.html /var/www/openera/
sudo nginx -t && sudo systemctl reload nginx

cd vm-cryptpad
mkdir -p data/{blob,block,customize,data,files}
sudo chown -R 4001:4001 data               # utilisateur du conteneur CryptPad
docker compose up -d
sudo python3 ids/ids_prometheus.py ens33   # nom de la carte réseau : voir « ip a »
```

## Serveur 2 : supervision

```bash
cp .env.example vm-supervision/.env        # puis changer le mot de passe Grafana
cd vm-supervision && docker compose up -d
```

Le site était publié sur Internet par un tunnel Cloudflare, et les alertes Grafana partaient sur Slack.
