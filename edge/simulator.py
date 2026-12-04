"""
Nœud Edge simulé — Electro 27
Génère des mesures de consommation électrique (tension, courant, puissance,
température) et les publie sur le broker MQTT.

Usage:
    python edge/simulator.py                 # 3 nœuds, 1 mesure / seconde
    python edge/simulator.py --interval 0.5  # plus rapide
"""

import argparse
import json
import math
import random
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

BROKER = "localhost"
PORT = 1883
TOPIC = "electro27/sensors"

# Puissance de base (W) par nœud simulé
NODES = {
    "chambre-1": 450.0,
    "chambre-2": 620.0,
    "labo": 900.0,
}

PROB_ANOMALIE = 0.03  # 3 % des mesures sont anormales


def profil_journalier(t: float) -> float:
    """Facteur sinusoïdal qui simule le cycle jour/nuit (période 24 h)."""
    return 1.0 + 0.18 * math.sin(2 * math.pi * t / 86400.0)


def generer_mesure(node: str, t: float) -> dict:
    base = NODES[node] * profil_journalier(t)
    puissance = base + random.gauss(0, base * 0.04)

    # Injection d'anomalies : pic de consommation ou coupure brutale
    if random.random() < PROB_ANOMALIE:
        if random.random() < 0.6:
            puissance *= random.uniform(2.2, 3.5)   # surcharge
        else:
            puissance *= random.uniform(0.0, 0.1)   # coupure / chute

    tension = 230.0 + random.gauss(0, 2.5)
    courant = max(puissance / tension, 0.0)
    temperature = 22.0 + 0.01 * puissance + random.gauss(0, 0.6)

    return {
        "node_id": node,
        "ts": datetime.now(timezone.utc).isoformat(),
        "voltage": round(tension, 2),
        "current": round(courant, 3),
        "power": round(puissance, 2),
        "temperature": round(temperature, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulateur de capteurs Electro 27")
    parser.add_argument("--interval", type=float, default=1.0,
                        help="secondes entre deux mesures (défaut: 1.0)")
    parser.add_argument("--broker", default=BROKER)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--duration", type=float, default=0,
                        help="durée en secondes (0 = illimité)")
    args = parser.parse_args()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="edge-simulator")
    client.connect(args.broker, args.port, keepalive=60)
    client.loop_start()
    print(f"[edge] connecté à {args.broker}:{args.port}, publication sur {TOPIC}")

    debut = time.time()
    try:
        while True:
            for node in NODES:
                mesure = generer_mesure(node, time.time() - debut)
                client.publish(TOPIC, json.dumps(mesure), qos=1)
                print(f"[edge] {mesure['node_id']:>10}  {mesure['power']:8.2f} W")
            time.sleep(args.interval)
            if args.duration and time.time() - debut >= args.duration:
                print(f"[edge] durée de {args.duration:g} s atteinte, arrêt")
                break
    except KeyboardInterrupt:
        print("\n[edge] arrêt du simulateur")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
