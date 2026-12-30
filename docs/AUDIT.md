# Audit du projet (décembre 2026)

Relecture complète du dépôt, dix mois après la fin du projet : code, configurations, scripts et documentation.
Audit et corrections réalisés avec l'aide d'une IA (Claude).

## Problèmes graves, corrigés

| Problème | Conséquence | Correction |
|---|---|---|
| `backup_cryptpad.sh` arrêtait le conteneur `cryptpad`, mais Docker Compose le nommait `cryptpad-cryptpad-1`. Le script continuait malgré l'erreur. | Sauvegarde faite pendant que CryptPad écrivait, et message « SUCCESS » même en cas d'échec. | Nom corrigé, arrêt à la première erreur (`set -euo pipefail`), archive vérifiée, CryptPad toujours relancé. |
| L'IDS comptait **chaque** paquet SYN comme une attaque. | Toute connexion normale déclenchait une alerte. | Alerte seulement au-delà de 20 SYN en 5 secondes pour une même IP (réglable). |
| CryptPad régénère `customize/www/index.html` à chaque démarrage. | Le portail OPENERA était écrasé au redémarrage. | Le portail est servi directement par Nginx. |
| Nginx limitait les envois à 1 Mo (valeur par défaut), alors que CryptPad en accepte 150. | Import de fichiers impossible au-delà de 1 Mo. | `client_max_body_size 150m`. |
| CryptPad utilisait un seul domaine. | Son bac à sable, qui isole l'interface des clés de chiffrement, ne servait à rien. | Deuxième domaine `sandbox.openera.example.com`. |

## Problèmes moyens, corrigés

| Problème | Correction |
|---|---|
| Les compteurs de l'IDS n'existaient qu'après la première attaque : `increase()` la ratait. | Compteurs créés à 0 au démarrage. |
| Si l'écoute réseau s'arrêtait, l'IDS restait affiché comme actif. | Métrique `ids_sniffer_actif`, relance automatique et alerte `IDSAveugle`. |
| cAdvisor était surveillé par Prometheus mais jamais lancé. | Ajouté au `docker-compose.yml`. |
| Tableau de bord et alertes créés à la main, absents du dépôt. | Tableau Grafana et règles d'alerte versionnés, installés au démarrage. |
| Ports de CryptPad et de Prometheus ouverts sur tout le réseau, sans HTTPS ni mot de passe. | Limités à `127.0.0.1`. |
| `Access-Control-Allow-Origin: *` ajouté par Nginx, en double avec la règle plus stricte de CryptPad. | Supprimé. |
| Certificat sans `subjectAltName`, et pour un autre domaine que celui de Nginx. | Certificat valable pour les deux domaines. |
| Clé privée lisible par tous pendant sa création. | `umask 077`. |
| Images Docker en `latest` : le projet pouvait casser sans modification. | Versions fixées. |
| Règles de détection copiées dans deux scripts, avec des différences. | Un seul fichier, `detection.py`, avec 8 tests. |
| `sudo pip install` est refusé par Debian 12 et 13. | Paquets Debian (`apt`). |

## Reste à faire

- **Mettre CryptPad à jour.** La version utilisée (2025.6.0) date de juin 2025. À tester sur une copie des données.
- **Sauvegarder ailleurs.** Les archives sont sur la même VM que les données : si le disque meurt, tout est perdu.
- **Tester la restauration.** L'archive est vérifiée, mais aucune restauration complète n'est automatisée.
- **Limiter les ports 8000, 8080 et 9100** à l'adresse de la VM de supervision, avec le pare-feu.
- **Envoyer les alertes.** Dans le projet, Grafana les envoyait vers Slack. L'adresse du webhook est un secret :
  elle n'est pas dans le dépôt et doit être reconfigurée.

## Limites connues de l'IDS

- Il compte les SYN par IP : une attaque répartie sur beaucoup d'adresses passe sous le seuil.
- Il ne voit que l'IPv4 et ne lit pas le contenu chiffré.
- Il détecte mais ne bloque pas : c'est un IDS, pas un IPS. Bloquer serait le rôle du pare-feu ou de Fail2ban.
