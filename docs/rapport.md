# Rapport de projet — Détection d'anomalies énergétiques AIoT (Edge–Fog–Cloud)

**Équipe :** Electro — Groupe 27
**Date :** 4 décembre 2026
**Échéance :** J2 — 6 décembre 2026

---

## 1. Introduction

La consommation électrique des bâtiments (salles, laboratoires, chambres) varie en
permanence. Certaines variations sont normales (cycle jour/nuit), d'autres révèlent
un incident : surcharge d'un circuit, appareil défectueux, coupure, gaspillage.
Détecter ces **anomalies énergétiques** rapidement permet d'éviter les pannes, de
réduire la facture et d'améliorer la sécurité.

Le projet consiste à concevoir et réaliser un **prototype AIoT** (Artificial
Intelligence of Things) capable de :

1. collecter des mesures électriques en temps réel (tension, courant, puissance,
   température) ;
2. les transmettre et les analyser à proximité des capteurs (**Fog computing**) ;
3. les stocker et les visualiser dans le cloud ;
4. détecter automatiquement les comportements anormaux à l'aide d'un modèle
   d'apprentissage automatique.

L'architecture retenue est celle des trois couches **Edge – Fog – Cloud**, qui
répartit le traitement selon la latence, la bande passante et la puissance de calcul.

---

## 2. Problématique et objectifs

### 2.1 Problématique

> Comment détecter en temps quasi réel une anomalie de consommation électrique,
> tout en limitant les données envoyées vers le cloud et en garantissant une
> réaction rapide sur site ?

### 2.2 Objectifs

| Objectif | Indicateur de réussite |
|---|---|
| Acquisition des mesures | Flux continu de mesures publiées toutes les secondes |
| Transmission fiable | Messages reçus sans perte par la passerelle |
| Détection locale (Fog) | Alerte générée en moins d'une seconde |
| Stockage historique | Toutes les mesures conservées en base |
| Visualisation | Tableau de bord actualisé automatiquement |
| Détection intelligente | Précision > 90 % sur un jeu de données étiqueté |
| Reproductibilité | Démarrage complet en quelques commandes |

---

## 3. Architecture proposée

### 3.1 Vue d'ensemble

```
┌──────────────┐   MQTT    ┌────────────┐            ┌──────────────┐
│  Couche Edge │──────────▶│  Mosquitto │───────────▶│  Couche Fog  │
│  (capteurs   │  publish  │  (broker)  │  subscribe │  (passerelle)│
│   simulés)   │           └────────────┘            └──────┬───────┘
└──────────────┘                                            │ SQL
                                                            ▼
                                                    ┌──────────────┐
                                                    │  PostgreSQL  │
                                                    └──────┬───────┘
                                                           │ requêtes
                                                           ▼
┌───────────────────────────┐                       ┌──────────────┐
│  Couche Cloud / IA        │                       │   Grafana    │
│  Dataset → Isolation      │                       │ (dashboards) │
│  Forest → évaluation      │                       └──────────────┘
└───────────────────────────┘
```

### 3.2 Rôle des couches

| Couche | Rôle | Où le traitement a lieu |
|---|---|---|
| **Edge** | Acquisition et pré-traitement des mesures | Au plus près du capteur |
| **Fog** | Détection locale rapide, filtrage, stockage | Passerelle intermédiaire |
| **Cloud** | Historisation longue durée, tableaux de bord, modèles IA lourds | Serveur distant |

Le choix de traiter l'anomalie **dans le Fog** répond à deux contraintes :
la **latence** (réaction immédiate, sans attendre le cloud) et le **volume**
(on n'envoie vers le cloud que l'historique nécessaire).

---

## 4. Technologies et outils

| Domaine | Technologie | Version | Justification |
|---|---|---|---|
| Langage | Python | 3.12.10 | Écosystème IA et IoT |
| Messagerie | Eclipse Mosquitto (MQTT) | 2.x | Léger, standard de l'IoT, mode publish/subscribe |
| Base de données | PostgreSQL | 16 | Relationnel, robuste, types temporels natifs |
| Visualisation | Grafana | 13.3.2 | Tableaux de bord temps réel, connecteur PostgreSQL natif |
| IA | scikit-learn (Isolation Forest) | 1.9.1 | Détection non supervisée, rapide, adaptée aux séries de mesures |
| Conteneurisation | Docker / Docker Compose | 29.10.1 | Déploiement reproductible en une commande |
| Gestion de version | Git / GitHub | 2.56.1 | Travail collaboratif et traçabilité |

---

## 5. Réalisation

### 5.1 Couche Edge — simulation des capteurs (`edge/simulator.py`)

Trois nœuds sont simulés : `chambre-1` (450 W), `chambre-2` (620 W) et `labo`
(900 W). Chaque seconde, le script génère une mesure :

```json
{
  "node_id": "labo",
  "ts": "2026-12-04T19:10:08Z",
  "voltage": 230.1,
  "current": 4.29,
  "power": 987.0,
  "temperature": 31.8
}
```

Le profil de consommation suit un cycle sinusoïdal de 24 h (jour/nuit) auquel
s'ajoute un bruit gaussien. Pour rendre la démonstration réaliste, **3 % des
mesures sont volontairement anormales** :

- **surcharge** : puissance multipliée par 2,2 à 3,5 ;
- **coupure** : puissance réduite à moins de 10 % de la valeur normale.

La mesure est publiée sur le topic MQTT `electro27/sensors` en QoS 1.

### 5.2 Transport — MQTT (`mosquitto.conf`)

Le broker Mosquitto écoute sur le port 1883. Le mode publish/subscribe découple
totalement les capteurs de la passerelle : on peut ajouter ou retirer un nœud
sans modifier le reste du système.

### 5.3 Couche Fog — passerelle (`fog/fog_gateway.py`)

La passerelle assure trois fonctions :

1. **Écoute** du topic `electro27/sensors`.
2. **Détection locale** par *score z* sur une fenêtre glissante de 30 mesures par
   nœud :

   ```
   z = |x − μ| / σ        (μ et σ calculés sur les 30 dernières mesures)
   ```

   Si `z > 3`, la mesure est marquée comme anomalie.
3. **Persistance** dans PostgreSQL et **publication** de l'alerte sur
   `electro27/anomalies`.

Ce choix est volontairement simple : il est calculable en quelques microsecondes,
donc compatible avec un vrai équipement Fog à faible puissance. Le modèle IA plus
lourd reste dans le cloud.

### 5.4 Stockage — PostgreSQL

La table `measurements` conserve l'historique complet :

| Colonne | Type | Rôle |
|---|---|---|
| `id` | BIGSERIAL | Clé primaire |
| `node_id` | TEXT | Identifiant du nœud |
| `ts` | TIMESTAMPTZ | Horodatage de la mesure |
| `voltage` | DOUBLE | Tension (V) |
| `current` | DOUBLE | Courant (A) |
| `power` | DOUBLE | Puissance (W) |
| `temperature` | DOUBLE | Température (°C) |
| `is_anomaly` | BOOLEAN | Verdict de la passerelle |
| `anomaly_score` | DOUBLE | Score z associé |

Une contrainte `UNIQUE (node_id, ts)` empêche les doublons, et des index sur
`ts` et `is_anomaly` accélèrent les requêtes du tableau de bord.

### 5.5 Visualisation — Grafana

Le tableau de bord **« Electro 27 — Consommation & Anomalies »** est fourni
automatiquement par provisioning (aucune configuration manuelle). Il contient :

1. **Série temporelle** : puissance moyenne par nœud, agrégée sur 10 s ;
2. **Indicateur** : nombre d'anomalies sur la période ;
3. **Tableau** : liste des dernières anomalies avec puissance et score z.

L'actualisation est automatique toutes les 5 secondes.

### 5.6 Couche Cloud / IA (`ia/`)

Deux scripts composent la partie intelligence :

- **`generate_dataset.py`** produit un jeu de 3 000 mesures étiquetées
  (`is_anomaly = 0/1`), avec 8 % d'anomalies injectées.
- **`isolation_forest.py`** entraîne un modèle **Isolation Forest** sur les quatre
  variables `voltage`, `current`, `power`, `temperature`, puis compare ses
  prédictions aux étiquettes réelles.

L'Isolation Forest a été choisi car il est **non supervisé** : dans un vrai
bâtiment, on ne dispose pas d'un historique d'anomalies étiquetées. Il isole les
points atypiques à l'aide d'arbres aléatoires, sans hypothèse sur la distribution
des données.

---

## 6. Résultats

### 6.1 Flux temps réel

Lors des tests, **318 mesures** ont été reçues et stockées, dont **14 anomalies**
détectées par la passerelle Fog. Le tableau de bord se met à jour en continu et
affiche correctement les trois nœuds.

Exemples d'anomalies détectées :

| Nœud | Puissance (W) | Score z | Interprétation |
|---|---|---|---|
| labo | 2 361 | 47,5 | Surcharge |
| chambre-2 | 1 883 | 43,2 | Surcharge |
| chambre-1 | 19,2 | 21,6 | Coupure |
| labo | 50,7 | 27,1 | Coupure |

### 6.2 Détection par score z

La détection locale réagit en **moins d'une seconde** après réception du message.
Elle est toutefois sensible aux premiers échantillons (fenêtre encore incomplète),
ce qui produit quelques faux positifs en début de flux.

### 6.3 Modèle Isolation Forest

Jeu de test : 3 000 mesures, 245 anomalies réelles (8,2 %).

| Métrique | Valeur |
|---|---|
| Exactitude (accuracy) | **98,7 %** |
| Précision | **92,9 %** |
| Rappel (recall) | **91,0 %** |
| F1-score | **92,0 %** |
| Temps d'entraînement | 1,29 s |
| Temps d'inférence | 0,064 s pour 3 000 mesures (**0,021 ms/mesure**) |

Matrice de confusion :

|  | Prédit normal | Prédit anomalie |
|---|---|---|
| **Réel normal** | 2 738 | 17 |
| **Réel anomalie** | 22 | 223 |

Le temps d'inférence très faible (21 microsecondes par mesure) montre que le
modèle pourrait lui aussi être embarqué au niveau **Edge/Fog**, ce qui ouvre la
voie à une détection entièrement locale.

---

## 7. Discussion et limites

| Limite | Explication | Impact |
|---|---|---|
| Capteurs simulés | Les mesures sont générées par Python, non par des ESP32 réels | Le comportement électrique est réaliste mais non mesuré physiquement |
| Broker sans authentification | `allow_anonymous true` | Acceptable pour un prototype, à sécuriser en production |
| Détection Fog simple | Score z uniquement | Sensible aux faux positifs, ne capture pas les motifs temporels complexes |
| Cloud local | PostgreSQL et Grafana sur la même machine | Pas de haute disponibilité ni de scalabilité |
| Pas de tests automatisés | Validation manuelle | Risque de régression lors des évolutions |

---

## 8. Perspectives

1. **Matériel réel** : remplacer la simulation par des ESP32 (Wokwi ou physique)
   publiant les mêmes messages MQTT.
2. **Modèles avancés** : Autoencoder ou LSTM pour détecter des anomalies
   temporelles, et comparer les performances avec l'Isolation Forest.
3. **Sécurité** : authentification MQTT (mot de passe + ACL), TLS, comptes
   Grafana en lecture seule.
4. **Industrialisation** : conteneuriser les scripts Python (Dockerfile), ajouter
   des tests unitaires et une intégration continue.
5. **Alerting** : notifications (e-mail, Telegram) lorsqu'une anomalie critique
   est détectée.

---

## 9. Conclusion

Le prototype réalisé couvre l'ensemble de la chaîne **Edge → Fog → Cloud** :
acquisition des mesures, transport MQTT, détection locale, stockage relationnel,
visualisation temps réel et détection intelligente par apprentissage automatique.
Les objectifs fixés sont atteints : le flux fonctionne de bout en bout et le
modèle atteint **98,7 % d'exactitude** avec un temps d'inférence négligeable.

Les limites identifiées (capteurs simulés, sécurité, détection simple) sont
assumées et documentées ; elles constituent la feuille de route des prochaines
itérations.

---

## Annexe A — Structure du projet

```
electro27/
├── docker-compose.yml          # Mosquitto + PostgreSQL + Grafana
├── mosquitto.conf              # Configuration du broker MQTT
├── requirements.txt            # Dépendances Python
├── README.md                   # Guide de démarrage
├── edge/
│   └── simulator.py            # Nœuds Edge simulés
├── fog/
│   └── fog_gateway.py          # Passerelle Fog (détection + stockage)
├── ia/
│   ├── generate_dataset.py     # Génération du jeu de données
│   └── isolation_forest.py     # Entraînement et évaluation
├── grafana/
│   ├── provisioning/           # Datasource + dashboards automatiques
│   └── dashboards/electro27.json
└── docs/
    └── rapport.md              # Ce rapport
```

## Annexe B — Guide de démarrage

```powershell
# 1. Services
cd ~\electro27
docker compose up -d

# 2. Dépendances Python
pip install -r requirements.txt

# 3. Chaîne temps réel (deux terminaux)
python fog/fog_gateway.py     # terminal 1
python edge/simulator.py      # terminal 2

# 4. Tableau de bord
#    http://localhost:3000/d/electro27-energy

# 5. Partie IA
python ia/generate_dataset.py --n 3000
python ia/isolation_forest.py
```
