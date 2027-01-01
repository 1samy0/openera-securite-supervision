# OPENERA

**Le projet en une phrase :** remplacer Microsoft 365 par un outil gratuit installé sur nos propres serveurs, et le protéger.

Projet d'école (ESIEA, octobre 2025 à février 2026), réalisé à 5. **Mon rôle : responsable sécurité.**

## À quoi sert chaque outil ?

| Outil | À quoi il sert |
|---|---|
| **CryptPad** | Écrire des documents à plusieurs, comme Word en ligne, mais chiffré |
| **Docker** | Lancer chaque outil dans une « boîte » séparée, avec une seule commande |
| **Nginx** | La porte d'entrée : il reçoit les visiteurs et passe le site en HTTPS |
| **IDS** (programme Python) | L'alarme : il écoute le réseau et prévient quand il voit une attaque |
| **Prometheus** | Il relève les chiffres toutes les 5 secondes (attaques, mémoire, pannes) |
| **Grafana** | Il affiche ces chiffres dans des graphiques |

```mermaid
flowchart LR
    V[Visiteur] --> N[Nginx] --> C[CryptPad]
    A[Attaquant] --> I[IDS] --> P[Prometheus] --> G[Grafana]
```

## Lancer le projet

Il faut seulement [Docker](https://www.docker.com/products/docker-desktop/).

```bash
git clone https://github.com/samy-bekhti/openera.git
cd openera
docker compose up -d --build
```

Ouvrir ensuite **<http://localhost:8088>** : la page montre l'état des services et des boutons pour simuler une attaque.

| Adresse | Ce qu'on y trouve |
|---|---|
| <http://localhost:8088> | La page de contrôle |
| <http://localhost:3000> | CryptPad |
| <http://localhost:3002> | Les graphiques Grafana |

Pour tout arrêter : `docker compose down`

## La pipeline

Une pipeline, c'est une suite de contrôles automatiques. À chaque modification du code, GitHub lance ces 5 étapes dans l'ordre.
**Si une étape échoue, tout s'arrête.**

```mermaid
flowchart LR
    L[1. Lint] --> T[2. Tests] --> Q[3. Qualité] --> P[4. Paquet] --> D[5. Déploiement]
```

| Étape | La question posée | L'outil |
|---|---|---|
| **1. Lint** | Le code est-il bien écrit ? | Ruff |
| **2. Tests** | L'IDS reconnaît-il les attaques ? | pytest |
| **3. Qualité** | Y a-t-il des bugs ou des failles ? | SonarQube |
| **4. Paquet** | On met l'IDS dans une image Docker et on la publie | GitHub Registry |
| **5. Déploiement de test** | On lance tout et on simule des attaques : est-ce que ça marche ? | Docker Compose |

Ruff et pytest sont lancés avec **uv**, un outil qui installe et lance les programmes Python en une commande.

Tout est dans un seul fichier : [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

Le paquet publié : `ghcr.io/samy-bekhti/openera-ids`

## Comment l'IDS reconnaît une attaque

Chaque paquet réseau porte des étiquettes, les « flags ». L'IDS les lit :

| Ce qu'il voit | Ce que ça veut dire |
|---|---|
| Un paquet avec des étiquettes qui ne vont jamais ensemble | **Scan XMAS** : quelqu'un cherche une porte ouverte |
| Un paquet sans aucune étiquette | **Scan NULL** : même but, autre technique |
| Plus de 20 demandes de connexion en 5 secondes | **SYN flood** : quelqu'un essaie de saturer le serveur |

## Où se trouve quoi ?

```
compose.yaml       lance tout le projet
vm-cryptpad/       CryptPad, Nginx et l'IDS (dossier ids/)
vm-supervision/    Prometheus et Grafana
scripts/           sauvegarde et certificat HTTPS
demo/              page de contrôle et fausses attaques
tests/             tests de l'IDS
sonar.sh           analyse de qualité avec SonarQube
docs/              installation sur deux serveurs, et liste des problèmes corrigés
```

## Ce qu'on retient

- **Pas de conteneur en root.** SonarQube l'a signalé : les programmes n'ont maintenant que les droits nécessaires.
- **Trop d'alertes tue l'alerte.** L'IDS prévenait à chaque connexion normale. Il y a maintenant un seuil : 20 en 5 secondes.
- **Tester pour de vrai.** Plusieurs erreurs ne se voyaient qu'en lançant le projet ([la liste](docs/AUDIT.md)).

## L'équipe

Samy Bekhti (sécurité), Erwan Hammache (DevOps), Jonadab Tokplen (infrastructure et réseau), Paul Rouquette (Scrum Master), Alexandre Héry (développement).

Ce dépôt contient ma partie. Les machines virtuelles et le pare-feu (Terraform, Packer, Vagrant, pfSense) ont été faits par d'autres membres de l'équipe et ne sont pas ici.
