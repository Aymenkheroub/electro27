"""
Passerelle Fog — Electro 27
Reçoit les mesures MQTT des nœuds Edge, applique une détection d'anomalie
simple (score z sur fenêtre glissante) et enregistre tout dans PostgreSQL.

Usage:
    python fog/fog_gateway.py
"""

import json
import os
import time
from collections import deque

import paho.mqtt.client as mqtt
import psycopg2

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC_SENSORS = "electro27/sensors"
TOPIC_ANOMALIES = "electro27/anomalies"

DB = {
    "host": os.getenv("PGHOST", "localhost"),
    "port": int(os.getenv("PGPORT", "5432")),
    "dbname": os.getenv("PGDATABASE", "energy"),
    "user": os.getenv("PGUSER", "electro"),
    "password": os.getenv("PGPASSWORD", "electro27"),
}

FENETRE = 30        # nombre de mesures gardées par nœud
SEUIL_Z = 3.0       # au-delà => anomalie
SEUIL_MIN = 5       # mesures nécessaires avant de juger

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS measurements (
    id            BIGSERIAL PRIMARY KEY,
    node_id       TEXT        NOT NULL,
    ts            TIMESTAMPTZ NOT NULL,
    voltage       DOUBLE PRECISION,
    current       DOUBLE PRECISION,
    power         DOUBLE PRECISION,
    temperature   DOUBLE PRECISION,
    is_anomaly    BOOLEAN     NOT NULL DEFAULT FALSE,
    anomaly_score DOUBLE PRECISION,
    UNIQUE (node_id, ts)
);
CREATE INDEX IF NOT EXISTS idx_measurements_ts ON measurements (ts);
CREATE INDEX IF NOT EXISTS idx_measurements_anomaly ON measurements (is_anomaly);
"""

historique: dict[str, deque] = {}


def connecter_db(max_essais: int = 20) -> psycopg2.extensions.connection:
    for essai in range(1, max_essais + 1):
        try:
            conn = psycopg2.connect(**DB)
            conn.autocommit = True
            return conn
        except psycopg2.OperationalError as exc:
            print(f"[fog] PostgreSQL indisponible ({essai}/{max_essais}): {exc}")
            time.sleep(2)
    raise SystemExit("[fog] impossible de joindre PostgreSQL")


def score_z(node: str, puissance: float) -> float:
    """Score z de la mesure par rapport à la fenêtre glissante du nœud."""
    hist = historique.setdefault(node, deque(maxlen=FENETRE))
    if len(hist) >= SEUIL_MIN:
        moyenne = sum(hist) / len(hist)
        variance = sum((x - moyenne) ** 2 for x in hist) / len(hist)
        ecart = max(variance ** 0.5, 1e-6)
        z = abs(puissance - moyenne) / ecart
    else:
        z = 0.0
    hist.append(puissance)
    return z


def sur_message(client, userdata, msg) -> None:
    conn = userdata["conn"]
    try:
        m = json.loads(msg.payload.decode())
    except (ValueError, UnicodeDecodeError):
        return

    z = score_z(m["node_id"], float(m["power"]))
    anomalie = z > SEUIL_Z

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO measurements
                (node_id, ts, voltage, current, power, temperature, is_anomaly, anomaly_score)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (node_id, ts) DO NOTHING
            """,
            (m["node_id"], m["ts"], m["voltage"], m["current"],
             m["power"], m["temperature"], anomalie, round(z, 3)),
        )

    if anomalie:
        alerte = {**m, "anomaly_score": round(z, 3)}
        client.publish(TOPIC_ANOMALIES, json.dumps(alerte), qos=1)
        print(f"[fog] ANOMALIE {m['node_id']} power={m['power']} z={z:.2f}")


def main() -> None:
    conn = connecter_db()
    with conn.cursor() as cur:
        cur.execute(CREATE_TABLE)
    print("[fog] table measurements prête")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id="fog-gateway", userdata={"conn": conn})
    client.on_message = sur_message
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.subscribe(TOPIC_SENSORS, qos=1)
    print(f"[fog] abonné à {TOPIC_SENSORS}")

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n[fog] arrêt de la passerelle")
    finally:
        client.disconnect()
        conn.close()


if __name__ == "__main__":
    main()
