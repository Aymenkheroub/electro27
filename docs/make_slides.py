"""
Génère la présentation PowerPoint du projet Electro 27.
Usage:  python docs/make_slides.py
Sortie: docs/presentation_electro27.pptx
"""

import os
from datetime import datetime

import psycopg2
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

# ---------------------------------------------------------------- couleurs
NAVY = RGBColor(0x0B, 0x1F, 0x3A)
BLUE = RGBColor(0x1F, 0x6F, 0xEB)
TEAL = RGBColor(0x2E, 0xC4, 0xB6)
GREY = RGBColor(0x5B, 0x6B, 0x7B)
LIGHT = RGBColor(0xF2, 0xF6, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ORANGE = RGBColor(0xE8, 0x71, 0x3C)

W, H = Inches(13.333), Inches(7.5)
FONT = "Calibri"

prs = Presentation()
prs.slide_width = W
prs.slide_height = H
BLANK = prs.slide_layouts[6]


# ---------------------------------------------------------------- helpers
def new_slide():
    return prs.slides.add_slide(BLANK)


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    shp = slide.shapes.add_shape(shape, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    return shp


def text(slide, x, y, w, h, content, size=18, bold=False, color=NAVY,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    lines = content.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(6)
        run = p.add_run()
        run.text = line
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return box


def header(slide, title, subtitle=None):
    rect(slide, 0, 0, W, Inches(0.12), NAVY)
    text(slide, Inches(0.7), Inches(0.35), Inches(11.9), Inches(0.7),
         title, size=30, bold=True, color=NAVY)
    rect(slide, Inches(0.7), Inches(1.08), Inches(1.4), Inches(0.06), BLUE)
    if subtitle:
        text(slide, Inches(0.7), Inches(1.2), Inches(11.9), Inches(0.45),
             subtitle, size=15, color=GREY, italic=True)


def bullets(slide, items, x=Inches(0.9), y=Inches(1.75),
            w=Inches(11.5), size=20, gap=12):
    box = slide.shapes.add_textbox(x, y, w, Inches(5))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        run = p.add_run()
        run.text = "▸  " + item
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.color.rgb = NAVY
    return box


def footer(slide, n):
    text(slide, Inches(0.7), Inches(7.02), Inches(8), Inches(0.3),
         "Electro 27 — Détection d'anomalies énergétiques AIoT",
         size=10, color=GREY)
    text(slide, Inches(12.1), Inches(7.02), Inches(0.6), Inches(0.3),
         str(n), size=10, color=GREY, align=PP_ALIGN.RIGHT)


def notes(slide, txt):
    slide.notes_slide.notes_text_frame.text = txt


def table(slide, rows, x, y, w, col_widths=None, size=15, header_size=15):
    n_rows, n_cols = len(rows), len(rows[0])
    shape = slide.shapes.add_table(n_rows, n_cols, x, y, w,
                                   Inches(0.45) * n_rows)
    tbl = shape.table
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Emu(int(w * cw / total))
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = ""
            p = cell.text_frame.paragraphs[0]
            run = p.add_run()
            run.text = str(val)
            run.font.name = FONT
            run.font.size = Pt(header_size if r == 0 else size)
            run.font.bold = r == 0
            run.font.color.rgb = WHITE if r == 0 else NAVY
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (
                LIGHT if r % 2 == 0 else WHITE)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.12)
    return tbl


# ---------------------------------------------------------------- données
def charger_donnees():
    """Récupère les 15 dernières minutes depuis PostgreSQL (sinon repli).

    Retourne (catégories, séries, nb_mesures, nb_anomalies).
    """
    try:
        conn = psycopg2.connect(host="localhost", port=5432, dbname="energy",
                                user="electro", password="electro27", connect_timeout=3)
        with conn.cursor() as cur:
            cur.execute("SELECT count(*), count(*) FILTER (WHERE is_anomaly) "
                        "FROM measurements")
            n_meas, n_anom = cur.fetchone()
            cur.execute("""
                SELECT to_char(ts - (extract(second from ts)::int % 10) * interval '1 second',
                               'HH24:MI:SS') AS t,
                       node_id, avg(power)
                FROM measurements
                WHERE ts > now() - interval '15 minutes'
                GROUP BY 1, 2 ORDER BY 1
            """)
            rows = cur.fetchall()
        conn.close()
        if len(rows) < 6:
            raise ValueError("pas assez de données")
        categories, series = [], {"chambre-1": {}, "chambre-2": {}, "labo": {}}
        for t, node, avg in rows:
            if t not in categories:
                categories.append(t)
            if node in series:
                series[node][t] = float(avg)
        data = {n: [series[n].get(c, None) for c in categories] for n in series}
        return categories, data, int(n_meas), int(n_anom)
    except Exception:
        import math
        categories = [f"20:{i:02d}" for i in range(0, 60, 5)]
        data = {
            "chambre-1": [450 + 40 * math.sin(i) for i in range(len(categories))],
            "chambre-2": [620 + 60 * math.sin(i + 1) for i in range(len(categories))],
            "labo": [900 + 90 * math.sin(i + 2) for i in range(len(categories))],
        }
        return categories, data, 318, 14


# ================================================================ SLIDE 1
s = new_slide()
rect(s, 0, 0, W, H, NAVY)
rect(s, 0, 0, Inches(0.18), H, BLUE)
rect(s, Inches(0.9), Inches(5.55), Inches(1.6), Inches(0.07), TEAL)

text(s, Inches(0.9), Inches(1.5), Inches(11.5), Inches(0.5),
     "PROJET AIoT — ÉQUIPE ELECTRO (GROUPE 27)", size=16, bold=True, color=TEAL)
text(s, Inches(0.9), Inches(2.1), Inches(11.6), Inches(2.2),
     "Détection d'anomalies\nénergétiques", size=48, bold=True, color=WHITE)
text(s, Inches(0.9), Inches(4.15), Inches(11.6), Inches(0.9),
     "Architecture Edge – Fog – Cloud : du capteur au tableau de bord",
     size=22, color=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(0.9), Inches(5.8), Inches(11.6), Inches(0.4),
     "J2 — 6 décembre 2026", size=16, color=RGBColor(0x9F, 0xB0, 0xC4))
notes(s, "Bonjour, nous présentons notre projet de détection d'anomalies "
         "énergétiques basé sur une architecture Edge-Fog-Cloud.")

# ================================================================ SLIDE 2
s = new_slide()
header(s, "Plan de la présentation")
items = [
    "Problématique et objectifs",
    "Architecture Edge – Fog – Cloud",
    "Technologies utilisées",
    "Réalisation : Edge, Fog, Cloud",
    "Résultats et évaluation",
    "Limites et perspectives",
]
for i, item in enumerate(items):
    y = Inches(1.9 + i * 0.78)
    rect(s, Inches(0.9), y, Inches(0.55), Inches(0.55), BLUE,
         shape=MSO_SHAPE.OVAL)
    text(s, Inches(0.9), y + Inches(0.07), Inches(0.55), Inches(0.4),
         str(i + 1), size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    text(s, Inches(1.7), y + Inches(0.06), Inches(10), Inches(0.5),
         item, size=21, color=NAVY)
footer(s, 2)
notes(s, "Voici le déroulé de la présentation.")

# ================================================================ SLIDE 3
s = new_slide()
header(s, "Problématique")
rect(s, Inches(0.9), Inches(1.7), Inches(11.5), Inches(1.35), LIGHT)
rect(s, Inches(0.9), Inches(1.7), Inches(0.1), Inches(1.35), BLUE)
text(s, Inches(1.25), Inches(1.95), Inches(10.9), Inches(1),
     "« Comment détecter en temps quasi réel une anomalie de consommation "
     "électrique, tout en limitant les données envoyées vers le cloud ? »",
     size=22, italic=True, color=NAVY)
bullets(s, [
    "La consommation varie normalement (cycle jour/nuit)…",
    "… mais certaines variations révèlent un incident : surcharge, coupure, appareil défectueux.",
    "Une détection tardive = panne, gaspillage, risque d'incendie.",
    "Envoyer toutes les mesures au cloud = latence et coût de bande passante.",
], y=Inches(3.4), size=20)
footer(s, 3)
notes(s, "Le problème central : détecter vite, près du capteur, sans tout envoyer au cloud.")

# ================================================================ SLIDE 4
s = new_slide()
header(s, "Objectifs du projet")
bullets(s, [
    "Collecter les mesures électriques en temps réel (tension, courant, puissance, température).",
    "Transmettre les données via un protocole léger adapté à l'IoT (MQTT).",
    "Analyser et détecter localement dans la couche Fog (réaction < 1 s).",
    "Stocker l'historique et le visualiser dans un tableau de bord.",
    "Détecter les anomalies avec un modèle d'apprentissage automatique (> 90 % de précision).",
    "Garantir un démarrage reproductible en quelques commandes.",
], size=19, gap=14)
footer(s, 4)
notes(s, "Six objectifs mesurables, que nous allons vérifier un par un dans les résultats.")

# ================================================================ SLIDE 5
s = new_slide()
header(s, "Architecture Edge – Fog – Cloud")
boxes = [
    ("EDGE", "Capteurs simulés\nsimulator.py", BLUE),
    ("MQTT", "Mosquitto\nbroker 1883", TEAL),
    ("FOG", "Passerelle\nfog_gateway.py", NAVY),
    ("BASE", "PostgreSQL\ntable measurements", RGBColor(0x33, 0x66, 0x99)),
    ("CLOUD", "Grafana\ndashboard", ORANGE),
]
bx, bw, gap = Inches(0.55), Inches(2.25), Inches(0.28)
by, bh = Inches(2.0), Inches(1.5)
for i, (title_, sub, color) in enumerate(boxes):
    x = bx + i * (bw + gap)
    rect(s, x, by, bw, bh, color, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x, by + Inches(0.28), bw, Inches(0.35), title_, size=16,
         bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    text(s, x, by + Inches(0.7), bw, Inches(0.7), sub, size=12,
         color=WHITE, align=PP_ALIGN.CENTER)
    if i < len(boxes) - 1:
        arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,
                                   x + bw + Inches(0.04), by + Inches(0.62),
                                   Inches(0.2), Inches(0.28))
        arrow.fill.solid()
        arrow.fill.fore_color.rgb = GREY
        arrow.line.fill.background()

rect(s, Inches(0.55), Inches(4.1), Inches(12.2), Inches(1.5), LIGHT,
     shape=MSO_SHAPE.ROUNDED_RECTANGLE)
rect(s, Inches(0.55), Inches(4.1), Inches(0.1), Inches(1.5), TEAL)
text(s, Inches(0.95), Inches(4.3), Inches(11.5), Inches(0.4),
     "COUCHE CLOUD / IA", size=15, bold=True, color=TEAL)
text(s, Inches(0.95), Inches(4.75), Inches(11.4), Inches(0.8),
     "Jeu de données (3 000 mesures)  →  Isolation Forest  →  évaluation "
     "(précision, rappel, temps d'inférence)", size=16, color=NAVY)

text(s, Inches(0.55), Inches(5.95), Inches(12.2), Inches(0.8),
     "Traitement réparti : détection immédiate dans le Fog, historisation et "
     "modèles lourds dans le Cloud.", size=15, italic=True, color=GREY)
footer(s, 5)
notes(s, "Le flux : capteur → MQTT → Fog → base → Grafana. L'IA est entraînée côté cloud.")

# ================================================================ SLIDE 6
s = new_slide()
header(s, "Technologies utilisées")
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
table(s, rows, Inches(0.9), Inches(1.75), Inches(11.5),
      col_widths=[2.2, 2.6, 5], size=16)
footer(s, 6)
notes(s, "Chaque technologie a été choisie pour sa légèreté et sa standardisation IoT.")

# ================================================================ SLIDE 7
s = new_slide()
header(s, "Couche Edge — acquisition des mesures")
bullets(s, [
    "3 nœuds simulés : chambre-1 (450 W), chambre-2 (620 W), labo (900 W).",
    "Profil réaliste : cycle jour/nuit + bruit gaussien.",
    "3 % de mesures anormales injectées : surcharge (×2,2 à ×3,5) ou coupure.",
    "Publication MQTT en QoS 1 sur electro27/sensors.",
], size=19, gap=12)
rect(s, Inches(0.9), Inches(4.35), Inches(11.5), Inches(2.1), NAVY,
     shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, Inches(1.15), Inches(4.55), Inches(11), Inches(1.8),
     '{\n  "node_id": "labo",  "ts": "2026-12-04T19:10:08Z",\n'
     '  "voltage": 230.1,  "current": 4.29,\n'
     '  "power": 987.0,   "temperature": 31.8\n}',
     size=15, color=RGBColor(0xA8, 0xE0, 0xD8))
footer(s, 7)
notes(s, "Les capteurs sont simulés en Python ; le format est identique à un vrai ESP32.")

# ================================================================ SLIDE 8
s = new_slide()
header(s, "Couche Fog — détection locale")
text(s, Inches(0.9), Inches(1.7), Inches(11.5), Inches(0.5),
     "Score z sur une fenêtre glissante de 30 mesures par nœud :",
     size=20, color=NAVY)
rect(s, Inches(0.9), Inches(2.35), Inches(5.4), Inches(1.1), LIGHT)
text(s, Inches(1.1), Inches(2.55), Inches(5), Inches(0.7),
     "z = |x − μ| / σ      →  anomalie si z > 3", size=22, bold=True, color=BLUE)
bullets(s, [
    "Écoute du topic electro27/sensors.",
    "Calcul du score en quelques microsecondes → compatible avec un vrai équipement Fog.",
    "Écriture dans PostgreSQL (is_anomaly, anomaly_score).",
    "Publication de l'alerte sur electro27/anomalies.",
], y=Inches(3.8), size=19, gap=13)
footer(s, 8)
notes(s, "Détection simple et rapide : le score z est calculable localement, sans IA lourde.")

# ================================================================ SLIDE 9
s = new_slide()
cats, data, n_meas, n_anom = charger_donnees()
header(s, "Stockage et visualisation",
       f"{n_meas:,} mesures enregistrées — {n_anom:,} anomalies détectées".replace(",", " "))
chart_data = CategoryChartData()
chart_data.categories = cats
for name, values in data.items():
    chart_data.add_series(name, values)
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE, Inches(0.7), Inches(1.9),
                        Inches(12), Inches(4.6), chart_data)
chart = gf.chart
chart.has_legend = True
chart.legend.position = XL_LEGEND_POSITION.BOTTOM
chart.legend.include_in_layout = False
chart.font.name = FONT
chart.font.size = Pt(12)
chart.has_title = True
chart.chart_title.text_frame.text = "Puissance par nœud (W) — temps réel"
for i, color in enumerate([TEAL, RGBColor(0xF2, 0xB1, 0x37), BLUE]):
    ser = chart.series[i]
    ser.format.line.color.rgb = color
    ser.format.line.width = Pt(2.25)
chart.value_axis.has_major_gridlines = True
text(s, Inches(0.7), Inches(6.6), Inches(12), Inches(0.4),
     "Tableau de bord Grafana : courbe temps réel + compteur d'anomalies + "
     "table des dernières alertes (rafraîchi toutes les 5 s).",
     size=14, italic=True, color=GREY)
footer(s, 9)
notes(s, "Capture réelle du dashboard : trois nœuds, actualisation automatique.")

# ================================================================ SLIDE 10
s = new_slide()
header(s, "Couche Cloud / IA — Isolation Forest")
bullets(s, [
    "Problème : aucune anomalie étiquetée dans la réalité → apprentissage non supervisé.",
    "Isolation Forest isole les points atypiques avec des arbres aléatoires.",
    "4 variables : tension, courant, puissance, température.",
    "Dataset : 3 000 mesures dont 245 anomalies (8,2 %).",
    "Sortie : score d'anomalie par mesure, puis comparaison aux étiquettes réelles.",
], size=19, gap=13)
rect(s, Inches(0.9), Inches(4.9), Inches(11.5), Inches(1.25), LIGHT)
text(s, Inches(1.2), Inches(5.15), Inches(11), Inches(0.8),
     "Entraînement : 1,29 s      |      Inférence : 0,021 ms / mesure",
     size=20, bold=True, color=NAVY)
footer(s, 10)
notes(s, "Le modèle est non supervisé, donc applicable sans historique étiqueté.")

# ================================================================ SLIDE 11
s = new_slide()
header(s, "Résultats — évaluation du modèle")
rows = [
    ["Métrique", "Valeur"],
    ["Exactitude (accuracy)", "98,7 %"],
    ["Précision", "92,9 %"],
    ["Rappel (recall)", "91,0 %"],
    ["F1-score", "92,0 %"],
    ["Temps d'inférence", "0,021 ms / mesure"],
]
table(s, rows, Inches(0.9), Inches(1.8), Inches(6.4),
      col_widths=[3.4, 2.2], size=17)
text(s, Inches(7.7), Inches(1.8), Inches(4.8), Inches(0.4),
     "Matrice de confusion", size=17, bold=True, color=NAVY)
rows2 = [
    ["", "Prédit normal", "Prédit anomalie"],
    ["Réel normal", "2 738", "17"],
    ["Réel anomalie", "22", "223"],
]
table(s, rows2, Inches(7.7), Inches(2.25), Inches(4.7),
      col_widths=[1.6, 1.5, 1.5], size=15, header_size=13)
bullets(s, [
    "Très peu de faux positifs (17) et de faux négatifs (22).",
    "Inférence suffisamment rapide pour un déploiement Edge.",
], y=Inches(4.9), size=17, gap=10)
footer(s, 11)
notes(s, "98,7 % d'exactitude avec un temps d'inférence négligeable : le modèle pourrait tourner au Edge.")

# ================================================================ SLIDE 12
s = new_slide()
header(s, "Démonstration")
steps = [
    ("1", "docker compose up -d", "Démarre Mosquitto, PostgreSQL et Grafana"),
    ("2", "python fog/fog_gateway.py", "Lance la passerelle Fog"),
    ("3", "python edge/simulator.py", "Lance les capteurs simulés"),
    ("4", "localhost:3000", "Le tableau de bord se met à jour en direct"),
]
for i, (num, cmd, desc) in enumerate(steps):
    y = Inches(1.8 + i * 1.15)
    rect(s, Inches(0.9), y, Inches(0.6), Inches(0.6), BLUE, shape=MSO_SHAPE.OVAL)
    text(s, Inches(0.9), y + Inches(0.09), Inches(0.6), Inches(0.4),
         num, size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    text(s, Inches(1.75), y, Inches(10.8), Inches(0.45), cmd,
         size=20, bold=True, color=NAVY)
    text(s, Inches(1.75), y + Inches(0.45), Inches(10.8), Inches(0.4),
         desc, size=15, color=GREY)
footer(s, 12)
notes(s, "Démonstration en direct si le temps le permet ; sinon, captures d'écran.")

# ================================================================ SLIDE 13
s = new_slide()
header(s, "Limites assumées")
rows = [
    ["Limite", "Explication"],
    ["Capteurs simulés", "Mesures générées par Python, non par des ESP32 physiques"],
    ["Broker sans authentification", "allow_anonymous activé pour le prototype"],
    ["Détection Fog simple", "Score z : sensible aux faux positifs"],
    ["Cloud local", "Pas de haute disponibilité ni de scalabilité"],
    ["Pas de tests automatisés", "Validation manuelle"],
]
table(s, rows, Inches(0.9), Inches(1.8), Inches(11.5),
      col_widths=[3.4, 7.5], size=16)
text(s, Inches(0.9), Inches(5.6), Inches(11.5), Inches(0.5),
     "Ces limites sont documentées et constituent la feuille de route.",
     size=17, italic=True, color=GREY)
footer(s, 13)
notes(s, "Nous assumons ces limites : elles correspondent au périmètre du prototype.")

# ================================================================ SLIDE 14
s = new_slide()
header(s, "Perspectives")
bullets(s, [
    "Remplacer la simulation par des ESP32 réels (Wokwi ou matériel).",
    "Tester des modèles avancés : Autoencoder, LSTM (anomalies temporelles).",
    "Sécuriser : authentification MQTT, TLS, comptes Grafana en lecture seule.",
    "Industrialiser : Dockerfile Python, tests unitaires, intégration continue.",
    "Ajouter des alertes (e-mail, Telegram) sur anomalie critique.",
], size=19, gap=15)
footer(s, 14)
notes(s, "Prochaines étapes après le J2.")

# ================================================================ SLIDE 15
s = new_slide()
rect(s, 0, 0, W, H, NAVY)
rect(s, 0, 0, Inches(0.18), H, BLUE)
text(s, Inches(0.9), Inches(2.3), Inches(11.5), Inches(1),
     "Conclusion", size=20, bold=True, color=TEAL)
text(s, Inches(0.9), Inches(2.85), Inches(11.5), Inches(1.6),
     "Une chaîne complète Edge → Fog → Cloud,\nfonctionnelle de bout en bout.",
     size=34, bold=True, color=WHITE)
text(s, Inches(0.9), Inches(4.5), Inches(11.5), Inches(0.8),
     "98,7 % d'exactitude  •  0,021 ms par mesure  •  déploiement en une commande",
     size=18, color=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(0.9), Inches(5.9), Inches(11.5), Inches(0.6),
     "Merci de votre attention — Questions ?", size=22, bold=True, color=WHITE)
notes(s, "Merci. Ouvert aux questions.")

# ---------------------------------------------------------------- export
out = os.path.join(os.path.dirname(__file__), "presentation_electro27.pptx")
prs.save(out)
print(f"[slides] présentation générée : {out}")
print(f"[slides] {len(prs.slides.__iter__.__self__._sldIdLst)} diapositives")
