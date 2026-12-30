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
| IDS Python (Scapy + prometheus_client) | Détection de scans XMAS, NULL et SYN flood ; métrique `ids_attacks_total` |
| Prometheus, node-exporter, cAdvisor, Blackbox | Collecte des métriques système, conteneurs et disponibilité du site |
| Grafana | Tableaux de bord et alertes (Slack) |
| Script de sauvegarde + cron | Archive quotidienne des données, rotation 7 jours |

## Contenu du dépôt

```
vm-cryptpad/
  docker-compose.yml        CryptPad + node-exporter
  config/config.js          configuration CryptPad (domaine, stockage, admins)
  nginx/cryptpad.conf       reverse proxy HTTPS
  customize/www/index.html  portail d'accueil personnalisé
  ids/ids_prometheus.py     IDS : détection + export Prometheus
  ids/ids_dashboard.py      variante avec mini tableau de bord web (Flask)
vm-supervision/
  docker-compose.yml        Prometheus, Grafana, node-exporter, Blackbox
  config/prometheus.yml     cibles de collecte (VM, IDS, cAdvisor, site)
scripts/
  generate_ssl.sh           génération du certificat et protection de la clé privée
  backup_cryptpad.sh        sauvegarde + rotation
.github/workflows/ci.yml    pipeline d'intégration continue
```

## L'IDS en bref

Le script écoute l'interface réseau avec Scapy et regarde les **flags TCP** de chaque paquet :

| Flags | Valeur | Interprétation |
|---|---|---|
| FIN + PSH + URG | `0x29` | scan XMAS |
| aucun | `0x00` | scan NULL |
| SYN seul | `0x02` | SYN flood (compté puis seuillé dans Grafana) |

Chaque détection incrémente `ids_attacks_total{type="..."}`. Prometheus collecte la métrique toutes les 5 s ; Grafana affiche `increase(ids_attacks_total[1m])` et déclenche une alerte Slack au-delà d'un seuil (pour ignorer le bruit de fond normal des connexions).

Tests réalisés en laboratoire isolé avec `hping3` depuis la VM de supervision (SYN flood, scans XMAS et NULL).
Le script tourne en service `systemd` (`ids.service`).

## Lancer le labo (deux VM, comme dans le projet)

```bash
# VM cryptpad
sudo ./scripts/generate_ssl.sh
cd vm-cryptpad && docker compose up -d
sudo pip install scapy prometheus_client
sudo python3 ids/ids_prometheus.py

# VM supervision
cd vm-supervision
cp ../.env.example .env   # puis renseigner le mot de passe Grafana
docker compose up -d
```

## Tester sur un seul PC (démo locale)

Il faut un Linux avec Docker (ou une VM Debian/Ubuntu). En production, le projet tournait sur deux VM ;
ici tout tourne sur la même machine, donc on décale deux ports.

```bash
git clone https://github.com/1samy0/openera-securite-supervision.git
cd openera-securite-supervision

# 1. CryptPad (+ node-exporter décalé sur le port 9101)
cd vm-cryptpad
NODE_EXPORTER_PORT=9101 docker compose up -d
#    -> http://localhost:3000 (le premier démarrage prend 1 à 2 minutes)

# 2. Supervision (Grafana décalé sur le port 3002)
cd ../vm-supervision
cp ../.env.example .env          # puis choisir un mot de passe Grafana
GRAFANA_PORT=3002 docker compose up -d
#    -> Prometheus : http://localhost:9090   Grafana : http://localhost:3002

# 3. IDS sur l'interface locale, puis un scan XMAS pour le tester
sudo pip install scapy prometheus_client
sudo python3 ../vm-cryptpad/ids/ids_prometheus.py lo
sudo hping3 -c 3 -X -p 80 127.0.0.1    # dans un autre terminal
curl -s localhost:8000 | grep ids_attacks_total
```

En local, les cibles Prometheus du labo (adresse `10.0.0.100`, sonde HTTPS de `openera.example.com`)
apparaissent « DOWN » : c'est normal, elles correspondent au réseau du projet.

## Intégration continue

À chaque push, GitHub Actions :
1. vérifie le code Python (`flake8`) et sa compilation ;
2. analyse les scripts Bash (`shellcheck`) ;
3. valide les fichiers YAML et les fichiers Docker Compose ;
4. recherche des secrets oubliés (`gitleaks`).

## Ce que j'ai appris / améliorations possibles

- Ne jamais versionner de secrets : `.gitignore` sur `*.key`, `*.crt`, `*.pem`, `.env`, et scan automatique en CI.
- Régler les seuils d'alerte pour éviter l'« alert fatigue ».
- Pistes : certificats Let's Encrypt avec renouvellement automatique, IDS conteneurisé, détection par fenêtre temporelle (nombre de SYN par IP et par seconde), test de restauration automatisé des sauvegardes, déploiement de cette stack depuis la pipeline.

## Équipe

Samy Bekhti (responsable sécurité), Erwan Hammache (DevOps), Jonadab Tokplen (responsable infra réseau), Paul Rouquette (Scrum Master), Alexandre Héry (développeur full-stack). Encadrant : Yacine Zalani.
