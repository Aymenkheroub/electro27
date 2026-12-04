"""
Détection d'anomalies avec Isolation Forest — Electro 27
Entraîne un modèle non supervisé sur le dataset généré, évalue la détection
par rapport aux labels, et mesure le temps d'inférence (comparaison Edge/Fog/Cloud).

Usage:
    python ia/isolation_forest.py --csv ia/dataset_energy.csv
"""

import argparse
import time

import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report, confusion_matrix

FEATURES = ["voltage", "current", "power", "temperature"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Isolation Forest — Electro 27")
    parser.add_argument("--csv", default="ia/dataset_energy.csv")
    parser.add_argument("--contamination", type=float, default=0.08,
                        help="proportion attendue d'anomalies (défaut: 0.08)")
    parser.add_argument("--out", default="ia/predictions.csv")
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    X = df[FEATURES]
    y = df["is_anomaly"]

    modele = IsolationForest(
        n_estimators=100,
        contamination=args.contamination,
        random_state=27,
    )

    debut = time.perf_counter()
    modele.fit(X)
    duree_entrainement = time.perf_counter() - debut

    debut = time.perf_counter()
    brut = modele.predict(X)          # 1 = normal, -1 = anomalie
    duree_inference = time.perf_counter() - debut
    y_pred = (brut == -1).astype(int)

    df["predicted_anomaly"] = y_pred
    df["anomaly_score"] = -modele.score_samples(X)   # plus grand = plus anormal
    df.to_csv(args.out, index=False)

    print(f"[ia] modèle entraîné sur {len(df)} mesures "
          f"en {duree_entrainement:.3f} s")
    print(f"[ia] inférence : {duree_inference:.3f} s "
          f"({duree_inference / len(df) * 1000:.3f} ms / mesure)")
    print("\nMatrice de confusion (0=normal, 1=anomalie) :")
    print(confusion_matrix(y, y_pred))
    print("\nRapport de classification :")
    print(classification_report(y, y_pred, digits=3))
    print(f"[ia] prédictions écrites dans {args.out}")


if __name__ == "__main__":
    main()
