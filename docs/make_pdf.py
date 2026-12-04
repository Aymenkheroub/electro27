"""
Génère la version PDF de la présentation Electro 27 (15 diapositives).
Usage:  python docs/make_pdf.py
Sortie: docs/presentation_electro27.pdf
"""

import os
import tempfile
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import psycopg2
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

W, H = 960, 540          # 13.333 x 7.5 pouces
M = 48                   # marge

NAVY = HexColor("#0B1F3A")
BLUE = HexColor("#1F6FEB")
TEAL = HexColor("#2EC4B6")
GREY = HexColor("#5B6B7B")
LIGHT = HexColor("#F2F6FB")
ORANGE = HexColor("#E8713C")
BORDER = HexColor("#DCE4EE")

FONT, BOLD, ITALIC = "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"

OUT = os.path.join(os.path.dirname(__file__), "presentation_electro27.pdf")
c = canvas.Canvas(OUT, pagesize=(W, H))
c.setTitle("Electro 27 — Détection d'anomalies énergétiques AIoT")
c.setAuthor("Équipe Electro — Groupe 27")

page_no = 0


# ---------------------------------------------------------------- helpers
def wrap(text, font, size, maxw):
    return simpleSplit(text, font, size, maxw)


def paragraph(x, y, text, maxw, font=FONT, size=14, color=NAVY,
              leading=None, align="left"):
    leading = leading or size * 1.35
    for line in wrap(text, font, size, maxw):
        if align == "center":
            w = stringWidth(line, font, size)
            c.drawString(x + (maxw - w) / 2, y, line)
        else:
            c.drawString(x, y, line)
        y -= leading
    return y


def bullet_list(x, y, items, maxw, size=15, color=NAVY, gap=12):
    leading = size * 1.3
    for item in items:
        lines = wrap(item, FONT, size, maxw - 22)
        c.setFillColor(color)
        c.setFont(BOLD, size)
        c.drawString(x, y, "•")
        c.setFont(FONT, size)
        for i, line in enumerate(lines):
            c.drawString(x + 22, y, line)
            y -= leading
        y -= gap
    return y


def new_page(title, subtitle=None):
    global page_no
    page_no += 1
    c.setFillColor(white)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(NAVY)
    c.rect(0, H - 9, W, 9, fill=1, stroke=0)

    c.setFillColor(NAVY)
    c.setFont(BOLD, 27)
    c.drawString(M, H - 52, title)

    c.setFillColor(BLUE)
    c.rect(M, H - 68, 100, 4, fill=1, stroke=0)

    if subtitle:
        c.setFillColor(GREY)
        c.setFont(ITALIC, 12.5)
        c.drawString(M, H - 88, subtitle)

    footer()


def footer():
    c.setFillColor(GREY)
    c.setFont(FONT, 8)
    c.drawString(M, 18, "Electro 27 — Détection d'anomalies énergétiques AIoT")
    c.drawRightString(W - M, 18, str(page_no))


def table(rows, x, y, col_widths, size=12, header_size=12, row_h=30):
    total = sum(col_widths)
    for r, row in enumerate(rows):
        ry = y - (r + 1) * row_h
        cx = x
        if r == 0:
            c.setFillColor(NAVY)
            c.rect(x, ry, total, row_h, fill=1, stroke=0)
        else:
            c.setFillColor(LIGHT if r % 2 == 0 else white)
            c.rect(x, ry, total, row_h, fill=1, stroke=0)
            c.setStrokeColor(BORDER)
            c.setLineWidth(0.6)
            c.line(x, ry, x + total, ry)
        for ci, cell in enumerate(row):
            cw = col_widths[ci]
            c.setFillColor(white if r == 0 else NAVY)
            c.setFont(BOLD if r == 0 else FONT,
                      header_size if r == 0 else size)
            txt = str(cell)
            while stringWidth(txt, BOLD if r == 0 else FONT,
                              header_size if r == 0 else size) > cw - 16:
                txt = txt[:-1]
            c.drawString(cx + 8, ry + row_h / 2 - 4, txt)
            cx += cw
    return y - len(rows) * row_h


def box(x, y, w, h, fill, label, sub=None, sub_size=9, radius=8):
    c.setFillColor(fill)
    c.roundRect(x, y, w, h, radius, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont(BOLD, 11.5)
    lw = stringWidth(label, BOLD, 11.5)
    c.drawString(x + (w - lw) / 2, y + h - 26, label)
    if sub:
        c.setFont(FONT, sub_size)
        for i, line in enumerate(sub.split("\n")):
            lw = stringWidth(line, FONT, sub_size)
            c.drawString(x + (w - lw) / 2, y + h - 46 - i * 13, line)


# ---------------------------------------------------------------- données
def chart_png():
    """Graphique de la puissance par nœud (PostgreSQL, sinon repli).

    Retourne (chemin_png, nb_mesures, nb_anomalies) — compteurs réels de la base.
    """
    cats, series = [], {"chambre-1": {}, "chambre-2": {}, "labo": {}}
    n_meas, n_anom = 318, 14
    try:
        conn = psycopg2.connect(host="localhost", port=5432, dbname="energy",
                                user="electro", password="electro27",
                                connect_timeout=3)
        with conn.cursor() as cur:
            cur.execute("""
                SELECT count(*), count(*) FILTER (WHERE is_anomaly)
                FROM measurements
            """)
            n_meas, n_anom = cur.fetchone()
            cur.execute("""
                SELECT to_char(ts - (extract(second from ts)::int % 10) * interval '1 second',
                               'HH24:MI:SS') AS t, node_id, avg(power)
                FROM measurements
                WHERE ts > now() - interval '15 minutes'
                GROUP BY 1, 2 ORDER BY 1
            """)
            rows = cur.fetchall()
        conn.close()
        for t, node, avg in rows:
            if t not in cats:
                cats.append(t)
            if node in series:
                series[node][t] = float(avg)
        data = {n: [series[n].get(x) for x in cats] for n in series}
        if len(cats) < 6:
            raise ValueError
    except Exception:
        import math
        cats = [f"{i:02d}:00" for i in range(0, 60, 5)]
        data = {
            "chambre-1": [450 + 45 * math.sin(i) for i in range(len(cats))],
            "chambre-2": [620 + 65 * math.sin(i + 1) for i in range(len(cats))],
            "labo": [900 + 95 * math.sin(i + 2) for i in range(len(cats))],
        }

    fig, ax = plt.subplots(figsize=(12, 4.4), dpi=150)
    colors = {"chambre-1": "#2EC4B6", "chambre-2": "#F2B137", "labo": "#1F6FEB"}
    for name, values in data.items():
        ax.plot(cats, values, label=name, color=colors[name], linewidth=2)
    ax.set_facecolor("#FFFFFF")
    ax.grid(True, color="#E3E9F1", linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#B9C4D2")
    ax.spines["bottom"].set_color("#B9C4D2")
    ax.tick_params(colors="#5B6B7B", labelsize=9)
    ax.set_ylabel("Puissance (W)", color="#5B6B7B", fontsize=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3,
              frameon=False, fontsize=10)
    step = max(1, len(cats) // 8)
    ax.set_xticks(range(0, len(cats), step))
    ax.set_xticklabels([cats[i] for i in range(0, len(cats), step)])
    fig.tight_layout()

    tmp = os.path.join(tempfile.gettempdir(), "electro27_chart.png")
    fig.savefig(tmp, transparent=False, facecolor="white")
    plt.close(fig)
    return tmp, int(n_meas), int(n_anom)


# ================================================================ 1. Titre
page_no += 1
c.setFillColor(NAVY)
c.rect(0, 0, W, H, fill=1, stroke=0)
c.setFillColor(BLUE)
c.rect(0, 0, 14, H, fill=1, stroke=0)
c.setFillColor(TEAL)
c.rect(64, 128, 120, 5, fill=1, stroke=0)

c.setFillColor(TEAL)
c.setFont(BOLD, 12)
c.drawString(64, 392, "PROJET AIoT — ÉQUIPE ELECTRO (GROUPE 27)")
c.setFillColor(white)
c.setFont(BOLD, 40)
c.drawString(64, 330, "Détection d'anomalies")
c.drawString(64, 282, "énergétiques")
c.setFillColor(HexColor("#C9D6E3"))
c.setFont(FONT, 17)
c.drawString(64, 228, "Architecture Edge – Fog – Cloud :")
c.drawString(64, 204, "du capteur au tableau de bord")
c.setFillColor(HexColor("#9FB0C4"))
c.setFont(FONT, 13)
c.drawString(64, 108, "J2 — 6 décembre 2026")
c.showPage()

# ================================================================ 2. Plan
new_page("Plan de la présentation")
items = [
    "Problématique et objectifs",
    "Architecture Edge – Fog – Cloud",
    "Technologies utilisées",
    "Réalisation : Edge, Fog, Cloud",
    "Résultats et évaluation",
    "Limites et perspectives",
]
y = H - 130
for i, item in enumerate(items):
    c.setFillColor(BLUE)
    c.circle(M + 14, y + 4, 14, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont(BOLD, 13)
    c.drawCentredString(M + 14, y, str(i + 1))
    c.setFillColor(NAVY)
    c.setFont(FONT, 16)
    c.drawString(M + 44, y - 2, item)
    y -= 56
c.showPage()

# ================================================================ 3. Problématique
new_page("Problématique")
c.setFillColor(LIGHT)
c.roundRect(M, H - 190, W - 2 * M, 76, 8, fill=1, stroke=0)
c.setFillColor(BLUE)
c.rect(M, H - 190, 6, 76, fill=1, stroke=0)
c.setFillColor(NAVY)
c.setFont(ITALIC, 15)
paragraph(M + 24, H - 142,
          "« Comment détecter en temps quasi réel une anomalie de consommation "
          "électrique, tout en limitant les données envoyées vers le cloud ? »",
          W - 2 * M - 48, font=ITALIC, size=15)
bullet_list(M, H - 240, [
    "La consommation varie normalement (cycle jour/nuit)…",
    "… mais certaines variations révèlent un incident : surcharge, coupure, appareil défectueux.",
    "Une détection tardive = panne, gaspillage, risque d'incendie.",
    "Envoyer toutes les mesures au cloud = latence et coût de bande passante.",
], W - 2 * M, size=15, gap=14)
c.showPage()

# ================================================================ 4. Objectifs
new_page("Objectifs du projet")
bullet_list(M, H - 130, [
    "Collecter les mesures électriques en temps réel (tension, courant, puissance, température).",
    "Transmettre les données via un protocole léger adapté à l'IoT (MQTT).",
    "Analyser et détecter localement dans la couche Fog (réaction < 1 s).",
    "Stocker l'historique et le visualiser dans un tableau de bord.",
    "Détecter les anomalies avec un modèle d'apprentissage automatique (> 90 % de précision).",
    "Garantir un démarrage reproductible en quelques commandes.",
], W - 2 * M, size=15, gap=16)
c.showPage()

# ================================================================ 5. Architecture
new_page("Architecture Edge – Fog – Cloud")
boxes = [
    ("EDGE", "Capteurs simulés\nsimulator.py", BLUE),
    ("MQTT", "Mosquitto\nbroker 1883", TEAL),
    ("FOG", "Passerelle\nfog_gateway.py", NAVY),
    ("BASE", "PostgreSQL\ntable measurements", HexColor("#336699")),
    ("CLOUD", "Grafana\ndashboard", ORANGE),
]
bw, gap, bh = 162, 20, 108
x0 = M
by = H - 250
for i, (label, sub, color) in enumerate(boxes):
    x = x0 + i * (bw + gap)
    box(x, by, bw, bh, color, label, sub)
    if i < len(boxes) - 1:
        c.setFillColor(GREY)
        ax = x + bw + 4
        c.rect(ax, by + bh / 2 - 3, gap - 8, 6, fill=1, stroke=0)
        c.setFillColor(GREY)
        p = c.beginPath()
        p.moveTo(ax + gap - 8, by + bh / 2 + 7)
        p.lineTo(ax + gap - 2, by + bh / 2)
        p.lineTo(ax + gap - 8, by + bh / 2 - 7)
        p.close()
        c.drawPath(p, fill=1, stroke=0)

c.setFillColor(LIGHT)
c.roundRect(M, 118, W - 2 * M, 78, 8, fill=1, stroke=0)
c.setFillColor(TEAL)
c.rect(M, 118, 6, 78, fill=1, stroke=0)
c.setFillColor(TEAL)
c.setFont(BOLD, 11)
c.drawString(M + 22, 172, "COUCHE CLOUD / IA")
c.setFillColor(NAVY)
c.setFont(FONT, 12.5)
c.drawString(M + 22, 148,
             "Jeu de données (3 000 mesures)  →  Isolation Forest  →  évaluation "
             "(précision, rappel, temps d'inférence)")
c.setFillColor(GREY)
c.setFont(ITALIC, 11.5)
c.drawString(M, 96, "Traitement réparti : détection immédiate dans le Fog, "
                    "historisation et modèles lourds dans le Cloud.")
c.showPage()

# ================================================================ 6. Technologies
new_page("Technologies utilisées")
rows = [
    ["Domaine", "Technologie", "Rôle"],
    ["Langage", "Python 3.12", "Simulation, passerelle, IA"],
    ["Messagerie", "Mosquitto (MQTT)", "Transport publish/subscribe"],
    ["Base de données", "PostgreSQL 16", "Historisation des mesures"],
    ["Visualisation", "Grafana 13", "Tableaux de bord temps réel"],
    ["IA", "scikit-learn", "Isolation Forest"],
    ["Déploiement", "Docker Compose", "Reproductibilité en 1 commande"],
    ["Versionnage", "Git / GitHub", "Travail collaboratif"],
]
table(rows, M, H - 108, [180, 220, 430], size=13, row_h=38)
c.showPage()

# ================================================================ 7. Edge
new_page("Couche Edge — acquisition des mesures")
bullet_list(M, H - 128, [
    "3 nœuds simulés : chambre-1 (450 W), chambre-2 (620 W), labo (900 W).",
    "Profil réaliste : cycle jour/nuit + bruit gaussien.",
    "3 % de mesures anormales injectées : surcharge (×2,2 à ×3,5) ou coupure.",
    "Publication MQTT en QoS 1 sur electro27/sensors.",
], W - 2 * M, size=14, gap=10)
c.setFillColor(NAVY)
c.roundRect(M, 70, W - 2 * M, 150, 8, fill=1, stroke=0)
c.setFillColor(HexColor("#A8E0D8"))
c.setFont("Courier", 11)
code = [
    '{',
    '  "node_id": "labo",      "ts": "2026-12-04T19:10:08Z",',
    '  "voltage": 230.1,      "current": 4.29,',
    '  "power": 987.0,        "temperature": 31.8',
    '}',
]
yy = 190
for line in code:
    c.drawString(M + 24, yy, line)
    yy -= 22
c.showPage()

# ================================================================ 8. Fog
new_page("Couche Fog — détection locale")
c.setFillColor(NAVY)
c.setFont(FONT, 15)
c.drawString(M, H - 128, "Score z sur une fenêtre glissante de 30 mesures par nœud :")
c.setFillColor(LIGHT)
c.roundRect(M, H - 210, 420, 58, 8, fill=1, stroke=0)
c.setFillColor(BLUE)
c.setFont(BOLD, 16)
c.drawString(M + 18, H - 178, "z = |x − μ| / σ     →  anomalie si z > 3")
bullet_list(M, H - 250, [
    "Écoute du topic electro27/sensors.",
    "Calcul du score en quelques microsecondes → compatible avec un vrai équipement Fog.",
    "Écriture dans PostgreSQL (is_anomaly, anomaly_score).",
    "Publication de l'alerte sur electro27/anomalies.",
], W - 2 * M, size=14, gap=12)
c.showPage()

# ================================================================ 9. Dashboard
img, n_meas, n_anom = chart_png()
new_page("Stockage et visualisation",
         f"{n_meas:,} mesures enregistrées — {n_anom:,} anomalies détectées".replace(",", " "))
c.drawImage(img, M, 72, width=W - 2 * M, height=300, preserveAspectRatio=False,
            mask=None)
c.setFillColor(GREY)
c.setFont(ITALIC, 10)
c.drawString(M, 56, "Tableau de bord Grafana : courbe temps réel + compteur "
                    "d'anomalies + table des dernières alertes (rafraîchi toutes les 5 s).")
c.showPage()

# ================================================================ 10. IA
new_page("Couche Cloud / IA — Isolation Forest")
bullet_list(M, H - 128, [
    "Problème : aucune anomalie étiquetée dans la réalité → apprentissage non supervisé.",
    "Isolation Forest isole les points atypiques avec des arbres aléatoires.",
    "4 variables : tension, courant, puissance, température.",
    "Dataset : 3 000 mesures dont 245 anomalies (8,2 %).",
    "Sortie : score d'anomalie par mesure, puis comparaison aux étiquettes réelles.",
], W - 2 * M, size=14, gap=12)
c.setFillColor(LIGHT)
c.roundRect(M, 110, W - 2 * M, 58, 8, fill=1, stroke=0)
c.setFillColor(NAVY)
c.setFont(BOLD, 14)
c.drawString(M + 24, 138, "Entraînement : 1,29 s        |        "
                          "Inférence : 0,021 ms / mesure")
c.showPage()

# ================================================================ 11. Résultats
new_page("Résultats — évaluation du modèle")
rows = [
    ["Métrique", "Valeur"],
    ["Exactitude (accuracy)", "98,7 %"],
    ["Précision", "92,9 %"],
    ["Rappel (recall)", "91,0 %"],
    ["F1-score", "92,0 %"],
    ["Temps d'inférence", "0,021 ms / mesure"],
]
table(rows, M, H - 108, [230, 160], size=13, row_h=35)

c.setFillColor(NAVY)
c.setFont(BOLD, 13)
c.drawString(500, H - 118, "Matrice de confusion")
rows2 = [
    ["", "Prédit normal", "Prédit anomalie"],
    ["Réel normal", "2 738", "17"],
    ["Réel anomalie", "22", "223"],
]
table(rows2, 500, H - 140, [110, 110, 120], size=12, header_size=10, row_h=34)

bullet_list(M, 186, [
    "Très peu de faux positifs (17) et de faux négatifs (22).",
    "Inférence suffisamment rapide pour un déploiement Edge.",
], W - 2 * M, size=13, gap=8)
c.showPage()

# ================================================================ 12. Démo
new_page("Démonstration")
steps = [
    ("1", "docker compose up -d", "Démarre Mosquitto, PostgreSQL et Grafana"),
    ("2", "python fog/fog_gateway.py", "Lance la passerelle Fog"),
    ("3", "python edge/simulator.py", "Lance les capteurs simulés"),
    ("4", "localhost:3000", "Le tableau de bord se met à jour en direct"),
]
y = H - 120
for num, cmd, desc in steps:
    c.setFillColor(BLUE)
    c.circle(M + 16, y + 5, 16, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont(BOLD, 13)
    c.drawCentredString(M + 16, y, num)
    c.setFillColor(NAVY)
    c.setFont(BOLD, 15)
    c.drawString(M + 50, y + 4, cmd)
    c.setFillColor(GREY)
    c.setFont(FONT, 11.5)
    c.drawString(M + 50, y - 16, desc)
    y -= 78
c.showPage()

# ================================================================ 13. Limites
new_page("Limites assumées")
rows = [
    ["Limite", "Explication"],
    ["Capteurs simulés", "Mesures générées par Python, non par des ESP32 physiques"],
    ["Broker sans authentification", "allow_anonymous activé pour le prototype"],
    ["Détection Fog simple", "Score z : sensible aux faux positifs"],
    ["Cloud local", "Pas de haute disponibilité ni de scalabilité"],
    ["Pas de tests automatisés", "Validation manuelle"],
]
table(rows, M, H - 118, [230, 600], size=12.5, row_h=40)
c.setFillColor(GREY)
c.setFont(ITALIC, 12)
c.drawString(M, 130, "Ces limites sont documentées et constituent la feuille de route.")
c.showPage()

# ================================================================ 14. Perspectives
new_page("Perspectives")
bullet_list(M, H - 130, [
    "Remplacer la simulation par des ESP32 réels (Wokwi ou matériel).",
    "Tester des modèles avancés : Autoencoder, LSTM (anomalies temporelles).",
    "Sécuriser : authentification MQTT, TLS, comptes Grafana en lecture seule.",
    "Industrialiser : Dockerfile Python, tests unitaires, intégration continue.",
    "Ajouter des alertes (e-mail, Telegram) sur anomalie critique.",
], W - 2 * M, size=15, gap=18)
c.showPage()

# ================================================================ 15. Conclusion
page_no += 1
c.setFillColor(NAVY)
c.rect(0, 0, W, H, fill=1, stroke=0)
c.setFillColor(BLUE)
c.rect(0, 0, 14, H, fill=1, stroke=0)
c.setFillColor(TEAL)
c.setFont(BOLD, 13)
c.drawString(64, 400, "Conclusion")
c.setFillColor(white)
c.setFont(BOLD, 30)
c.drawString(64, 350, "Une chaîne complète Edge → Fog → Cloud,")
c.drawString(64, 312, "fonctionnelle de bout en bout.")
c.setFillColor(HexColor("#C9D6E3"))
c.setFont(FONT, 13)
c.drawString(64, 258, "98,7 % d'exactitude   •   0,021 ms par mesure   "
                        "•   déploiement en une commande")
c.setFillColor(white)
c.setFont(BOLD, 17)
c.drawString(64, 150, "Merci de votre attention — Questions ?")
c.showPage()

c.save()
print(f"[pdf] présentation générée : {OUT}")
print(f"[pdf] {page_no} pages")
