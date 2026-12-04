"""
Génération du dataset — Electro 27
Produit un CSV de mesures (mêmes champs que le flux MQTT) avec un label
"is_anomaly" (1 = anomalie) pour entraîner et évaluer le modèle.

Usage:
    python ia/generate_dataset.py --n 3000 --out ia/dataset_energy.csv
"""

import argparse
import math
import random
from datetime import datetime, timedelta, timezone

import pandas as pd

NODES = {"chambre-1": 450.0, "chambre-2": 620.0, "labo": 900.0}
PROB_ANOMALIE = 0.08


def generer(n: int, seed: int = 27) -> pd.DataFrame:
    random.seed(seed)
    lignes = []
    t0 = datetime.now(timezone.utc) - timedelta(hours=24)
    pas = 86400 / n

    for i in range(n):
        node = random.choice(list(NODES))
        t = i * pas
        base = NODES[node] * (1.0 + 0.18 * math.sin(2 * math.pi * t / 86400.0))
        puissance = base + random.gauss(0, base * 0.04)
        anomalie = 0

        if random.random() < PROB_ANOMALIE:
            anomalie = 1
            if random.random() < 0.6:
                puissance *= random.uniform(2.2, 3.5)   # surcharge
            else:
                puissance *= random.uniform(0.0, 0.1)   # coupure

        tension = 230.0 + random.gauss(0, 2.5)
        courant = max(puissance / tension, 0.0)
        temperature = 22.0 + 0.01 * puissance + random.gauss(0, 0.6)

        lignes.append({
            "node_id": node,
            "ts": (t0 + timedelta(seconds=t)).isoformat(),
            "voltage": round(tension, 2),
            "current": round(courant, 3),
            "power": round(puissance, 2),
            "temperature": round(temperature, 2),
            "is_anomaly": anomalie,
        })

    return pd.DataFrame(lignes)


def main() -> None:
    parser = argparse.ArgumentParser(description="Générateur de dataset Electro 27")
    parser.add_argument("--n", type=int, default=3000, help="nombre de mesures")
    parser.add_argument("--out", default="ia/dataset_energy.csv")
    parser.add_argument("--seed", type=int, default=27)
    args = parser.parse_args()

    df = generer(args.n, args.seed)
    df.to_csv(args.out, index=False)
    print(f"[ia] {len(df)} mesures écrites dans {args.out}")
    print(f"[ia] anomalies : {int(df['is_anomaly'].sum())} "
          f"({df['is_anomaly'].mean():.1%})")


if __name__ == "__main__":
    main()
