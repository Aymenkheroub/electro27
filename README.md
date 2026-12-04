# Electro 27 — Détection d'anomalies énergétiques AIoT (Edge–Fog–Cloud)

Prototype de bout en bout : des nœuds **Edge** simulés publient leurs mesures sur
**MQTT**, une passerelle **Fog** les analyse (score z sur fenêtre glissante) et les
stocke dans **PostgreSQL**, **Grafana** les affiche en temps réel, et un modèle
**Isolation Forest** (partie Cloud/IA) détecte les anomalies sur un dataset.

## Architecture

```
edge/simulator.py ──MQTT──> mosquitto ──> fog/fog_gateway.py ──> PostgreSQL ──> Grafana
                                                │
                                                └──MQTT──> electro27/anomalies

ia/generate_dataset.py ──> ia/dataset_energy.csv ──> ia/isolation_forest.py
```

| Couche | Rôle | Techno |
|--------|------|--------|
| Edge | Acquisition / simulation des capteurs | Python |
| Fog | Détection locale + stockage | Python, MQTT, PostgreSQL |
| Cloud | Dashboard + modèle IA | Grafana, scikit-learn |

## Démarrage

### 1. Services (Docker)

```powershell
cd ~\electro27
docker compose up -d
docker compose ps
```

- Grafana : http://localhost:3000 (admin / admin)
- Mosquitto : `localhost:1883`
- PostgreSQL : `localhost:5432` (base `energy`, utilisateur `electro`)

### 2. Dépendances Python

```powershell
pip install -r requirements.txt
```

### 3. Lancer la chaîne temps réel

Ouvrir **deux terminaux** dans `C:\Users\DELL\electro27` :

```powershell
# Terminal 1 — passerelle Fog
python fog/fog_gateway.py

# Terminal 2 — nœuds Edge simulés
python edge/simulator.py
```

Puis ouvrir le dashboard **Electro 27 — Consommation & Anomalies** dans Grafana.

### 4. Partie IA (Cloud)

```powershell
python ia/generate_dataset.py --n 3000
python ia/isolation_forest.py
```

Le script affiche la matrice de confusion, le rapport de classification et le
temps d'inférence (utile pour comparer Edge / Fog / Cloud).

## Topics MQTT

| Topic | Contenu |
|-------|---------|
| `electro27/sensors` | mesures brutes `{node_id, ts, voltage, current, power, temperature}` |
| `electro27/anomalies` | mesures jugées anormales + `anomaly_score` |

## Structure

```
electro27/
├── docker-compose.yml
├── mosquitto.conf
├── requirements.txt
├── edge/simulator.py
├── fog/fog_gateway.py
├── ia/generate_dataset.py
├── ia/isolation_forest.py
├── grafana/
│   ├── provisioning/{datasources,dashboards}/
│   └── dashboards/electro27.json
└── docs/
```
