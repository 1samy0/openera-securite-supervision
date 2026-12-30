# OPENERA – Sécurité & supervision d'une suite collaborative auto-hébergée

Projet informatique de 3e année à l'**ESIEA** (S4, octobre 2025 – février 2026), réalisé en équipe de 5.
Objectif du commanditaire : remplacer Microsoft 365 par **CryptPad** (suite collaborative chiffrée de bout en bout), hébergé en interne, en HTTPS, supervisé, sauvegardé, avec un outil Python d'analyse du trafic réseau.

> **Mon rôle : responsable sécurité.** Ce dépôt regroupe **ma partie** du projet : HTTPS & reverse proxy, IDS Python, supervision et alertes, sauvegardes, personnalisation du portail.
> L'infrastructure as code (Terraform, Packer, Vagrant, pfSense, VLAN) a été réalisée par d'autres membres de l'équipe dans le dépôt GitLab de l'école ; elle n'est pas reprise ici.

## Architecture (laboratoire de démonstration)

```mermaid
flowchart LR
    U[Utilisateur] -->|HTTPS 443| CF[Cloudflare Tunnel]
    CF --> NG[Nginx<br/>reverse proxy TLS]
    subgraph VM1 [VM cryptpad]
        NG --> CP[CryptPad<br/>Docker :3000]
        IDS[IDS Python / Scapy<br/>:8000/metrics]
        NE1[node-exporter :9100]
        CA[cAdvisor :8080]
    end
    subgraph VM2 [VM supervision]
        PR[Prometheus :9090] --> GR[Grafana :3000]
        GR -->|alertes| SL[Slack]
        BB[Blackbox exporter]
    end
    PR -->|scrape| IDS
    PR -->|scrape| NE1
    PR -->|scrape| CA
    BB -->|sonde HTTP| CF
```

| Composant | Rôle |
|---|---|
| CryptPad (Docker Compose) | Suite collaborative chiffrée côté client |
| Nginx | Reverse proxy, terminaison TLS, redirection 80 → 443, en-têtes de sécurité, WebSocket |
| Cloudflare Tunnel (`cloudflared`) | Publication du service sans ouvrir de port entrant |
| IDS Python (Scapy + prometheus_client) | Détection des scans XMAS et NULL et des SYN flood ; métrique `ids_attacks_total` |
| Prometheus, node-exporter, cAdvisor, Blackbox | Collecte des métriques système, conteneurs et disponibilité du site |
| Grafana | Tableaux de bord et alertes (Slack) |
| Script de sauvegarde + cron | Archive quotidienne des données, rotation 7 jours |

## Voir le projet tourner en 5 minutes

Il faut seulement [Docker](https://www.docker.com/products/docker-desktop/) (Mac, Windows ou Linux).

```bash
git clone https://github.com/1samy0/openera-securite-supervision.git
cd openera-securite-supervision
docker compose up -d --build
```

Sur Mac, `bash demarrer.command` fait la même chose, démarre Docker si besoin et ouvre la page.

| Adresse | Ce qu'on y trouve |
|---|---|
| <http://localhost:8088> | **Page de contrôle** : état des services, boutons pour attaquer l'IDS, journal en direct |
| <http://localhost:3000> | Le portail OPENERA, puis CryptPad |
| <http://localhost:3002> | Le tableau de bord Grafana |
| <http://localhost:9090> | Prometheus |

`bash demo/test.sh` vérifie automatiquement que tout répond et que l'IDS détecte bien les attaques.
Pour arrêter : `docker compose down` (ajouter `-v` pour effacer aussi les données).

## Contenu du dépôt

```
compose.yaml                démo complète sur un seul PC
demo/                       page de contrôle, générateur de paquets, test de bout en bout
vm-cryptpad/
  docker-compose.yml        CryptPad, node-exporter, cAdvisor
  config/config.js          configuration CryptPad
  nginx/cryptpad.conf       reverse proxy HTTPS
  nginx/portail/index.html  portail d'accueil personnalisé
  ids/detection.py          règles de détection (sans dépendance, testées)
  ids/ids_prometheus.py     écoute réseau + export Prometheus
  ids/ids_dashboard.py      même IDS avec une page web
vm-supervision/
  docker-compose.yml        Prometheus, Grafana, node-exporter, Blackbox
  config/                   cibles, alertes, tableau de bord Grafana
scripts/
  generate_ssl.sh           certificat et clé privée
  backup_cryptpad.sh        sauvegarde, vérification, rotation
tests/                      tests unitaires de l'IDS
docs/AUDIT.md               problèmes trouvés à la relecture, corrections, limites
```

## L'IDS en bref

Le script écoute l'interface réseau avec Scapy et regarde les **flags TCP** de chaque paquet :

| Flags | Valeur | Interprétation |
|---|---|---|
| FIN + PSH + URG | `0x29` | scan XMAS : alerte dès le premier paquet |
| aucun | `0x00` | scan NULL : alerte dès le premier paquet |
| SYN seul | `0x02` | normal en soi ; SYN flood au-delà de 20 en 5 secondes pour une même IP |

Chaque détection incrémente `ids_attacks_total{type="..."}`. Prometheus collecte la métrique toutes les 5 s et
déclenche l'alerte `AttaqueDetectee` ; Grafana affiche `increase(ids_attacks_total[1m])`.

Pendant le projet, les tests ont été faits en laboratoire isolé avec `hping3` depuis la VM de supervision, et
les alertes partaient sur Slack.

## Installer sur deux VM (comme dans le projet)

```bash
# --- VM cryptpad (Debian) ---
sudo apt install nginx python3-scapy python3-prometheus-client python3-flask
sudo bash scripts/generate_ssl.sh openera.example.com
sudo cp vm-cryptpad/nginx/cryptpad.conf /etc/nginx/sites-enabled/
sudo mkdir -p /var/www/openera && sudo cp vm-cryptpad/nginx/portail/index.html /var/www/openera/
sudo nginx -t && sudo systemctl reload nginx

cd vm-cryptpad
mkdir -p data/{blob,block,customize,data,files}
sudo chown -R 4001:4001 data          # utilisateur du conteneur CryptPad
docker compose up -d
sudo python3 ids/ids_prometheus.py ens33   # interface à vérifier avec « ip a »

# --- VM supervision ---
cp .env.example vm-supervision/.env   # puis changer le mot de passe Grafana
cd vm-supervision && docker compose up -d
```

Le domaine `openera.example.com` et l'adresse `10.0.0.100` sont des exemples à remplacer.

## Intégration continue

À chaque push, GitHub Actions :

1. vérifie le style du code Python et lance les tests de l'IDS ;
2. analyse les scripts Bash (`shellcheck`) ;
3. valide les fichiers YAML, Docker Compose, Prometheus et Nginx ;
4. **lance toute la démo, attaque l'IDS et vérifie qu'il détecte** (`demo/test.sh`) ;
5. recherche des secrets oubliés (`gitleaks`).

## Ce que j'ai appris / améliorations possibles

- Ne jamais versionner de secrets : `.gitignore` sur `*.key`, `*.crt`, `*.pem`, `.env`, et scan automatique en CI.
- Régler les seuils d'alerte pour éviter l'« alert fatigue » : trop d'alertes, plus personne ne les lit.
- Tester vraiment : plusieurs défauts listés dans [l'audit](docs/AUDIT.md) ne se voyaient pas à la lecture.
- Pistes : certificats Let's Encrypt, sauvegardes hors de la VM, test de restauration, déploiement depuis la pipeline.

## Équipe

Samy Bekhti (responsable sécurité), Erwan Hammache (DevOps), Jonadab Tokplen (responsable infra réseau), Paul Rouquette (Scrum Master), Alexandre Héry (développeur full-stack). Encadrant : Yacine Zalani.
