"""
MiniCAD 3D - modeleur 3D pour Windows, inspiré d'AutoCAD (Python + PySide6).

Installation sous Windows :
  1. Installez Python 3.10+ depuis python.org (cochez « Add python.exe to PATH »).
  2. Dans un terminal (touche Windows, tapez « cmd ») :
        pip install PySide6 numpy manifold3d ezdxf
     (numpy + manifold3d : booléens, PRESSER/TIRER, congés ; ezdxf : import DXF)
  3. Lancez :   python minicad3d.py
     (affichage par la carte graphique via OpenGL ; en cas de problème :
      python minicad3d.py --logiciel)

Créer un .exe à double-cliquer :
  pip install pyinstaller
  pyinstaller --onefile --windowed --collect-all manifold3d --collect-all ezdxf --name MiniCAD3D minicad3d.py
  -> l'exécutable est dans le dossier « dist ».
"""

import sys
import json
import math
import functools

from PySide6.QtCore import Qt, QPointF, QRectF, QTimer, QDate
from PySide6.QtGui import (QPainter, QPen, QColor, QFont, QFontMetricsF, QPolygonF, QAction,
                           QKeySequence, QPixmap, QIcon, QPalette)
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QLineEdit, QPlainTextEdit, QLabel,
                               QToolBar, QComboBox, QFileDialog, QMessageBox,
                               QInputDialog, QColorDialog, QToolButton, QDialog,
                               QFormLayout, QCheckBox, QPushButton, QGridLayout)

from array import array

try:
    import numpy as np
    HAS_NP = True
except Exception:
    HAS_NP = False

try:
    from manifold3d import Manifold, Mesh, CrossSection
    HAS_MANIFOLD = HAS_NP
except Exception:
    HAS_MANIFOLD = False

try:
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    from PySide6.QtOpenGL import QOpenGLShaderProgram, QOpenGLShader, QOpenGLBuffer
    from PySide6.QtGui import QSurfaceFormat, QMatrix4x4, QVector3D
    HAS_GL = True
except Exception:
    HAS_GL = False

APP_NAME = "MiniCAD 3D"
FILE_FILTER = "Dessin MiniCAD (*.mcad)"

BG = QColor(33, 40, 48)
GRID_MINOR = QColor(44, 52, 62)
GRID_MAJOR = QColor(60, 71, 85)
SEL_COLOR = QColor(90, 170, 255)
PREVIEW_COLOR = QColor(255, 210, 80)
SNAP_COLOR = QColor(80, 255, 120)
CROSS_COLOR = QColor(220, 220, 220)
EDGE_COLOR = QColor(12, 12, 12)

DIM_TEXT_H = 2.5
DIM_ARROW = 2.5

EX, EY, EZ = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)

COMMANDS = {
    "L": "LINE", "LIGNE": "LINE", "LINE": "LINE",
    "PL": "PLINE", "POLYLIGN": "PLINE", "POLYLIGNE": "PLINE", "PLINE": "PLINE",
    "REC": "RECT", "RECTANG": "RECT", "RECTANGLE": "RECT",
    "C": "CIRCLE", "CERCLE": "CIRCLE", "CIRCLE": "CIRCLE",
    "COT": "DIM", "COTALI": "DIM", "DIM": "DIM",
    "BO": "BOX", "BOITE": "BOX", "BOÎTE": "BOX", "BOX": "BOX",
    "CY": "CYL", "CYL": "CYL", "CYLINDRE": "CYL", "CYLINDER": "CYL",
    "CONE": "CONE", "CÔNE": "CONE",
    "SP": "SPHERE", "SPHERE": "SPHERE", "SPHÈRE": "SPHERE",
    "EXT": "EXT", "EXTRUSION": "EXT", "EXTRUDE": "EXT",
    "UNI": "UNION", "UNION": "UNION",
    "SOUS": "SUB", "SOUSTRACTION": "SUB", "SU": "SUB", "SUBTRACT": "SUB",
    "INT": "INTER", "INTER": "INTER", "INTERSECTION": "INTER", "IN": "INTER",
    "D": "MOVE", "DEPLACER": "MOVE", "DÉPLACER": "MOVE", "M": "MOVE", "MOVE": "MOVE",
    "CP": "COPY", "COPIER": "COPY", "COPY": "COPY",
    "RO": "ROTATE", "ROTATION": "ROTATE", "ROTATE": "ROTATE",
    "EF": "ERASE", "E": "ERASE", "EFFACER": "ERASE", "ERASE": "ERASE",
    "U": "UNDO", "ANNULER": "UNDO", "UNDO": "UNDO",
    "ZE": "ZOOMEXT", "Z": "ZOOMEXT", "ZOOM": "ZOOMEXT",
    "ELEV": "ELEV", "EL": "ELEV", "ÉLEV": "ELEV",
    "PT": "PRESSPULL", "PRESSERTIRER": "PRESSPULL", "APPUYERTIRER": "PRESSPULL",
    "RA": "FILLET", "RACCORD": "FILLET", "RACCORDARETE": "FILLET", "CONGE": "FILLET", "CONGÉ": "FILLET",
    "FILLET": "FILLET", "FILLETEDGE": "FILLET",
    "RESEAURECT": "ARRAYRECT", "RÉSEAURECT": "ARRAYRECT", "RR": "ARRAYRECT", "ARRAYRECT": "ARRAYRECT",
    "RESEAUPOLAIRE": "ARRAYPOLAR", "RÉSEAUPOLAIRE": "ARRAYPOLAR", "RP": "ARRAYPOLAR", "ARRAYPOLAR": "ARRAYPOLAR",
    "REV": "REVOLVE", "REVOLUTION": "REVOLVE", "RÉVOLUTION": "REVOLVE", "REVOLVE": "REVOLVE",
    "CH": "CHAMFER", "CHANFREIN": "CHAMFER", "CHANFREINARETE": "CHAMFER", "CHAMFER": "CHAMFER",
    "IMPORT": "IMPORT", "IMPORTER": "IMPORT", "DXFIN": "IMPORT",
    "MEP": "PLAN", "MISEENPLAN": "PLAN", "PLAN": "PLAN", "LAYOUT": "PLAN", "PDF": "PLAN",
    "PRESSPULL": "PRESSPULL", "PRESSER": "PRESSPULL", "TIRER": "PRESSPULL",
    "DESSUS": "V_TOP", "HAUT": "V_TOP", "TOP": "V_TOP",
    "FACE": "V_FRONT", "AVANT": "V_FRONT", "FRONT": "V_FRONT",
    "DROITE": "V_RIGHT", "RIGHT": "V_RIGHT",
    "ISO": "V_ISOSE", "ISOSE": "V_ISOSE", "ISOSO": "V_ISOSW",
    "OMBRE": "SHADE", "OMBRÉ": "SHADE", "FILAIRE": "WIRE",
    "AIDE": "HELP", "HELP": "HELP", "?": "HELP",
}

NAMES = {"LINE": "LIGNE", "PLINE": "POLYLIGNE", "RECT": "RECTANGLE", "CIRCLE": "CERCLE",
         "DIM": "COTE", "MOVE": "DÉPLACER", "COPY": "COPIER", "ROTATE": "ROTATION",
         "ERASE": "EFFACER", "BOX": "BOÎTE", "CYL": "CYLINDRE", "CONE": "CÔNE",
         "SPHERE": "SPHÈRE", "EXT": "EXTRUSION", "UNION": "UNION", "SUB": "SOUSTRACTION",
         "INTER": "INTERSECTION", "ELEV": "ÉLÉVATION", "PRESSPULL": "PRESSER/TIRER",
         "FILLET": "RACCORD", "CHAMFER": "CHANFREIN", "REVOLVE": "RÉVOLUTION",
         "ARRAYRECT": "RÉSEAU RECTANGULAIRE", "ARRAYPOLAR": "RÉSEAU POLAIRE"}

HEIGHT_PROMPT = "Hauteur (bougez la souris ou tapez une valeur) :"
PROMPTS = {
    "LINE": ["Premier point :", "Point suivant (Entrée pour terminer) :"],
    "PLINE": ["Point de départ :", "Point suivant (C = clore, Entrée = terminer) :"],
    "RECT": ["Premier coin :", "Coin opposé (ou @largeur,hauteur) :"],
    "CIRCLE": ["Centre :", "Rayon :"],
    "DIM": ["Origine de la 1re ligne d'attache :", "Origine de la 2e ligne d'attache :",
            "Position de la ligne de cote :"],
    "MOVE": ["Point de base :", "Deuxième point :"],
    "COPY": ["Point de base :", "Deuxième point (Entrée pour terminer) :"],
    "ROTATE": ["Point de base (axe vertical) :", "Angle de rotation (degrés ou clic) :"],
    "BOX": ["Premier coin de la base :", "Coin opposé (ou @longueur,largeur) :", HEIGHT_PROMPT],
    "CYL": ["Centre de la base :", "Rayon :", HEIGHT_PROMPT],
    "CONE": ["Centre de la base :", "Rayon :", HEIGHT_PROMPT],
    "SPHERE": ["Centre :", "Rayon :"],
    "EXT": ["Hauteur d'extrusion (souris ou valeur) :"],
    "REVOLVE": ["Premier point de l'axe (ou X / Y / Z pour un axe passant par l'origine) :",
                "Deuxième point de l'axe :", "Angle de révolution en degrés (Entrée = 360) :"],
    "PRESSPULL": ["Cliquez une face plane d'un solide, ou un contour fermé :",
                  "Distance (souris ou valeur ; négatif = enfoncer) :"],
    "ELEV": ["Nouvelle élévation Z du plan de travail (valeur ou clic sur un point) :"],
}
NEEDS_SEL = {"MOVE", "COPY", "ROTATE", "ERASE", "EXT", "UNION", "INTER", "SUB", "REVOLVE",
             "ARRAYRECT", "ARRAYPOLAR"}
ARRAY_TOOLS = ("ARRAYRECT", "ARRAYPOLAR")

VIEWS = {"V_TOP": (-90.0, 90.0, "Dessus"), "V_FRONT": (-90.0, 0.0, "Face"),
         "V_RIGHT": (0.0, 0.0, "Droite"), "V_ISOSE": (-45.0, 35.264, "Iso SE"),
         "V_ISOSW": (-135.0, 35.264, "Iso SO")}

HELP_TEXT = """DESSIN 2D : L ligne · PL polyligne · REC rectangle · C cercle · COT cote
SOLIDES 3D : BO boîte · CY cylindre · CONE · SP sphère · EXT extrusion (d'un rectangle, polyligne fermée ou cercle)
RR RÉSEAU RECTANGULAIRE : objets, Entrée, puis colonnes, rangées, espacements X et Y (Entrée = valeur proposée).
RP RÉSEAU POLAIRE : objets, Entrée, puis centre, nombre d'éléments et angle à remplir (Entrée = 360°).
REV RÉVOLUTION : choisissez des profils fermés, Entrée, puis l'axe (2 points, ou X / Y / Z) et l'angle (Entrée = 360°).
RA RACCORD (congé) · CH CHANFREIN : cliquez les arêtes d'un solide, droites ou circulaires (elles s'éclairent),
  tapez le rayon / la distance si besoin, puis Entrée. Arête saillante = matière retirée, rentrante = ajoutée.
MEP MISE EN PLAN (Ctrl+P) : vues de face, dessus, gauche (projection européenne) + perspective, arêtes cachées,
  cotes d'encombrement, cartouche, A4/A3 ; export PDF et impression.
Fichier > Ouvrir lit aussi les DXF et les DWG, avec leurs cotes et leurs textes.
IMPORT : importe un fichier DXF (lignes, polylignes, cercles, arcs, splines, blocs) ; PT extrude ensuite les contours fermés.
PT PRESSER/TIRER : cliquez une face d'un solide puis tirez (ajoute de la matière) ou enfoncez (en retire) ;
  sur un rectangle, cercle ou polyligne fermée, PT l'extrude directement.
BOOLÉENS : UNI union · SOUS soustraction (solides à garder, Entrée, solides à retirer, Entrée) · INT intersection
MODIFIER : D déplacer · CP copier · RO rotation · EF effacer · U annuler
VUES : DESSUS · FACE · DROITE · ISO (Iso SE) · ISOSO · ZE zoom étendu · OMBRE / FILAIRE · ELEV hauteur du plan de travail
Points : clic, x,y  x,y,z  @dx,dy  @dx,dy,dz  @dist<angle — un nombre seul = distance vers le curseur
Hauteur des solides : bougez la souris vers le haut/bas (en vue Iso) ou tapez la valeur.
Souris : molette = zoom · bouton du milieu = panoramique · Maj+bouton du milieu ou Ctrl+clic gauche = ORBITE · clic droit = Entrée
Sélection : clic, ou cadre (gauche→droite = fenêtre, droite→gauche = capture). Maj+clic retire.
SCU DYNAMIQUE (F6) : pendant BO, CY, CONE, REC, C, L… survolez une face plane d'un solide (elle s'éclaire en bleu)
  et cliquez : le dessin se fait sur cette face, la hauteur part vers l'extérieur (valeur négative = vers l'intérieur).
  Les coordonnées relatives @x,y sont alors exprimées dans le plan de la face.
F3 accrochage objet · F5 ombré · F6 SCU dynamique · F7 grille · F8 ortho · F9 résolution · Échap annule · Suppr efface"""


# ================================================================ maths 3D

def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))
def dist(a, b): return length(sub(a, b))
def neg(a): return (-a[0], -a[1], -a[2])


def norm(a):
    L = length(a)
    return mul(a, 1.0 / L) if L > 1e-12 else (0.0, 0.0, 0.0)


def centroid(pts):
    n = len(pts)
    return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n, sum(p[2] for p in pts) / n)


def newell(pts):
    nx = ny = nz = 0.0
    m = len(pts)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return (nx, ny, nz)


def basis(n):
    """Deux axes (u, v) du plan de normale n, avec u x v = n."""
    n = norm(n)
    u = norm(cross(EY, n)) if abs(n[2]) > 0.9 else norm(cross(EZ, n))
    return u, cross(n, u)


def circle_pts(c, r, n, seg=48):
    u, v = basis(n)
    return [add(c, add(mul(u, r * math.cos(2 * math.pi * k / seg)),
                       mul(v, r * math.sin(2 * math.pi * k / seg)))) for k in range(seg)]


def rot_z(p, base, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    dx, dy = p[0] - base[0], p[1] - base[1]
    return (base[0] + dx * ca - dy * sa, base[1] + dx * sa + dy * ca, p[2])


def rotv_z(v, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return (v[0] * ca - v[1] * sa, v[0] * sa + v[1] * ca, v[2])


def seg_dist2d(q, a, b):
    dx, dy = b.x() - a.x(), b.y() - a.y()
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((q.x() - a.x()) * dx + (q.y() - a.y()) * dy) / l2))
    return math.hypot(q.x() - a.x() - t * dx, q.y() - a.y() - t * dy)


def fmt_len(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


def _in_tri(p, a, b, c):
    def s(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = s(p, a, b), s(p, b, c), s(p, c, a)
    neg_ = d1 < 0 or d2 < 0 or d3 < 0
    pos_ = d1 > 0 or d2 > 0 or d3 > 0
    return not (neg_ and pos_)


def triangulate(poly, n):
    """Découpe un polygone plan (même concave) en triangles orientés selon n."""
    pts = []
    for p in poly:
        if not pts or dist(p, pts[-1]) > 1e-9:
            pts.append(p)
    if len(pts) > 1 and dist(pts[0], pts[-1]) < 1e-9:
        pts.pop()
    m = len(pts)
    if m < 3:
        return []
    if m == 3:
        return [tuple(pts)]
    u, v = basis(n)
    q = [(dot(p, u), dot(p, v)) for p in pts]
    area = sum(q[i][0] * q[(i + 1) % m][1] - q[(i + 1) % m][0] * q[i][1] for i in range(m))
    idx = list(range(m))
    if area < 0:
        idx.reverse()
    tris = []
    while len(idx) > 3:
        found = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = q[i0], q[i1], q[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12:
                continue
            if any(_in_tri(q[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            tris.append((pts[i0], pts[i1], pts[i2]))
            idx.pop(k)
            found = True
            break
        if not found:
            break
    for k in range(1, len(idx) - 1):
        tris.append((pts[idx[0]], pts[idx[k]], pts[idx[k + 1]]))
    return tris


# ================================================================ entités

def dim_points(e):
    p1, p2, o = tuple(e["p1"]), tuple(e["p2"]), tuple(e["o"])
    if e.get("dir"):
        # cote linéaire (horizontale, verticale ou tournée) : mesure le long de la direction donnée
        eu = norm(tuple(e["dir"]))
        a = add(o, mul(eu, dot(sub(p1, o), eu)))
        b = add(o, mul(eu, dot(sub(p2, o), eu)))
        w = sub(a, p1)
        wl = length(w)
        return a, b, (mul(w, 1 / wl) if wl > 1e-9 else (0.0, 0.0, 0.0)), wl, dist(a, b)
    ev = sub(p2, p1)
    L = length(ev)
    if L < 1e-12:
        return p1, p2, (0.0, 0.0, 0.0), 0.0, 0.0
    eu = mul(ev, 1 / L)
    w = sub(o, p1)
    w = sub(w, mul(eu, dot(w, eu)))
    wl = length(w)
    return add(p1, w), add(p2, w), (mul(w, 1 / wl) if wl > 1e-9 else (0.0, 0.0, 0.0)), wl, L


def dim_label(e, L):
    return e["txt"] if e.get("txt") else fmt_len(L)


@functools.lru_cache(maxsize=20000)
def rel_text_width(line):
    """Largeur d'une ligne de texte, pour une hauteur de capitale de 1."""
    try:
        f = QFont("Arial")
        f.setPixelSize(100)
        return QFontMetricsF(f).horizontalAdvance(line) / 72.0
    except Exception:
        return 0.6 * len(line)


def text_layout(e):
    """Lignes d'un texte en coordonnées locales : [(ligne, x, y de la ligne de base)], et boîte (x0, y0, W, H)."""
    h = e["h"]
    lines = e["s"].split("\n")
    n = len(lines)
    ws = [rel_text_width(ln) * h for ln in lines]
    W, H = max(ws + [h * 0.5]), h + (n - 1) * 1.6 * h
    y0 = {"b": 0.0, "m": -H / 2, "t": -H}[e.get("va", "b")]
    al = e.get("al", "l")
    x0 = {"l": 0.0, "c": -W / 2, "r": -W}[al]
    out = []
    for i, ln in enumerate(lines):
        x = {"l": 0.0, "c": -ws[i] / 2, "r": -ws[i]}[al]
        out.append((ln, x, y0 + (n - 1 - i) * 1.6 * h))
    return out, (x0, y0, W, H)


def text_axes(e):
    a = math.radians(e.get("rot", 0.0))
    return (math.cos(a), math.sin(a), 0.0), (-math.sin(a), math.cos(a), 0.0)


def text_box(e):
    """Les 4 coins (3D) de la boîte d'un texte."""
    _, (x0, y0, W, H) = text_layout(e)
    u, v = text_axes(e)
    p = tuple(e["p"])
    return [add(p, add(mul(u, x), mul(v, y))) for x, y in ((x0, y0), (x0 + W, y0), (x0 + W, y0 + H), (x0, y0 + H))]


def mesh_features(V, T):
    edges, normals = {}, []
    for ti, (a, b, c) in enumerate(T):
        normals.append(norm(cross(sub(V[b], V[a]), sub(V[c], V[a]))))
        for i, j in ((a, b), (b, c), (c, a)):
            edges.setdefault((min(i, j), max(i, j)), []).append(ti)
    return {k for k, tl in edges.items()
            if len(tl) != 2 or dot(normals[tl[0]], normals[tl[1]]) < 0.9}


def build_solid(e):
    """Renvoie (faces, filaire, points d'accrochage) d'un solide."""
    k = e["kind"]
    faces, wire, snaps, ok = [], [], [], []
    if k == "ext":
        P = [tuple(p) for p in e["pts"]]
        n, h, sm = tuple(e["n"]), e["h"], e.get("smooth", False)
        m = len(P)
        Tp = [add(p, mul(n, h)) for p in P]
        faces.append((P[::-1], [True] * m))
        faces.append((Tp, [True] * m))
        ok += [True, True]
        for i in range(m):
            j = (i + 1) % m
            faces.append(([P[i], P[j], Tp[j], Tp[i]], [True, not sm, True, not sm]))
            ok.append(not sm)
        wire += [P + [P[0]], Tp + [Tp[0]]]
        quarter = [0, m // 4, m // 2, 3 * m // 4]
        for i in (quarter if sm else range(m)):
            wire.append([P[i], Tp[i]])
        if sm:
            snaps = [("cen", centroid(P)), ("cen", centroid(Tp))]
            snaps += [("quad", P[i]) for i in quarter] + [("quad", Tp[i]) for i in quarter]
        else:
            snaps = [("end", q) for q in P + Tp]
            for i in range(m):
                j = (i + 1) % m
                snaps.append(("mid", mul(add(P[i], P[j]), 0.5)))
                snaps.append(("mid", mul(add(Tp[i], Tp[j]), 0.5)))
                snaps.append(("mid", mul(add(P[i], Tp[i]), 0.5)))
    elif k == "cone":
        c, n, r, h = tuple(e["c"]), tuple(e["n"]), e["r"], e["h"]
        B = circle_pts(c, r, n)
        apex = add(c, mul(n, h))
        m = len(B)
        faces.append((B[::-1], [True] * m))
        ok.append(True)
        for i in range(m):
            faces.append(([B[i], B[(i + 1) % m], apex], [True, False, False]))
            ok.append(False)
        quarter = [0, m // 4, m // 2, 3 * m // 4]
        wire.append(B + [B[0]])
        wire += [[B[i], apex] for i in quarter]
        snaps = [("cen", c), ("end", apex)] + [("quad", B[i]) for i in quarter]
    elif k == "sphere":
        c, r = tuple(e["c"]), e["r"]
        nlon, nlat = 32, 16

        def S(i, j):
            lon = 2 * math.pi * i / nlon
            lat = -math.pi / 2 + math.pi * j / nlat
            return (c[0] + r * math.cos(lat) * math.cos(lon),
                    c[1] + r * math.cos(lat) * math.sin(lon), c[2] + r * math.sin(lat))
        for j in range(nlat):
            for i in range(nlon):
                faces.append(([S(i, j), S(i + 1, j), S(i + 1, j + 1), S(i, j + 1)], [False] * 4))
                ok.append(False)
        for ax in (EZ, EX, EY):
            cp = circle_pts(c, r, ax)
            wire.append(cp + [cp[0]])
        snaps = [("cen", c)] + [("quad", add(c, mul(a, s * r))) for a in (EX, EY, EZ) for s in (1, -1)]
    elif k == "mesh":
        V = [tuple(p) for p in e["v"]]
        T = [tuple(t) for t in e["t"]]
        feat = mesh_features(V, T)
        for a, b, c in T:
            faces.append(([V[a], V[b], V[c]], [(min(a, b), max(a, b)) in feat,
                                               (min(b, c), max(b, c)) in feat,
                                               (min(c, a), max(c, a)) in feat]))
        wire = [[V[i], V[j]] for i, j in feat]
        if not feat:
            # Pièce entièrement lisse (tore, révolution…) : filaire montrant ses facettes.
            nrm = [norm(cross(sub(V[b], V[a]), sub(V[c], V[a]))) for a, b, c in T]
            seen = {}
            for ti, (a, b, c) in enumerate(T):
                for i, j in ((a, b), (b, c), (c, a)):
                    seen.setdefault((min(i, j), max(i, j)), []).append(ti)
            wire = [[V[i], V[j]] for (i, j), tl in seen.items()
                    if len(tl) == 2 and dot(nrm[tl[0]], nrm[tl[1]]) < 0.9998]
        used = sorted({i for ij in feat for i in ij})[:3000]
        snaps = [("end", V[i]) for i in used]
        regions, fregion = mesh_regions(V, T, feat)
        return finish_solid(faces, wire, snaps, None, regions, fregion)
    return finish_solid(faces, wire, snaps, ok)


def _vkey(P):
    return (round(P[0], 5), round(P[1], 5), round(P[2], 5))


def mesh_regions(V, T, feat):
    """Regroupe les triangles coplanaires adjacents en faces planes."""
    normals = [norm(cross(sub(V[b], V[a]), sub(V[c], V[a]))) for a, b, c in T]
    parent = list(range(len(T)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    edges = {}
    for ti, (a, b, c) in enumerate(T):
        for i, j in ((a, b), (b, c), (c, a)):
            edges.setdefault((min(i, j), max(i, j)), []).append(ti)
    for key, tl in edges.items():
        if len(tl) == 2 and dot(normals[tl[0]], normals[tl[1]]) > 0.99999:
            ra, rb = find(tl[0]), find(tl[1])
            if ra != rb:
                parent[ra] = rb
    roots, fregion, regions = {}, [], []
    for ti in range(len(T)):
        r = find(ti)
        if r not in roots:
            roots[r] = len(regions)
            regions.append({"n": normals[ti], "p": V[T[ti][0]], "faces": [], "ok": True, "feat": False})
        fregion.append(roots[r])
        regions[roots[r]]["faces"].append(ti)
    for reg in regions:
        reg["area"] = sum(length(cross(sub(V[T[ti][1]], V[T[ti][0]]), sub(V[T[ti][2]], V[T[ti][0]]))) / 2
                          for ti in reg["faces"])
        reg["smooth_len"], reg["smooth_nb"] = 0.0, set()
    for (i, j), tl in edges.items():
        if len(tl) == 2 and fregion[tl[0]] != fregion[tl[1]]:
            ra, rb = fregion[tl[0]], fregion[tl[1]]
            if (i, j) in feat:
                regions[ra]["feat"] = regions[rb]["feat"] = True
            else:
                L = dist(V[i], V[j])
                for r1, r2 in ((ra, rb), (rb, ra)):
                    regions[r1]["smooth_len"] += L
                    regions[r1]["smooth_nb"].add(r2)
    for reg in regions:
        reg["width"] = reg["area"] / max(reg["smooth_len"] / 2, 1e-12) if reg["smooth_len"] else float("inf")
    for reg in regions:
        # Une facette de surface courbe est étroite et bordée en douceur des deux côtés ;
        # une vraie face plane peut toucher un congé sans devenir « courbe ».
        nb = reg["smooth_nb"]
        if not nb:
            reg["ok"] = reg["feat"]
        elif len(nb) == 1:
            reg["ok"] = True
        else:
            reg["ok"] = reg["width"] > 3 * min(regions[r]["width"] for r in nb)
        del reg["smooth_nb"]
    return regions, fregion


def finish_solid(faces, wire, snaps, ok, regions=None, fregion=None):
    """Ajoute triangles, normales lissées et faces planes (OpenGL et SCU dynamique)."""
    fn = [norm(newell(pts)) for pts, _ in faces]
    raw = [triangulate(pts, fn[i]) for i, (pts, _) in enumerate(faces)]
    vmap = {}
    for fi, tl in enumerate(raw):
        for tri in tl:
            for P in tri:
                vmap.setdefault(_vkey(P), {})[fi] = fn[fi]
    ftris = []
    for fi, tl in enumerate(raw):
        nf, out = fn[fi], []
        for tri in tl:
            ns = []
            for P in tri:
                acc = (0.0, 0.0, 0.0)
                for n2 in vmap[_vkey(P)].values():
                    if dot(n2, nf) > 0.9:
                        acc = add(acc, n2)
                ns.append(norm(acc) if length(acc) > 1e-12 else nf)
            out.append((tri, ns))
        ftris.append(out)
    if regions is None:
        regions = [{"n": fn[i], "p": faces[i][0][0], "faces": [i], "ok": ok[i]} for i in range(len(faces))]
        fregion = list(range(len(faces)))
    return {"faces": faces, "wire": wire, "snaps": snaps, "ftris": ftris,
            "regions": regions, "fregion": fregion}


_cache = {}


def solid_data(e):
    c = _cache.get(id(e))
    if c is not None and c[0] is e:
        return c[1]
    if len(_cache) > 4000:
        _cache.clear()
    data = build_solid(e)
    _cache[id(e)] = (e, data)
    return data


def entity_wire(e):
    t = e["type"]
    if t == "line":
        return [[tuple(e["p1"]), tuple(e["p2"])]]
    if t == "pline":
        pts = [tuple(p) for p in e["pts"]]
        return [pts + [pts[0]]] if e.get("closed") else [pts]
    if t == "circle":
        cp = circle_pts(tuple(e["c"]), e["r"], tuple(e["n"]), 64)
        return [cp + [cp[0]]]
    if t == "dim":
        a, b, *_ = dim_points(e)
        return [[a, b], [tuple(e["p1"]), a], [tuple(e["p2"]), b]]
    if t == "text":
        box = text_box(e)
        return [box + [box[0]]]
    if t == "solid":
        return solid_data(e)["wire"]
    return []


def entity_snap_points(e):
    t = e["type"]
    if t == "line":
        p1, p2 = tuple(e["p1"]), tuple(e["p2"])
        return [("end", p1), ("end", p2), ("mid", mul(add(p1, p2), 0.5))]
    if t == "pline":
        pts = [tuple(p) for p in e["pts"]]
        out = [("end", q) for q in pts]
        segs = list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if e.get("closed") else [])
        return out + [("mid", mul(add(a, b), 0.5)) for a, b in segs]
    if t == "circle":
        c, r = tuple(e["c"]), e["r"]
        u, v = basis(tuple(e["n"]))
        return [("cen", c)] + [("quad", add(c, mul(a, s * r))) for a in (u, v) for s in (1, -1)]
    if t == "dim":
        return [("end", tuple(e["p1"])), ("end", tuple(e["p2"]))]
    if t == "text":
        return [("end", tuple(e["p"]))]
    if t == "solid":
        return solid_data(e)["snaps"]
    return []


def transformed(e, fp, fv):
    n = json.loads(json.dumps(e))
    for k in ("p1", "p2", "o", "c", "p"):
        if k in n:
            n[k] = list(fp(tuple(n[k])))
    for k in ("pts", "v"):
        if k in n:
            n[k] = [list(fp(tuple(p))) for p in n[k]]
    for k in ("n", "dir"):
        if n.get(k):
            n[k] = list(fv(tuple(n[k])))
    if n.get("type") == "text":
        d = fv(text_axes(n)[0])
        n["rot"] = math.degrees(math.atan2(d[1], d[0]))
    return n


def is_profile(e):
    return e["type"] == "circle" or (e["type"] == "pline" and e.get("closed") and len(e["pts"]) >= 3)


def make_ext(pts, n, h, smooth):
    pts = [tuple(p) for p in pts]
    if dot(newell(pts), n) < 0:
        pts = pts[::-1]
    if h < 0:
        pts = [add(p, mul(n, h)) for p in pts]
        h = -h
    return {"type": "solid", "kind": "ext", "pts": [list(p) for p in pts],
            "n": list(n), "h": h, "smooth": smooth}


def make_cone(c, r, n, h):
    if h < 0:
        n, h = neg(n), -h
    return {"type": "solid", "kind": "cone", "c": list(c), "r": r, "n": list(n), "h": h}


def to_indexed(e):
    V, T, idx = [], [], {}

    def vid(p):
        key = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
        i = idx.get(key)
        if i is None:
            i = idx[key] = len(V)
            V.append(p)
        return i
    for tl in solid_data(e)["ftris"]:
        for (a, b, c), _ in tl:
            ia, ib, ic = vid(a), vid(b), vid(c)
            if len({ia, ib, ic}) == 3:
                T.append((ia, ib, ic))
    return V, T


def solid_triangles(e):
    return [tri for tl in solid_data(e)["ftris"] for tri, _ in tl]


def region_triangles(e, r):
    sd = solid_data(e)
    return [tri for fi in sd["regions"][r]["faces"] for tri, _ in sd["ftris"][fi]]


def boundary_edges(tris):
    """Arêtes du contour (extérieur et trous) d'un ensemble de triangles, dans leur sens."""
    edges = set()
    for a, b, c in tris:
        for p, q in ((a, b), (b, c), (c, a)):
            edges.add((_vkey(p), _vkey(q)))
    out = []
    for a, b, c in tris:
        for p, q in ((a, b), (b, c), (c, a)):
            if (_vkey(q), _vkey(p)) not in edges:
                out.append((p, q))
    return out


def prism_manifold(tris, n, o0, o1):
    """Prisme obtenu en déplaçant les triangles d'une face de o0 à o1 le long de n."""
    V, T, idx = [], [], {}

    def vid(P):
        k = _vkey(P)
        i = idx.get(k)
        if i is None:
            i = idx[k] = len(V)
            V.append(P)
        return i
    d0, d1 = mul(n, o0), mul(n, o1)
    for a, b, c in tris:
        A0, B0, C0 = (vid(add(P, d0)) for P in (a, b, c))
        A1, B1, C1 = (vid(add(P, d1)) for P in (a, b, c))
        T += [(A0, C0, B0), (A1, B1, C1)]
    for p, q in boundary_edges(tris):
        p0, q0, p1, q1 = vid(add(p, d0)), vid(add(q, d0)), vid(add(p, d1)), vid(add(q, d1))
        T += [(p0, q0, q1), (p0, q1, p1)]
    T = [t for t in T if len(set(t)) == 3]
    m = Manifold(Mesh(vert_properties=np.array(V, dtype=np.float32),
                      tri_verts=np.array(T, dtype=np.uint32)))
    if m.status().name != "NoError":
        raise ValueError(f"face non valide ({m.status().name})")
    return m


_edge_cache = {}


def solid_edges(e):
    """Arêtes droites entre deux faces planes d'un solide (candidates aux congés/chanfreins)."""
    c = _edge_cache.get(id(e))
    if c is not None and c[0] is e:
        return c[1]
    if len(_edge_cache) > 2000:
        _edge_cache.clear()
    V, T = to_indexed(e)
    feat = mesh_features(V, T)
    regions, fregion = mesh_regions(V, T, feat)
    around = {}
    for ti, (a, b, cc) in enumerate(T):
        for i, j, k in ((a, b, cc), (b, cc, a), (cc, a, b)):
            around.setdefault((min(i, j), max(i, j)), []).append((ti, k))
    groups = {}
    for key in feat:
        tl = around.get(key)
        if not tl or len(tl) != 2:
            continue
        (ta, ka), (tb, kb) = tl
        ra, rb = fregion[ta], fregion[tb]
        if ra == rb or not (regions[ra]["ok"] and regions[rb]["ok"]):
            continue
        if ra > rb:
            ra, rb, ka, kb = rb, ra, kb, ka
        groups.setdefault((ra, rb), []).append((key, ka, kb))
    out = []
    for (ra, rb), segs in groups.items():
        n1, n2 = tuple(regions[ra]["n"]), tuple(regions[rb]["n"])
        d = norm(cross(n1, n2))
        if length(d) < 1e-9:
            continue
        (i0, j0), ka, kb = segs[0]
        a0 = V[i0]

        def inward(k, n):
            w = sub(V[k], a0)
            w = sub(w, mul(d, dot(w, d)))
            w = sub(w, mul(n, dot(w, n)))
            return norm(w)
        t1, t2 = inward(ka, n1), inward(kb, n2)
        if length(t1) < 0.5 or length(t2) < 0.5:
            continue
        convex = dot(t1, n2) < 0
        L0 = sub(a0, mul(d, dot(a0, d)))
        iv = sorted((min(dot(V[i], d), dot(V[j], d)), max(dot(V[i], d), dot(V[j], d))) for (i, j), _, _ in segs)
        merged = [list(iv[0])]
        for lo, hi in iv[1:]:
            if lo <= merged[-1][1] + 1e-6:
                merged[-1][1] = max(merged[-1][1], hi)
            else:
                merged.append([lo, hi])
        for lo, hi in merged:
            if hi - lo > 1e-6:
                out.append({"kind": "line", "a": add(L0, mul(d, lo)), "b": add(L0, mul(d, hi)),
                            "n1": n1, "n2": n2, "t1": t1, "t2": t2, "convex": convex})
    out += circular_edges(V, T, regions, fregion, feat, around)
    _edge_cache[id(e)] = (e, out)
    return out


def circular_edges(V, T, regions, fregion, feat, around):
    """Bords circulaires entre une face plane et une surface courbe (dessus de cylindre, bord de trou)."""
    rims = {}
    for key in feat:
        tl = around.get(key)
        if not tl or len(tl) != 2:
            continue
        (ta, ka), (tb, kb) = tl
        ra, rb = fregion[ta], fregion[tb]
        oka, okb = regions[ra]["ok"], regions[rb]["ok"]
        if oka and not okb:
            rims.setdefault(ra, []).append((key, ka, tb, kb))
        elif okb and not oka:
            rims.setdefault(rb, []).append((key, kb, ta, ka))
    out = []
    for r, segs in rims.items():
        adj = {}
        for (i, j), *_ in segs:
            adj.setdefault(i, []).append(j)
            adj.setdefault(j, []).append(i)
        seen = set()
        for start in adj:
            if start in seen:
                continue
            comp, stack = [], [start]
            seen.add(start)
            while stack:
                v = stack.pop()
                comp.append(v)
                for nb in adj[v]:
                    if nb not in seen:
                        seen.add(nb)
                        stack.append(nb)
            if len(comp) < 6 or any(len(adj[v]) != 2 for v in comp):
                continue
            pts = [V[v] for v in comp]
            c = centroid(pts)
            rad = [dist(P, c) for P in pts]
            rho = sum(rad) / len(rad)
            if rho < 1e-9 or max(rad) - min(rad) > 1e-3 * rho + 1e-6:
                continue
            n = tuple(regions[r]["n"])
            seg = next(sg for sg in segs if sg[0][0] in adj and sg[0][0] in set(comp))
            (i0, _j0), kp, tc, kc = seg
            P0 = V[i0]
            u = norm(sub(sub(P0, c), mul(n, dot(sub(P0, c), n))))

            def inplane(v):
                return norm(add(mul(u, dot(v, u)), mul(n, dot(v, n))))
            t1 = inplane(sub(V[kp], P0))
            t2 = inplane(sub(V[kc], P0))
            a, b, cc = T[tc]
            n2 = inplane(cross(sub(V[b], V[a]), sub(V[cc], V[a])))
            if length(t1) < 0.5 or length(t2) < 0.5 or length(n2) < 0.5:
                continue
            order, prev, cur = [comp[0]], None, comp[0]
            for _ in range(len(comp) - 1):
                nxt = adj[cur][0] if adj[cur][0] != prev else adj[cur][1]
                order.append(nxt)
                prev, cur = cur, nxt
            loop = [V[v] for v in order]
            out.append({"kind": "circle", "c": c, "n": n, "u": u, "p0": P0, "rho": rho, "segs": len(comp),
                        "loop": loop + [loop[0]], "n1": n, "n2": n2, "t1": t1, "t2": t2,
                        "convex": dot(t1, n2) < 0})
    return out


def edge_polyline(ed):
    return ed["loop"] if ed["kind"] == "circle" else [ed["a"], ed["b"]]


def fillet_section(ed, mode, r):
    """Section (décalages 3D depuis un point de l'arête) du volume de congé ou de chanfrein."""
    t1, t2, n1, n2 = ed["t1"], ed["t2"], ed["n1"], ed["n2"]
    s = 1.0 if ed["convex"] else -1.0
    phi = math.acos(max(-1.0, min(1.0, dot(t1, t2))))
    if phi < 1e-3 or phi > math.pi - 1e-3:
        return None
    m = 1.5 * r + 1e-3
    if mode == "CHAMFER":
        T1, T2, arc = mul(t1, r), mul(t2, r), []
    else:
        k = r / math.tan(phi / 2)
        T1, T2 = mul(t1, k), mul(t2, k)
        c = mul(norm(add(t1, t2)), r / math.sin(phi / 2))
        u0, u1 = norm(sub(T2, c)), norm(sub(T1, c))
        ang = math.acos(max(-1.0, min(1.0, dot(u0, u1))))
        w = norm(sub(u1, mul(u0, dot(u0, u1))))
        N = 16
        arc = [add(c, mul(add(mul(u0, math.cos(ang * i / N)), mul(w, math.sin(ang * i / N))), r))
               for i in range(1, N)]
    return [T1, add(T1, mul(n1, s * m)), add(mul(n1, s * m), mul(n2, s * m)), add(T2, mul(n2, s * m)), T2] + arc


def edge_tool_manifold(ed, mode, r):
    """Volume à retirer (arête saillante) ou à ajouter (rentrante), comme objet Manifold."""
    poly = fillet_section(ed, mode, r)
    if poly is None:
        return None
    if ed["kind"] == "line":
        a, b = ed["a"], ed["b"]
        e, L, ext = norm(sub(b, a)), dist(a, b), 1e-3
        start = sub(a, mul(e, ext))
        return to_manifold(make_ext([add(start, P) for P in poly], e, L + 2 * ext, False))
    c, n, u, P0 = ed["c"], ed["n"], ed["u"], ed["p0"]
    xy = [(dot(sub(add(P0, P), c), u), dot(sub(add(P0, P), c), n)) for P in poly]
    return revolve_xy(xy, c, n, u, 360.0, ed["segs"])


def revolve_xy(xy, o, a, u, deg, segs):
    """Fait tourner un contour 2D (x = distance à l'axe, y = position sur l'axe) autour de l'axe (o, a)."""
    area = sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy)))
    if area < 0:
        xy = xy[::-1]
    w = cross(a, u)
    m = Manifold.revolve(CrossSection([np.array(xy, dtype=float)]), int(segs), float(abs(deg)))
    if deg < 0:
        m = m.rotate((0.0, 0.0, deg))
    M = np.array([[u[0], w[0], a[0], o[0]], [u[1], w[1], a[1], o[1]], [u[2], w[2], a[2], o[2]]], dtype=float)
    m = m.transform(M)
    if m.is_empty():
        raise ValueError("révolution vide")
    return m


def revolve_profile(pts, o, a, deg):
    """Solide de révolution d'un profil fermé autour de l'axe (o, a)."""
    a = norm(a)
    c = centroid(pts)
    rc = sub(sub(c, o), mul(a, dot(sub(c, o), a)))
    if length(rc) < 1e-9:
        raise ValueError("le profil est centré sur l'axe (il le traverse)")
    u = norm(rc)
    w = cross(a, u)
    tol = 1e-6 * max(1.0, length(rc))
    if any(dot(sub(P, o), u) < -tol for P in pts):
        raise ValueError("le profil traverse l'axe de révolution")
    xy = [(math.hypot(dot(sub(P, o), u), dot(sub(P, o), w)), dot(sub(P, o), a)) for P in pts]
    return revolve_xy(xy, o, a, u, deg, 48)


def to_manifold(e):
    V, T = to_indexed(e)
    m = Manifold(Mesh(vert_properties=np.array(V, dtype=np.float32),
                      tri_verts=np.array(T, dtype=np.uint32)))
    if m.status().name != "NoError":
        raise ValueError(f"solide non valide ({m.status().name})")
    return m


def from_manifold(m):
    mm = m.to_mesh()
    return {"type": "solid", "kind": "mesh",
            "v": [[round(float(x), 6) for x in r[:3]] for r in mm.vert_properties],
            "t": [[int(i) for i in t] for t in mm.tri_verts]}


def normalize_entity(e):
    for k in ("p1", "p2", "o", "c"):
        if k in e and len(e[k]) == 2:
            e[k] = [e[k][0], e[k][1], 0.0]
    if "pts" in e:
        e["pts"] = [p if len(p) == 3 else [p[0], p[1], 0.0] for p in e["pts"]]
    if e["type"] == "circle" and "n" not in e:
        e["n"] = [0.0, 0.0, 1.0]
    return e


# ================================================================ document

class Document:
    def __init__(self):
        self.reset()

    def reset(self):
        self.entities = []
        self.layers = {"0": "#ffffff", "Solides": "#7fb3e6", "Murs": "#ff6464",
                       "Cotes": "#40d0ff", "Axes": "#ffd040"}
        self.current_layer = "0"
        self.undo_stack = []
        self.path = None
        self.dirty = False
        self.plan = {}

    def state(self):
        return json.dumps({"layers": self.layers, "entities": self.entities})

    def snapshot(self):
        self.undo_stack.append(self.state())
        del self.undo_stack[:-100]

    def undo(self):
        if not self.undo_stack:
            return False
        d = json.loads(self.undo_stack.pop())
        self.layers, self.entities = d["layers"], d["entities"]
        if self.current_layer not in self.layers:
            self.current_layer = "0"
        return True

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"format": "MiniCAD", "version": 2, "layers": self.layers,
                       "entities": self.entities, "plan": self.plan}, f)
        self.path, self.dirty = path, False

    def load(self, path):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        self.reset()
        self.layers = d.get("layers") or self.layers
        self.entities = [normalize_entity(e) for e in d.get("entities", [])]
        self.plan = d.get("plan") or {}
        self.path = path


# ================================================================ exports

def to_aci(hexcolor):
    c = QColor(hexcolor)
    h, s, v = c.hsvHue(), c.hsvSaturationF(), c.valueF()
    if s < 0.25 or h < 0:
        return 7 if v > 0.6 else 8
    hues = {1: 0, 2: 60, 3: 120, 4: 180, 5: 240, 6: 300}
    return min(hues, key=lambda k: min(abs(h - hues[k]), 360 - abs(h - hues[k])))


def export_dxf(doc, path):
    out = []

    def w(code, val):
        out.append(f"{code}\n{val:.6f}" if isinstance(val, float) else f"{code}\n{val}")

    def xyz(i, P):
        w(10 + i, float(P[0])); w(20 + i, float(P[1])); w(30 + i, float(P[2]))

    def common(layer):
        w(8, layer)
        w(62, to_aci(doc.layers.get(layer, "#ffffff")))

    def line(a, b, layer):
        w(0, "LINE"); common(layer); xyz(0, a); xyz(1, b)

    def poly3d(pts, closed, layer):
        w(0, "POLYLINE"); common(layer); w(66, 1); xyz(0, (0.0, 0.0, 0.0))
        w(70, 8 | (1 if closed else 0))
        for P in pts:
            w(0, "VERTEX"); w(8, layer); xyz(0, P); w(70, 32)
        w(0, "SEQEND"); w(8, layer)

    w(0, "SECTION"); w(2, "ENTITIES")
    for e in doc.entities:
        layer, t = e.get("layer", "0"), e["type"]
        if t == "line":
            line(e["p1"], e["p2"], layer)
        elif t == "pline":
            poly3d(e["pts"], e.get("closed"), layer)
        elif t == "circle":
            if abs(e["n"][2]) > 0.999:
                w(0, "CIRCLE"); common(layer); xyz(0, e["c"]); w(40, float(e["r"]))
            else:
                poly3d(circle_pts(tuple(e["c"]), e["r"], tuple(e["n"]), 64), True, layer)
        elif t == "dim":
            a, b, wn, wl, L = dim_points(e)
            for s0, s1 in entity_wire(e):
                line(s0, s1, layer)
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            if ang > 90 or ang <= -90:
                ang += 180
            mid = mul(add(a, b), 0.5)
            w(0, "TEXT"); common(layer); xyz(0, mid); w(40, float(e.get("h", DIM_TEXT_H)))
            w(1, dim_label(e, L)); w(50, float(ang)); w(72, 1); xyz(1, mid)
        elif t == "text":
            lines, _ = text_layout(e)
            u, v = text_axes(e)
            for ln, x, y in lines:
                if ln.strip():
                    P = add(tuple(e["p"]), add(mul(u, x), mul(v, y)))
                    w(0, "TEXT"); common(layer); xyz(0, P); w(40, float(e["h"]))
                    w(1, ln); w(50, float(e.get("rot", 0.0)))
        elif t == "solid":
            for A, B, C in solid_triangles(e):
                w(0, "3DFACE"); common(layer)
                xyz(0, A); xyz(1, B); xyz(2, C); xyz(3, C)
    w(0, "ENDSEC"); w(0, "EOF")
    with open(path, "w", encoding="ascii", errors="replace") as f:
        f.write("\n".join(out) + "\n")


# ---------------------------------------------------------------- DWG (ODA File Converter, optionnel)

ODA_URL = "https://www.opendesign.com/guestfiles/oda_file_converter"
ODA_DEFAULT = r"C:\Program Files\ODA\ODAFileConverter\ODAFileConverter.exe"


def settings():
    from PySide6.QtCore import QSettings
    return QSettings("MiniCAD", "MiniCAD3D")


def dwg_config():
    """(activé, chemin du convertisseur) tels qu'enregistrés dans les options."""
    st = settings()
    enabled = str(st.value("dwg/enabled", "false")).lower() == "true"
    path = str(st.value("dwg/odafc_path", "") or "")
    if not path:
        import glob
        found = sorted(glob.glob(r"C:\Program Files\ODA\ODAFileConverter*\ODAFileConverter.exe"))
        path = found[-1] if found else (ODA_DEFAULT if sys.platform == "win32" else "")
    return enabled, path


def odafc_ready():
    """Prépare ezdxf pour l'ODA File Converter. Renvoie (module odafc, None) ou (None, message d'erreur)."""
    enabled, path = dwg_config()
    if not enabled:
        return None, ("La prise en charge du DWG est désactivée.\n\nActivez-la dans Fichier > Options DWG, "
                      "uniquement si votre entreprise a le droit d'utiliser l'ODA File Converter.")
    try:
        import ezdxf
        from ezdxf.addons import odafc
    except ImportError:
        return None, "Le module ezdxf est nécessaire :\n  pip install ezdxf"
    if path:
        key = "win_exec_path" if sys.platform == "win32" else "unix_exec_path"
        ezdxf.options.set("odafc-addon", key, path)
    if not odafc.is_installed():
        return None, ("ODA File Converter introuvable" + (f" :\n{path}" if path else ".") +
                      f"\n\nInstallez-le ({ODA_URL}) puis indiquez son emplacement dans Fichier > Options DWG.")
    return odafc, None


def import_dxf_file(doc, path):
    """Ajoute au dessin les objets d'un fichier DXF ou DWG. Renvoie (nombre, ignorés, calques ajoutés)."""
    import ezdxf
    from ezdxf import path as dxfpath, recover
    from ezdxf.colors import aci2rgb
    if path.lower().endswith(".dwg"):
        odafc, err = odafc_ready()
        if odafc is None:
            raise RuntimeError(err)
        dxf = odafc.readfile(path)
    else:
        try:
            dxf = ezdxf.readfile(path)
        except Exception:
            dxf, _ = recover.readfile(path)
    new, skipped, added_layers = [], {}, 0
    faces3d = {}
    before = doc.state()

    def layer_of(ent):
        nonlocal added_layers
        name = ent.dxf.get("layer", "0") or "0"
        if name not in doc.layers:
            color = "#ffffff"
            try:
                lay = dxf.layers.get(name)
                aci = abs(lay.color)
                if lay.rgb is not None:
                    color = "#%02x%02x%02x" % tuple(lay.rgb)
                elif aci not in (0, 7, 256):
                    color = "#%02x%02x%02x" % tuple(aci2rgb(aci))
            except Exception:
                pass
            doc.layers[name] = color
            added_layers += 1
        return name

    def v3(v):
        return [float(v[0]), float(v[1]), float(v[2])]

    def clean_text(txt):
        return txt.replace("%%c", "Ø").replace("%%C", "Ø").replace("%%d", "°").replace("%%D", "°") \
                  .replace("%%p", "±").replace("%%P", "±")

    def add_text(layer, p, h, txt, rot, al, va):
        txt = clean_text(txt).strip("\n")
        if txt.strip() and h > 0:
            new.append({"type": "text", "p": v3(p), "h": float(h), "s": txt, "rot": float(rot),
                        "al": al, "va": va, "layer": layer})

    def import_dimension(ent, layer, depth):
        subs = []
        try:
            subs = list(ent.virtual_entities())
        except Exception:
            pass
        txt, th = None, None
        for ve in subs:
            vt = ve.dxftype()
            if vt == "MTEXT":
                txt, th = " ".join(clean_text(ve.plain_text()).split()), float(ve.dxf.char_height)
            elif vt == "TEXT":
                txt, th = clean_text(ve.plain_text()).strip(), float(ve.dxf.height)
        dt = ent.dimtype
        d, prefix = None, ""
        dp = ent.dxf.get("defpoint")
        if dt in (0, 1):
            d = {"type": "dim", "p1": v3(ent.dxf.defpoint2), "p2": v3(ent.dxf.defpoint3), "o": v3(dp)}
            if dt == 0:
                ang = math.radians(ent.dxf.get("angle", 0.0))
                d["dir"] = [math.cos(ang), math.sin(ang), 0.0]
        elif dt in (3, 4):
            p2 = v3(ent.dxf.defpoint4)
            d = {"type": "dim", "p1": v3(dp), "p2": p2, "o": list(mul(add(tuple(v3(dp)), tuple(p2)), 0.5))}
            prefix = "Ø" if dt == 3 else "R"
            if dt == 4:
                d["one"] = True
        L = dim_points(d)[4] if d else 0.0
        if d is None or L < 1e-9:
            # cotes d'angle, ordonnées… : reprises telles qu'elles sont dessinées dans le fichier
            if not subs:
                return False
            for ve in subs:
                handle(ve, depth + 1, layer)
            return True
        if txt is None:
            raw = ent.dxf.get("text", "")
            if raw not in ("", "<>"):
                try:
                    from ezdxf.tools.text import plain_mtext
                    raw = plain_mtext(raw)
                except Exception:
                    pass
                txt = clean_text(raw.replace("<>", prefix + fmt_len(L)))
            elif prefix:
                txt = prefix + fmt_len(L)
        if txt and txt.replace(",", ".") != fmt_len(L):
            d["txt"] = txt
        if th is None:
            try:
                st = ent.get_dim_style()
                th = float(st.dxf.get("dimtxt", 2.5)) * (float(st.dxf.get("dimscale", 1.0)) or 1.0)
            except Exception:
                th = DIM_TEXT_H
        d["h"] = th
        d["layer"] = layer
        new.append(d)
        return True

    def handle(ent, depth=0, inherit=None):
        t = ent.dxftype()
        try:
            if t == "POINT":
                return
            own = ent.dxf.get("layer", "0") or "0"
            layer = inherit if (inherit and own == "0") else layer_of(ent)
            if t in ("DIMENSION", "ARC_DIMENSION", "LARGE_RADIAL_DIMENSION"):
                if import_dimension(ent, layer, depth):
                    return
            if t in ("TEXT", "ATTRIB", "ATTDEF"):
                if t != "TEXT" and getattr(ent, "is_invisible", False):
                    return
                al, p1, _p2 = ent.get_placement()
                name = al.name
                hal = "r" if "RIGHT" in name else ("c" if ("CENTER" in name or name == "MIDDLE") else "l")
                va = "t" if name.startswith("TOP") else ("m" if "MIDDLE" in name else "b")
                add_text(layer, p1, ent.dxf.height, ent.plain_text(), ent.dxf.get("rotation", 0.0), hal, va)
                return
            if t == "MTEXT":
                ap = int(ent.dxf.get("attachment_point", 1))
                add_text(layer, ent.dxf.insert, ent.dxf.char_height, ent.plain_text(), ent.get_rotation(),
                         "lcr"[(ap - 1) % 3], "tmb"[min(2, (ap - 1) // 3)])
                return
            if t == "LEADER":
                pts = [v3(v) for v in ent.vertices]
                if len(pts) >= 2:
                    new.append({"type": "pline", "pts": pts, "closed": False, "layer": layer})
                return
            if t in ("SOLID", "TRACE"):
                raw = [v3(ent.dxf.get(k)) for k in ("vtx0", "vtx1", "vtx3", "vtx2")]
                pts = []
                for P in raw:
                    if all(dist(tuple(P), tuple(Q)) > 1e-9 for Q in pts):
                        pts.append(P)
                if len(pts) >= 3:
                    new.append({"type": "pline", "pts": pts, "closed": True, "layer": layer})
                return
            if t == "3DFACE":
                vs = [v3(ent.dxf.get(k)) for k in ("vtx0", "vtx1", "vtx2", "vtx3")]
                tris = faces3d.setdefault(layer, [])
                tris.append(vs[:3])
                if dist(tuple(vs[3]), tuple(vs[2])) > 1e-9:
                    tris.append([vs[0], vs[2], vs[3]])
                return
            if t == "INSERT" and depth < 8:
                for sub_ent in ent.virtual_entities():
                    handle(sub_ent, depth + 1, layer)
                for att in ent.attribs:
                    handle(att, depth + 1, layer)
                return
            if t == "LINE":
                new.append({"type": "line", "p1": v3(ent.dxf.start), "p2": v3(ent.dxf.end), "layer": layer})
                return
            if t == "CIRCLE":
                c = ent.ocs().to_wcs(ent.dxf.center)
                n = v3(ent.dxf.get("extrusion", (0, 0, 1)))
                new.append({"type": "circle", "c": v3(c), "r": float(ent.dxf.radius), "n": list(norm(tuple(n))),
                            "layer": layer})
                return
            if t in ("LWPOLYLINE", "POLYLINE", "ARC", "ELLIPSE", "SPLINE"):
                if t == "POLYLINE" and (ent.is_poly_face_mesh or ent.is_polygon_mesh):
                    skipped["maillage"] = skipped.get("maillage", 0) + 1
                    return
                pts = [v3(v) for v in dxfpath.make_path(ent).flattening(0.05)]
                clean = []
                for P in pts:
                    if not clean or dist(tuple(P), tuple(clean[-1])) > 1e-9:
                        clean.append(P)
                closed = len(clean) > 2 and dist(tuple(clean[0]), tuple(clean[-1])) < 1e-6
                if closed:
                    clean.pop()
                if len(clean) >= 2:
                    new.append({"type": "pline", "pts": clean, "closed": closed, "layer": layer})
                return
            if depth < 8 and t in ("MULTILEADER", "MLEADER", "ACAD_TABLE", "MLINE") \
                    and hasattr(ent, "virtual_entities"):
                subs = list(ent.virtual_entities())
                if subs:
                    for ve in subs:
                        handle(ve, depth + 1, layer)
                    return
        except Exception:
            pass
        skipped[t] = skipped.get(t, 0) + 1

    for ent in dxf.modelspace():
        handle(ent)
    for layer, tris in faces3d.items():
        solid = faces_to_solid(tris)
        if solid is not None:
            solid["layer"] = layer
            new.append(solid)
        else:
            skipped["3DFACE"] = skipped.get("3DFACE", 0) + len(tris)
    if new:
        doc.undo_stack.append(before)
        doc.entities.extend(new)
    return len(new), skipped, added_layers


def faces_to_solid(tris):
    """Faces 3D d'un calque → solide, si elles forment un volume fermé (sinon None)."""
    if not HAS_MANIFOLD:
        return None
    V, T, idx = [], [], {}
    for tri in tris:
        ids = []
        for P in tri:
            k = (round(P[0], 6), round(P[1], 6), round(P[2], 6))
            if k not in idx:
                idx[k] = len(V)
                V.append(P)
            ids.append(idx[k])
        if len(set(ids)) == 3:
            T.append(ids)
    if len(T) < 4:
        return None
    try:
        m = Manifold(Mesh(vert_properties=np.array(V, dtype=np.float32), tri_verts=np.array(T, dtype=np.uint32)))
        if m.status().name != "NoError" or m.is_empty():
            return None
        if m.volume() < 0:
            return None
        return from_manifold(m)
    except Exception:
        return None


def export_dwg_file(doc, path):
    """Exporte le dessin en DWG (AutoCAD 2018) via l'ODA File Converter."""
    import ezdxf
    import tempfile
    import os
    odafc, err = odafc_ready()
    if odafc is None:
        raise RuntimeError(err)
    fd, tmp = tempfile.mkstemp(suffix=".dxf")
    os.close(fd)
    try:
        export_dxf(doc, tmp)
        odafc.export_dwg(ezdxf.readfile(tmp), path, version="R2018", replace=True)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    if not os.path.exists(path):
        raise RuntimeError("le convertisseur n'a pas produit de fichier DWG")


def export_stl(doc, path):
    lines, count = ["solid minicad"], 0
    for e in doc.entities:
        if e["type"] != "solid":
            continue
        for A, B, C in solid_triangles(e):
            n = norm(cross(sub(B, A), sub(C, A)))
            lines.append(f"facet normal {n[0]:.6e} {n[1]:.6e} {n[2]:.6e}\n outer loop")
            for P in (A, B, C):
                lines.append(f"  vertex {P[0]:.6e} {P[1]:.6e} {P[2]:.6e}")
            lines.append(" endloop\nendfacet")
            count += 1
    lines.append("endsolid minicad")
    if count:
        with open(path, "w", encoding="ascii") as f:
            f.write("\n".join(lines) + "\n")
    return count


# ================================================================ zone 3D

GL_DEPTH_BUFFER_BIT, GL_COLOR_BUFFER_BIT = 0x0100, 0x4000
GL_LINES, GL_TRIANGLES = 0x0001, 0x0004
GL_DEPTH_TEST, GL_LEQUAL, GL_FLOAT = 0x0B71, 0x0203, 0x1406
GL_POLYGON_OFFSET_FILL, GL_MULTISAMPLE, GL_BLEND = 0x8037, 0x809D, 0x0BE2

VERT_TRI = """#version 120
attribute vec3 a_pos; attribute vec3 a_nrm; attribute vec3 a_col;
uniform mat4 u_mvp; uniform vec3 u_light;
varying vec3 v_col;
void main() {
    gl_Position = u_mvp * vec4(a_pos, 1.0);
    float k = 0.30 + 0.70 * max(dot(normalize(a_nrm), u_light), 0.0);
    v_col = a_col * k;
}"""
VERT_LINE = """#version 120
attribute vec3 a_pos; attribute vec3 a_col;
uniform mat4 u_mvp;
varying vec3 v_col;
void main() { gl_Position = u_mvp * vec4(a_pos, 1.0); v_col = a_col; }"""
FRAG = """#version 120
varying vec3 v_col;
void main() { gl_FragColor = vec4(v_col, 1.0); }"""

DUCS_TOOLS = {"LINE", "PLINE", "RECT", "CIRCLE", "DIM", "BOX", "CYL", "CONE", "SPHERE"}


def rgbf(c):
    return (c.redF(), c.greenF(), c.blueF())


class CanvasLogic:
    """Toute la logique de la zone 3D (caméra, commandes, sélection), commune aux deux rendus."""

    def init_logic(self, win):
        self.win = win
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.BlankCursor)
        self.setMinimumSize(400, 300)

        self.s = 4.0
        self.T = (0.0, 0.0, 0.0)
        self.yaw, self.pitch = -90.0, 90.0
        self.view_name = "Dessus"
        self.update_view()
        self._placed = False

        self.elev = 0.0
        self.grid_step, self.snap_step = 10.0, 5.0
        self.grid_on, self.snap_on = True, False
        self.ortho_on, self.osnap_on = False, True
        self.ducs_on = True
        self.shaded = True

        self.mouse = QPointF(-100, -100)
        self.mouse_in = False
        self.cursor_w = (0.0, 0.0, 0.0)
        self.snap_pt = self.snap_kind = None
        self.hover = None

        self.tool = None
        self.step = 0
        self.pts, self.vals = [], []
        self.plane = None
        self.selecting = False
        self.sub_phase = 0
        self.keep = set()
        self.profiles = []
        self.pp = None
        self.edge_sel, self.edge_hover = [], None
        self.fillet_r, self.chamfer_d = 5.0, 5.0
        self.arr = {"cols": 3, "rows": 2, "dx": None, "dy": None, "n": 6, "ang": 360.0, "center": None}
        self.last_point = None
        self.last_cmd = None
        self.selection = set()
        self.drag, self.drag_last = None, None
        self.box_start = self.box_end = None

        self.scene_ver = 0
        self._ray_ver = -1
        self._ray = None

    @property
    def doc(self):
        return self.win.doc

    def scene_changed(self):
        self.scene_ver += 1
        self.hover = None
        self.update()

    # ---------------------------------------------------- caméra
    def update_view(self):
        a, b = math.radians(self.yaw), math.radians(self.pitch)
        self.D = (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))
        self.R = (-math.sin(a), math.cos(a), 0.0)
        self.U = cross(self.D, self.R)

    def proj(self, P):
        r = sub(P, self.T)
        return QPointF(self.width() / 2 + self.s * dot(r, self.R),
                       self.height() / 2 - self.s * dot(r, self.U))

    def depth(self, P):
        return dot(sub(P, self.T), self.D)

    def screen_to_viewplane(self, q):
        u = (q.x() - self.width() / 2) / self.s
        v = (self.height() / 2 - q.y()) / self.s
        return add(self.T, add(mul(self.R, u), mul(self.U, v)))

    def horizontal_view(self):
        return abs(self.D[2]) > 0.2

    def default_plane(self):
        if self.horizontal_view():
            return (EX, EY, EZ, (0.0, 0.0, self.elev))
        u = norm((self.R[0], self.R[1], 0.0))
        return (u, EZ, cross(u, EZ), self.T)

    def current_plane(self):
        return self.plane if self.plane is not None else self.default_plane()

    def unproject(self, q):
        u, v, n, o = self.current_plane()
        O = self.screen_to_viewplane(q)
        den = dot(n, self.D)
        if abs(den) < 1e-6:
            return O
        return sub(O, mul(self.D, (dot(n, O) - dot(n, o)) / den))

    def home(self):
        self.s = 4.0
        if self.pitch < 89.9:
            self.T = (40.0, 40.0, 0.0)
            return
        self.T = add(mul(self.R, (self.width() / 2 - 60) / self.s),
                     mul(self.U, (self.height() / 2 - 60) / self.s))

    def set_view(self, key):
        self.yaw, self.pitch, self.view_name = VIEWS[key]
        self.update_view()
        self.zoom_extents()
        self.win.update_status()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        if not self._placed:
            self._placed = True
            self.home()

    # ---------------------------------------------------- lancer de rayon (faces sous la souris)
    def ray_data(self):
        if self._ray_ver == self.scene_ver:
            return self._ray
        self._ray_ver = self.scene_ver
        self._ray = None
        if not HAS_NP:
            return None
        tris, owner, face = [], [], []
        for i, e in enumerate(self.doc.entities):
            if e["type"] != "solid":
                continue
            for fi, tl in enumerate(solid_data(e)["ftris"]):
                for tri, _ in tl:
                    tris.append(tri)
                    owner.append(i)
                    face.append(fi)
        if tris:
            A = np.array(tris, dtype=float)
            V0 = A[:, 0]
            self._ray = (V0, A[:, 1] - V0, A[:, 2] - V0, np.array(owner), np.array(face))
        return self._ray

    def ray_hit(self, q):
        """Face visible sous le point écran q : (entité, face, point 3D) ou None."""
        data = self.ray_data()
        if data is None:
            return None
        V0, E1, E2, owner, face = data
        O = np.array(self.screen_to_viewplane(q))
        d = -np.array(self.D)
        p = np.cross(d, E2)
        det = (E1 * p).sum(1)
        good = np.abs(det) > 1e-12
        inv = np.where(good, 1.0 / np.where(good, det, 1.0), 0.0)
        s = O - V0
        u = (s * p).sum(1) * inv
        qv = np.cross(s, E1)
        v = (qv @ d) * inv
        t = (E2 * qv).sum(1) * inv
        m = good & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        if not m.any():
            return None
        idx = np.nonzero(m)[0]
        k = idx[np.argmin(t[idx])]
        X = O + d * t[k]
        return int(owner[k]), int(face[k]), (float(X[0]), float(X[1]), float(X[2]))

    def face_under(self, q):
        hit = self.ray_hit(q)
        if hit is None:
            return None
        i, fi, X = hit
        sd = solid_data(self.doc.entities[i])
        r = sd["fregion"][fi]
        if not sd["regions"][r]["ok"]:
            return None
        return (i, r, X)

    def point_visible(self, P):
        """En mode ombré, un point caché derrière une face n'est pas accrochable."""
        if not self.shaded:
            return True
        hit = self.ray_hit(self.proj(P))
        if hit is None:
            return True
        return self.depth(P) >= self.depth(hit[2]) - max(1e-6, 3.0 / self.s)

    def ducs_active(self):
        return (self.ducs_on and self.tool in DUCS_TOOLS and not self.selecting
                and self.plane is None and not self.pts)

    # ---------------------------------------------------- accrochage
    def is_height_step(self):
        return (self.tool in ("BOX", "CYL", "CONE") and self.step == 2) or \
               (self.tool == "EXT" and not self.selecting) or \
               (self.tool == "PRESSPULL" and self.step == 1)

    def hover_wanted(self):
        return self.ducs_active() or (self.tool == "PRESSPULL" and self.step == 0)

    def compute_cursor(self, q):
        self.snap_pt = self.snap_kind = None
        height = self.is_height_step()
        if self.osnap_on:
            best = None
            cands = [k for e in self.doc.entities for k in entity_snap_points(e)]
            if not height:
                cands += [("end", p) for p in self.pts]
            near = []
            for kind, pt in cands:
                s = self.proj(pt)
                d2 = (s.x() - q.x()) ** 2 + (s.y() - q.y()) ** 2
                if d2 < 144:
                    near.append((d2, pt, kind))
            near.sort(key=lambda it: it[0])
            for d2, pt, kind in near:
                if self.point_visible(pt):
                    best = (d2, pt, kind)
                    break
            if best:
                self.snap_pt, self.snap_kind = tuple(best[1]), best[2]
                return self.snap_pt
        if self.hover is not None:
            return self.hover[2]
        w = self.unproject(q)
        u, v, n, o = self.current_plane()
        if self.snap_on:
            st = self.snap_step
            if self.plane is None or abs(abs(n[2]) - 1) < 1e-9 or max(abs(c) for c in n) > 0.999999:
                w = tuple(round(w[i] / st) * st if abs(n[i]) < 0.01 else w[i] for i in range(3))
            else:
                d = sub(w, o)
                w = add(o, add(mul(u, round(dot(d, u) / st) * st), mul(v, round(dot(d, v) / st) * st)))
        base = self.pts[-1] if self.pts else None
        if self.ortho_on and base is not None and self.tool not in ("RECT", "BOX") and not height:
            d = sub(w, base)
            axes = (u, v, n)
            k = max(range(3), key=lambda i: abs(dot(d, axes[i])))
            w = add(base, mul(axes[k], dot(d, axes[k])))
        return w

    def height_ref(self):
        if self.tool == "PRESSPULL":
            return self.pp["X"], self.pp["n"]
        n = self.current_plane()[2]
        if self.tool == "BOX":
            return centroid(self.vals[0]), n
        if self.tool in ("CYL", "CONE"):
            return self.pts[0], n
        pts, n, _ = self.profile_data(self.doc.entities[self.profiles[0]])
        return centroid(pts), n

    def cur_height(self, q):
        base, n = self.height_ref()
        if self.snap_pt is not None:
            return dot(sub(self.snap_pt, base), n)
        b, z = self.proj(base), self.proj(add(base, n))
        zx, zy = z.x() - b.x(), z.y() - b.y()
        L2 = zx * zx + zy * zy
        if L2 < (0.15 * self.s) ** 2:
            return None
        h = ((q.x() - b.x()) * zx + (q.y() - b.y()) * zy) / L2
        if self.snap_on:
            h = round(h / self.snap_step) * self.snap_step
        return h

    # ---------------------------------------------------- souris / clavier
    def mousePressEvent(self, ev):
        pos = ev.position()
        mods = ev.modifiers()
        if ev.button() == Qt.MiddleButton:
            self.drag = "orbit" if mods & Qt.ShiftModifier else "pan"
            self.drag_last = pos
            return
        if ev.button() == Qt.LeftButton and mods & Qt.ControlModifier:
            self.drag, self.drag_last = "orbit", pos
            return
        if ev.button() == Qt.RightButton:
            self.finish()
            return
        if ev.button() != Qt.LeftButton:
            return
        self.setFocus()
        if self.tool in ("FILLET", "CHAMFER"):
            hit = self.edge_under(pos)
            if hit is None:
                self.win.log("Cliquez près d'une arête droite d'un solide (entre deux faces planes).")
            elif hit in self.edge_sel:
                self.edge_sel.remove(hit)
            else:
                self.edge_sel.append(hit)
            self.prompt()
            self.update()
            return
        if self.tool and not self.selecting:
            if self.is_height_step():
                self.compute_cursor(pos)
                h = self.cur_height(pos)
                if h is None:
                    self.win.log("Vue de dessus : tapez la hauteur, ou passez en vue ISO.")
                else:
                    self.apply_height(h)
            else:
                self.hover = self.face_under(pos) if self.hover_wanted() else None
                self.add_point(self.compute_cursor(pos))
            return
        idx = self.pick(pos)
        if idx is not None:
            if mods & Qt.ShiftModifier:
                self.selection.discard(idx)
            else:
                self.selection.add(idx)
        else:
            self.box_start = self.box_end = pos
        self.update()
        self.win.update_status()

    def mouseMoveEvent(self, ev):
        pos = ev.position()
        if self.drag:
            dx, dy = pos.x() - self.drag_last.x(), pos.y() - self.drag_last.y()
            self.drag_last = pos
            if self.drag == "pan":
                self.T = add(sub(self.T, mul(self.R, dx / self.s)), mul(self.U, dy / self.s))
            else:
                self.yaw -= dx * 0.4
                self.pitch = max(-90.0, min(90.0, self.pitch + dy * 0.4))
                self.view_name = "Orbite"
                self.update_view()
        self.mouse, self.mouse_in = pos, True
        self.hover = self.face_under(pos) if (self.hover_wanted() and not self.drag) else None
        self.edge_hover = self.edge_under(pos) if (self.tool in ("FILLET", "CHAMFER") and not self.drag) else None
        self.cursor_w = self.compute_cursor(pos)
        if self.box_start is not None:
            self.box_end = pos
        self.win.update_status()
        self.update()

    def mouseReleaseEvent(self, ev):
        if self.drag:
            self.drag = None
            return
        if ev.button() != Qt.LeftButton or self.box_start is None:
            return
        a, b = self.box_start, self.box_end
        shift = bool(ev.modifiers() & Qt.ShiftModifier)
        if (b - a).manhattanLength() > 4:
            rect = QRectF(a, b).normalized()
            crossing = b.x() < a.x()
            for i, e in enumerate(self.doc.entities):
                pts = [self.proj(P) for pl in entity_wire(e) for P in pl]
                if not pts:
                    continue
                bb = QRectF(QPointF(min(p.x() for p in pts), min(p.y() for p in pts)),
                            QPointF(max(p.x() for p in pts), max(p.y() for p in pts)))
                hit = (rect.intersects(bb) or rect.contains(bb)) if crossing else rect.contains(bb)
                if hit:
                    (self.selection.discard if shift else self.selection.add)(i)
        elif not shift:
            self.selection.clear()
        self.box_start = self.box_end = None
        self.win.update_status()
        self.update()

    def leaveEvent(self, ev):
        self.mouse_in = False
        self.hover = None
        self.update()

    def wheelEvent(self, ev):
        q = ev.position()
        P = self.screen_to_viewplane(q)
        self.s = max(1e-4, min(1e4, self.s * 1.2 ** (ev.angleDelta().y() / 120)))
        u = (q.x() - self.width() / 2) / self.s
        v = (self.height() / 2 - q.y()) / self.s
        self.T = sub(P, add(mul(self.R, u), mul(self.U, v)))
        self.update()

    def keyPressEvent(self, ev):
        k = ev.key()
        if k == Qt.Key_Escape:
            self.cancel()
        elif k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.win.submit("")
        elif k == Qt.Key_Delete:
            if self.selection:
                self.erase_selection()
        elif ev.text() and ev.text().isprintable() and not (
                ev.modifiers() & (Qt.ControlModifier | Qt.AltModifier)):
            self.win.cmd.setFocus()
            self.win.cmd.insert(ev.text())
        else:
            super().keyPressEvent(ev)

    # ---------------------------------------------------- sélection
    def edge_dist(self, e, q):
        best = 1e18
        if e["type"] == "text" and QPolygonF([self.proj(P) for P in text_box(e)]).containsPoint(q, Qt.OddEvenFill):
            return 0.0
        for pl in entity_wire(e):
            sp = [self.proj(P) for P in pl]
            for a, b in zip(sp, sp[1:]):
                best = min(best, seg_dist2d(q, a, b))
        return best

    def pick(self, q):
        best = None
        for i, e in enumerate(self.doc.entities):
            if self.shaded and e["type"] == "solid":
                continue
            d = self.edge_dist(e, q)
            if d < 6 and (best is None or d < best[0]):
                best = (d, i)
        if best:
            return best[1]
        if self.shaded:
            hit = self.ray_hit(q)
            if hit is not None:
                return hit[0]
            if not HAS_NP:
                for i, e in enumerate(self.doc.entities):
                    if e["type"] == "solid" and self.edge_dist(e, q) < 6:
                        return i
        return None

    def erase_selection(self):
        if not self.selection:
            return
        self.doc.snapshot()
        n = len(self.selection)
        self.doc.entities = [e for i, e in enumerate(self.doc.entities) if i not in self.selection]
        self.selection.clear()
        self.win.log(f"{n} objet(s) effacé(s).")
        self.win.changed()

    # ---------------------------------------------------- commandes
    def start(self, cmd):
        self.end_tool(silent=True)
        if cmd == "HELP":
            self.win.log(HELP_TEXT)
            return
        if cmd in VIEWS:
            self.set_view(cmd)
            return
        if cmd in ("SHADE", "WIRE"):
            self.win.shade_act.setChecked(cmd == "SHADE")
            return
        self.last_cmd = cmd
        if cmd == "UNDO":
            self.win.undo()
            return
        if cmd == "ZOOMEXT":
            self.zoom_extents()
            return
        if cmd == "IMPORT":
            self.win.import_dxf()
            return
        if cmd == "PLAN":
            self.win.open_plan()
            return
        if cmd in ("FILLET", "CHAMFER") and not HAS_MANIFOLD:
            self.win.log("Congés/chanfreins indisponibles : tapez  pip install numpy manifold3d")
            return
        self.tool, self.step, self.pts, self.vals = cmd, 0, [], []
        if cmd in NEEDS_SEL:
            if cmd == "SUB":
                if self.selection:
                    self.keep = set(self.selection)
                    self.selection.clear()
                    self.sub_phase = 2
                else:
                    self.sub_phase = 1
                self.selecting = True
            elif self.selection:
                self.objects_chosen()
                return
            else:
                self.selecting = True
        self.prompt()
        self.update()

    def array_prompt(self):
        a = self.arr
        if self.tool == "ARRAYRECT":
            txt = [f"Nombre de colonnes <{a['cols']}> :", f"Nombre de rangées <{a['rows']}> :",
                   f"Espacement entre colonnes (X) <{fmt_len(a['dx'])}> :",
                   f"Espacement entre rangées (Y) <{fmt_len(a['dy'])}> :"][self.step]
        else:
            txt = ["Centre du réseau (cliquez ou tapez x,y) :", f"Nombre d'éléments <{a['n']}> :",
                   f"Angle à remplir en degrés <{fmt_len(a['ang'])}> :"][self.step]
        self.win.set_prompt(f"{NAMES[self.tool]} — {txt}")

    def prompt(self):
        if not self.tool:
            return
        if self.tool in ARRAY_TOOLS and not self.selecting:
            self.array_prompt()
            return
        if self.tool in ("FILLET", "CHAMFER"):
            val = self.fillet_r if self.tool == "FILLET" else self.chamfer_d
            what = "rayon" if self.tool == "FILLET" else "distance"
            self.win.set_prompt(f"{NAMES[self.tool]} — Cliquez les arêtes ({len(self.edge_sel)} choisie(s), "
                                f"{what} = {fmt_len(val)} ; tapez une valeur pour le changer, Entrée pour appliquer) :")
            return
        if self.selecting:
            txt = ("Solides à soustraire (Entrée pour valider) :" if self.tool == "SUB" and self.sub_phase == 2
                   else "Solides à conserver (Entrée pour valider) :" if self.tool == "SUB"
                   else "Choix des objets (clic ou cadre, Entrée pour valider) :")
        else:
            lst = PROMPTS[self.tool]
            txt = lst[min(self.step, len(lst) - 1)]
        self.win.set_prompt(f"{NAMES[self.tool]} — {txt}")

    def objects_chosen(self):
        t = self.tool
        if not self.selection:
            self.win.log("Aucun objet sélectionné.")
            self.end_tool()
            return
        self.selecting = False
        if t == "ERASE":
            self.erase_selection()
            self.end_tool()
        elif t in ("UNION", "INTER"):
            self.do_bool(t)
        elif t == "SUB":
            if self.sub_phase == 1:
                self.keep = set(self.selection)
                self.selection.clear()
                self.sub_phase = 2
                self.selecting = True
                self.prompt()
            else:
                self.do_sub()
        elif t in ARRAY_TOOLS:
            pts = [P for i in self.selection for pl in entity_wire(self.doc.entities[i]) for P in pl]
            if not pts:
                pts = [P for i in self.selection if self.doc.entities[i]["type"] == "solid"
                       for f, _ in solid_data(self.doc.entities[i])["faces"] for P in f]
            w = max(P[0] for P in pts) - min(P[0] for P in pts) if pts else 10.0
            h = max(P[1] for P in pts) - min(P[1] for P in pts) if pts else 10.0
            self.arr["dx"] = round(max(w * 1.5, 10.0), 3)
            self.arr["dy"] = round(max(h * 1.5, 10.0), 3)
            self.step = 0
            self.prompt()
        elif t in ("EXT", "REVOLVE"):
            self.profiles = [i for i in sorted(self.selection) if is_profile(self.doc.entities[i])]
            if not self.profiles:
                self.win.log(f"{NAMES[t]} : sélectionnez des rectangles, polylignes fermées ou cercles.")
                self.end_tool()
                return
            if t == "REVOLVE" and not self.bool_ready():
                return
            self.prompt()
        else:
            self.prompt()
        self.update()

    def commit(self, e):
        e["layer"] = self.doc.current_layer
        self.doc.snapshot()
        self.doc.entities.append(e)
        self.win.changed()

    def rect_corners(self, a, c):
        u, v, n, _ = self.current_plane()
        d = sub(c, a)
        du, dv = dot(d, u), dot(d, v)
        return [a, add(a, mul(u, du)), add(a, add(mul(u, du), mul(v, dv))), add(a, mul(v, dv))], du, dv

    def capture_plane(self, p):
        """Fixe le plan de travail au premier point : face survolée (SCU dynamique) ou plan par défaut."""
        if self.hover is not None:
            i, r, _ = self.hover
            n = tuple(solid_data(self.doc.entities[i])["regions"][r]["n"])
            u, v = basis(n)
            self.plane = (u, v, n, p)
            self.win.log("SCU dynamique : dessin sur la face sélectionnée.")
        else:
            u, v, n, _ = self.default_plane()
            self.plane = (u, v, n, p)
        self.hover = None

    def presspull_pick(self):
        """Premier clic de PRESSER/TIRER : une face de solide ou un contour fermé."""
        if self.hover is not None:
            if not self.bool_ready():
                return
            i, r, X = self.hover
            e = self.doc.entities[i]
            tris = region_triangles(e, r)
            self.pp = {"i": i, "r": r, "X": X, "tris": tris, "bnd": boundary_edges(tris),
                       "n": tuple(solid_data(e)["regions"][r]["n"])}
            self.hover = None
            self.step = 1
            self.prompt()
            self.update()
            return
        idx = self.pick(self.mouse)
        if idx is not None and is_profile(self.doc.entities[idx]):
            self.tool, self.step, self.profiles = "EXT", 0, [idx]
            self.prompt()
            self.update()
            return
        self.win.log("Cliquez une face plane d'un solide, ou un rectangle / cercle / polyligne fermée.")

    def do_presspull(self, h):
        pp, eps = self.pp, 1e-3
        ents = self.doc.entities
        e = ents[pp["i"]]
        try:
            base = to_manifold(e)
            if h > 0:
                res = base + prism_manifold(pp["tris"], pp["n"], -eps, h)
            else:
                res = base - prism_manifold(pp["tris"], pp["n"], h, eps)
        except Exception as ex:
            self.win.log(f"Échec de PRESSER/TIRER : {ex}")
            self.end_tool()
            return
        self.doc.snapshot()
        if res.is_empty():
            del ents[pp["i"]]
            self.win.log("Le solide a été entièrement enfoncé : il est supprimé.")
        else:
            ne = from_manifold(res)
            ne["layer"] = e.get("layer", "0")
            ents[pp["i"]] = ne
            self.win.log(f"Face {'tirée' if h > 0 else 'enfoncée'} de {fmt_len(abs(h))}.")
        self.selection.clear()
        self.win.changed()
        self.end_tool()

    def add_point(self, p):
        p = (float(p[0]), float(p[1]), float(p[2]))
        t = self.tool
        if t == "PRESSPULL":
            if self.step == 0:
                self.presspull_pick()
            return
        if t == "ARRAYPOLAR" and self.step == 0:
            self.arr["center"] = p
            self.last_point = p
            self.step = 1
            self.prompt()
            self.update()
            return
        if t in ARRAY_TOOLS:
            return
        if t == "REVOLVE":
            if self.step == 0:
                self.pts = [p]
                self.last_point = p
                self.step = 1
            elif self.step == 1:
                if dist(p, self.pts[0]) < 1e-9:
                    self.win.log("Les deux points de l'axe doivent être différents.")
                    return
                self.pts.append(p)
                self.step = 2
            self.prompt()
            self.update()
            return
        if t == "ELEV":
            self.set_elev(p[2])
            return
        if self.step == 0 and not self.pts and self.plane is None:
            self.capture_plane(p)
        self.last_point = p
        if t == "LINE":
            if self.pts:
                self.commit({"type": "line", "p1": list(self.pts[-1]), "p2": list(p)})
            self.pts.append(p)
        elif t == "PLINE":
            self.pts.append(p)
        elif t == "RECT":
            if not self.pts:
                self.pts.append(p)
            else:
                corners, du, dv = self.rect_corners(self.pts[0], p)
                if abs(du) > 1e-9 and abs(dv) > 1e-9:
                    self.commit({"type": "pline", "closed": True, "pts": [list(c) for c in corners]})
                self.end_tool()
                return
        elif t in ("CIRCLE", "SPHERE", "CYL", "CONE"):
            if self.step == 0:
                self.pts.append(p)
                self.step = 1
            else:
                self.set_radius(dist(self.pts[0], p))
                return
        elif t == "BOX":
            if self.step == 0:
                self.pts.append(p)
                self.step = 1
            else:
                corners, du, dv = self.rect_corners(self.pts[0], p)
                if abs(du) < 1e-9 or abs(dv) < 1e-9:
                    self.win.log("La base de la boîte doit avoir une longueur et une largeur.")
                    return
                self.vals = [corners]
                self.step = 2
        elif t == "DIM":
            self.pts.append(p)
            if len(self.pts) == 3:
                p1, p2, o = self.pts
                if dist(p1, p2) > 1e-9:
                    self.commit({"type": "dim", "p1": list(p1), "p2": list(p2), "o": list(o)})
                self.end_tool()
                return
        elif t in ("MOVE", "COPY"):
            if not self.pts:
                self.pts.append(p)
            else:
                d = sub(p, self.pts[0])
                self.doc.snapshot()
                fp, fv = (lambda P: add(P, d)), (lambda v: v)
                if t == "MOVE":
                    for i in self.selection:
                        self.doc.entities[i] = transformed(self.doc.entities[i], fp, fv)
                    self.win.changed()
                    self.end_tool()
                    return
                for i in sorted(self.selection):
                    self.doc.entities.append(transformed(self.doc.entities[i], fp, fv))
                self.win.changed()
        elif t == "ROTATE":
            if not self.pts:
                self.pts.append(p)
            else:
                b = self.pts[0]
                self.do_rotate(math.degrees(math.atan2(p[1] - b[1], p[0] - b[0])))
                return
        if t in ("LINE", "PLINE", "DIM", "MOVE", "COPY", "ROTATE", "RECT"):
            self.step = min(len(self.pts), len(PROMPTS[t]) - 1)
        self.prompt()
        self.update()

    def set_radius(self, r):
        if r <= 1e-9:
            self.win.log("Le rayon doit être positif.")
            return
        t, c = self.tool, self.pts[0]
        n = self.current_plane()[2]
        if t == "CIRCLE":
            self.commit({"type": "circle", "c": list(c), "r": r, "n": list(n)})
            self.end_tool()
        elif t == "SPHERE":
            self.commit({"type": "solid", "kind": "sphere", "c": list(c), "r": r})
            self.end_tool()
        else:
            self.vals = [r]
            self.step = 2
            self.prompt()
            self.update()

    def profile_data(self, e):
        if e["type"] == "circle":
            n = tuple(e["n"])
            pts = circle_pts(tuple(e["c"]), e["r"], n)
            smooth = True
        else:
            pts = [tuple(p) for p in e["pts"]]
            n = norm(newell(pts))
            smooth = False
        if abs(n[2]) > 0.5:
            if n[2] < 0:
                n = neg(n)
        elif dot(n, self.D) < 0:
            n = neg(n)
        return pts, n, smooth

    def make_solid(self, h):
        t, n = self.tool, self.current_plane()[2]
        if t == "BOX":
            return [make_ext(self.vals[0], n, h, False)]
        if t == "CYL":
            return [make_ext(circle_pts(self.pts[0], self.vals[0], n), n, h, True)]
        if t == "CONE":
            return [make_cone(self.pts[0], self.vals[0], n, h)]
        out = []
        for i in self.profiles:
            pts, pn, sm = self.profile_data(self.doc.entities[i])
            out.append(make_ext(pts, pn, h, sm))
        return out

    def apply_height(self, h):
        if abs(h) < 1e-9:
            self.win.log("La hauteur ne peut pas être nulle.")
            return
        if self.tool == "PRESSPULL":
            self.do_presspull(h)
            return
        solids = self.make_solid(h)
        if self.tool == "EXT":
            self.doc.snapshot()
            for i, s in zip(self.profiles, solids):
                s["layer"] = self.doc.entities[i].get("layer", "0")
                self.doc.entities[i] = s
            self.selection.clear()
            self.win.log(f"{len(solids)} profil(s) extrudé(s).")
            self.win.changed()
        else:
            self.commit(solids[0])
        self.end_tool()

    def do_rotate(self, deg):
        b, ang = self.pts[0], math.radians(deg)
        self.doc.snapshot()
        for i in self.selection:
            self.doc.entities[i] = transformed(self.doc.entities[i],
                                               lambda P: rot_z(P, b, ang), lambda v: rotv_z(v, ang))
        self.win.changed()
        self.end_tool()

    def set_elev(self, z):
        self.elev = float(z)
        self.win.log(f"Plan de travail à Z = {fmt_len(self.elev)}")
        self.end_tool()
        self.win.update_status()

    def bool_ready(self):
        if not HAS_MANIFOLD:
            self.win.log("Opérations booléennes indisponibles : tapez  pip install numpy manifold3d")
            self.end_tool()
            return False
        return True

    def do_bool(self, op):
        if not self.bool_ready():
            return
        ents = self.doc.entities
        ids = [i for i in sorted(self.selection) if ents[i]["type"] == "solid"]
        if len(ids) < 2:
            self.win.log("Sélectionnez au moins 2 solides.")
            self.end_tool()
            return
        try:
            ms = [to_manifold(ents[i]) for i in ids]
            res = ms[0]
            for m in ms[1:]:
                res = res + m if op == "UNION" else res ^ m
        except Exception as ex:
            self.win.log(f"Échec de l'opération : {ex}")
            self.end_tool()
            return
        if res.is_empty():
            self.win.log("Résultat vide : les solides ne se chevauchent pas.")
            self.end_tool()
            return
        new = from_manifold(res)
        new["layer"] = ents[ids[0]].get("layer", "0")
        self.doc.snapshot()
        self.doc.entities = [e for i, e in enumerate(ents) if i not in ids] + [new]
        self.selection.clear()
        self.win.log(f"{NAMES[op]} de {len(ids)} solides terminée.")
        self.win.changed()
        self.end_tool()

    def do_sub(self):
        if not self.bool_ready():
            return
        ents = self.doc.entities
        keep = [i for i in sorted(self.keep) if ents[i]["type"] == "solid"]
        cut = [i for i in sorted(self.selection) if ents[i]["type"] == "solid" and i not in self.keep]
        if not keep or not cut:
            self.win.log("Il faut au moins un solide à conserver et un solide à soustraire.")
            self.end_tool()
            return
        try:
            tool = to_manifold(ents[cut[0]])
            for i in cut[1:]:
                tool = tool + to_manifold(ents[i])
            results = {i: to_manifold(ents[i]) - tool for i in keep}
        except Exception as ex:
            self.win.log(f"Échec de l'opération : {ex}")
            self.end_tool()
            return
        self.doc.snapshot()
        new_list = []
        for i, e in enumerate(ents):
            if i in cut:
                continue
            if i in results:
                if results[i].is_empty():
                    continue
                ne = from_manifold(results[i])
                ne["layer"] = e.get("layer", "0")
                new_list.append(ne)
            else:
                new_list.append(e)
        self.doc.entities = new_list
        self.selection.clear()
        self.keep = set()
        self.win.log("SOUSTRACTION terminée.")
        self.win.changed()
        self.end_tool()

    def edge_under(self, q):
        best = None
        for i, e in enumerate(self.doc.entities):
            if e["type"] != "solid":
                continue
            for k, ed in enumerate(solid_edges(e)):
                pl = edge_polyline(ed)
                for a3, b3 in zip(pl, pl[1:]):
                    A, B = self.proj(a3), self.proj(b3)
                    d = seg_dist2d(q, A, B)
                    if d < 8 and (best is None or d < best[0]):
                        dx, dy = B.x() - A.x(), B.y() - A.y()
                        l2 = dx * dx + dy * dy
                        t = 0.5 if l2 == 0 else max(0.0, min(1.0, ((q.x() - A.x()) * dx + (q.y() - A.y()) * dy) / l2))
                        if self.point_visible(add(a3, mul(sub(b3, a3), t))):
                            best = (d, i, k)
        return (best[1], best[2]) if best else None

    def do_edges(self):
        if not self.edge_sel:
            self.end_tool()
            return
        mode = self.tool
        r = self.fillet_r if mode == "FILLET" else self.chamfer_d
        ents = self.doc.entities
        by_ent = {}
        for i, k in self.edge_sel:
            by_ent.setdefault(i, []).append(solid_edges(ents[i])[k])
        results = {}
        try:
            for i, eds in by_ent.items():
                cut = add_m = None
                for ed in eds:
                    m = edge_tool_manifold(ed, mode, r)
                    if m is None:
                        continue
                    if ed["convex"]:
                        cut = m if cut is None else cut + m
                    else:
                        add_m = m if add_m is None else add_m + m
                res = to_manifold(ents[i])
                if cut is not None:
                    res = res - cut
                if add_m is not None:
                    res = res + add_m
                if res.is_empty():
                    raise ValueError("le résultat est vide (rayon trop grand ?)")
                results[i] = res
        except Exception as ex:
            self.win.log(f"Échec du {NAMES[mode].lower()} : {ex}")
            self.end_tool()
            return
        self.doc.snapshot()
        for i, res in results.items():
            ne = from_manifold(res)
            ne["layer"] = ents[i].get("layer", "0")
            ents[i] = ne
        n = len(self.edge_sel)
        self.win.log(f"{NAMES[mode]} de {fmt_len(r)} appliqué sur {n} arête(s).")
        self.win.changed()
        self.end_tool()

    def array_transforms(self, center=None):
        """Déplacements (fp, fv) des copies du réseau, l'original exclu."""
        a, out = self.arr, []
        if self.tool == "ARRAYRECT":
            for i in range(max(1, a["cols"])):
                for j in range(max(1, a["rows"])):
                    if i or j:
                        d = (i * a["dx"], j * a["dy"], 0.0)
                        out.append(((lambda P, d=d: add(P, d)), (lambda v: v)))
        else:
            c = center if center is not None else a["center"]
            n = max(2, a["n"])
            full = abs(abs(a["ang"]) - 360.0) < 1e-9
            step = a["ang"] / n if full else a["ang"] / (n - 1)
            for k in range(1, n):
                ang = math.radians(step * k)
                out.append(((lambda P, ang=ang: rot_z(P, c, ang)), (lambda v, ang=ang: rotv_z(v, ang))))
        return out

    def array_value(self, v):
        """Valeur tapée (ou None = valeur proposée) pour l'étape courante du réseau."""
        a, t, st = self.arr, self.tool, self.step
        if t == "ARRAYRECT":
            key = ("cols", "rows", "dx", "dy")[st]
            if v is not None:
                if key in ("cols", "rows"):
                    if v < 1 or v != int(v) or v > 500:
                        self.win.log("Tapez un nombre entier entre 1 et 500.")
                        return
                    v = int(v)
                a[key] = v
            last = 3
        else:
            if st == 0:
                self.win.log("Cliquez ou tapez le centre du réseau (x,y).")
                return
            key = ("center", "n", "ang")[st]
            if v is not None:
                if key == "n":
                    if v < 2 or v != int(v) or v > 1000:
                        self.win.log("Tapez un nombre entier d'éléments entre 2 et 1000.")
                        return
                    v = int(v)
                elif abs(v) < 1e-9 or abs(v) > 360:
                    self.win.log("L'angle doit être compris entre -360 et 360 (non nul).")
                    return
                a[key] = v
            last = 2
        if st >= last:
            self.do_array()
        else:
            self.step += 1
            self.prompt()
            self.update()

    def do_array(self):
        tfs = self.array_transforms()
        if not tfs:
            self.win.log("Le réseau ne contient qu'un seul élément : rien à copier.")
            self.end_tool()
            return
        self.doc.snapshot()
        ents = self.doc.entities
        sel = sorted(self.selection)
        for fp, fv in tfs:
            for i in sel:
                ents.append(transformed(ents[i], fp, fv))
        self.win.log(f"{NAMES[self.tool]} : {len(tfs) * len(sel)} copie(s) créée(s) "
                     f"({len(tfs) + 1} éléments).")
        self.win.changed()
        self.end_tool()

    def do_revolve(self, deg):
        if abs(deg) < 1e-9:
            self.win.log("L'angle ne peut pas être nul.")
            return
        deg = max(-360.0, min(360.0, deg))
        o, a = self.pts[0], norm(sub(self.pts[1], self.pts[0]))
        ents, done = self.doc.entities, 0
        new = {}
        for i in self.profiles:
            pts, _, _ = self.profile_data(ents[i])
            try:
                ne = from_manifold(revolve_profile(pts, o, a, deg))
            except Exception as ex:
                self.win.log(f"RÉVOLUTION impossible pour un profil : {ex}")
                continue
            ne["layer"] = ents[i].get("layer", "0")
            new[i] = ne
        if new:
            self.doc.snapshot()
            for i, ne in new.items():
                ents[i] = ne
                done += 1
            self.win.log(f"{done} profil(s) tourné(s) de {fmt_len(deg)}°.")
            self.win.changed()
        self.end_tool()

    def finish(self):
        if self.tool in ARRAY_TOOLS and not self.selecting:
            self.array_value(None)
            return
        if self.tool == "REVOLVE" and self.step == 2 and not self.selecting:
            self.do_revolve(360.0)
            return
        if self.tool in ("FILLET", "CHAMFER"):
            self.do_edges()
            return
        if self.selecting:
            self.objects_chosen()
            return
        if self.tool == "PLINE" and len(self.pts) >= 2:
            self.commit({"type": "pline", "closed": False, "pts": [list(q) for q in self.pts]})
        self.end_tool()

    def end_tool(self, silent=False):
        if self.tool in ("MOVE", "COPY", "ROTATE", "EXT", "UNION", "INTER", "SUB", "REVOLVE") + ARRAY_TOOLS:
            self.selection.clear()
            self.win.update_status()
        self.tool, self.step, self.pts, self.vals = None, 0, [], []
        self.plane, self.selecting, self.sub_phase, self.profiles = None, False, 0, []
        self.hover = None
        self.edge_sel, self.edge_hover = [], None
        if not silent:
            self.win.set_prompt("Commande :")
        self.update()

    def cancel(self):
        if self.tool:
            self.win.log("*Annulé*")
            self.keep = set()
            self.end_tool()
        elif self.selection:
            self.selection.clear()
            self.update()
            self.win.update_status()

    def work_z(self):
        if self.plane is not None and abs(self.plane[2][2]) > 0.999:
            return self.plane[3][2]
        return self.elev

    def parse_point(self, t):
        """Absolu : coordonnées générales (SCG). Relatif @ : dans le plan de travail courant."""
        rel = t.startswith("@")
        s = t[1:] if rel else t
        base = self.last_point or (0.0, 0.0, self.elev)
        if rel and not s:
            return base
        u, v, n, _ = self.current_plane()

        def local(x, y, z=0.0):
            return add(mul(u, x), add(mul(v, y), mul(n, z)))
        try:
            if "<" in s:
                d, a = s.split("<")
                d, a = float(d), math.radians(float(a))
                if rel:
                    return add(base, local(d * math.cos(a), d * math.sin(a)))
                return (d * math.cos(a), d * math.sin(a), self.work_z())
            if "," in s:
                parts = [float(x) for x in s.split(",")]
                if len(parts) == 2:
                    return add(base, local(*parts)) if rel else (parts[0], parts[1], self.work_z())
                if len(parts) == 3:
                    return add(base, local(*parts)) if rel else tuple(parts)
        except ValueError:
            return None
        return None

    def handle_input(self, text):
        t = text.strip()
        up = t.upper()
        if not t:
            if self.tool:
                self.finish()
            elif self.last_cmd:
                self.start(self.last_cmd)
            return
        if self.tool in ("FILLET", "CHAMFER"):
            try:
                v = float(t)
            except ValueError:
                v = None
            if v is not None and v > 0:
                if self.tool == "FILLET":
                    self.fillet_r = v
                else:
                    self.chamfer_d = v
                self.prompt()
                return
            if v is not None:
                self.win.log("La valeur doit être positive.")
                return
        if self.tool in ARRAY_TOOLS and not self.selecting:
            try:
                self.array_value(float(t))
                return
            except ValueError:
                pass
            if self.tool == "ARRAYPOLAR" and self.step == 0:
                p = self.parse_point(t)
                if p is not None:
                    self.add_point(p)
                    return
            if up not in COMMANDS:
                self.win.log("Tapez une valeur (ou Entrée pour la valeur proposée).")
                return
        if self.tool == "REVOLVE" and not self.selecting:
            if self.step == 0 and up in ("X", "Y", "Z"):
                axis = {"X": EX, "Y": EY, "Z": EZ}[up]
                self.pts = [(0.0, 0.0, 0.0), axis]
                self.step = 2
                self.prompt()
                self.update()
                return
            if self.step == 2:
                try:
                    self.do_revolve(float(t))
                except ValueError:
                    self.win.log("Tapez un angle en degrés, ou Entrée pour 360.")
                return
        if self.tool and not self.selecting:
            if self.tool == "PLINE" and up in ("C", "CLORE"):
                if len(self.pts) >= 3:
                    self.commit({"type": "pline", "closed": True, "pts": [list(q) for q in self.pts]})
                self.end_tool()
                return
            try:
                v = float(t)
            except ValueError:
                v = None
            if v is not None:
                if self.is_height_step():
                    self.apply_height(v)
                    return
                if self.tool == "ELEV":
                    self.set_elev(v)
                    return
                if self.tool == "ROTATE" and self.pts:
                    self.do_rotate(v)
                    return
                if self.tool in ("CIRCLE", "SPHERE", "CYL", "CONE") and self.step == 1:
                    self.set_radius(v)
                    return
                if self.pts and self.tool in ("LINE", "PLINE", "DIM", "MOVE", "COPY"):
                    base = self.pts[-1]
                    d = sub(self.cursor_w, base)
                    u = norm(d) if length(d) > 1e-9 else EX
                    self.add_point(add(base, mul(u, v)))
                    return
            p = self.parse_point(t)
            if p is not None:
                self.hover = None
                self.add_point(p)
                return
        if up in COMMANDS:
            self.start(COMMANDS[up])
        elif self.tool:
            self.win.log("Point ou valeur non valide.")
        else:
            self.win.log(f"Commande inconnue : « {t} ». Tapez AIDE.")

    def all_points(self):
        pts = []
        for e in self.doc.entities:
            if e["type"] == "solid":
                pts += [P for f, _ in solid_data(e)["faces"] for P in f]
            else:
                pts += [P for pl in entity_wire(e) for P in pl]
        return pts

    def zoom_extents(self):
        pts = self.all_points()
        if not pts:
            self.home()
            self.update()
            return
        us = [dot(P, self.R) for P in pts]
        vs = [dot(P, self.U) for P in pts]
        du, dv = max(max(us) - min(us), 1e-6), max(max(vs) - min(vs), 1e-6)
        self.s = max(1e-4, min(1e4, 0.8 * min(self.width() / du, self.height() / dv)))
        C3 = tuple((min(P[i] for P in pts) + max(P[i] for P in pts)) / 2 for i in range(3))
        cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
        self.T = add(C3, add(mul(self.R, cu - dot(C3, self.R)), mul(self.U, cv - dot(C3, self.U))))
        self.update()

    # ---------------------------------------------------- rendu commun
    def layer_color(self, e):
        return QColor(self.doc.layers.get(e.get("layer", "0"), "#ffffff"))

    def grid_lines(self):
        """Lignes de grille visibles sur le plan Z = élévation : [(a, b, majeure)]."""
        if not self.grid_on or not self.horizontal_view():
            return []
        z = self.elev
        corners = []
        for q in (QPointF(0, 0), QPointF(self.width(), 0), QPointF(0, self.height()),
                  QPointF(self.width(), self.height())):
            O = self.screen_to_viewplane(q)
            corners.append(sub(O, mul(self.D, (O[2] - z) / self.D[2])))
        x0, x1 = min(c[0] for c in corners), max(c[0] for c in corners)
        y0, y1 = min(c[1] for c in corners), max(c[1] for c in corners)
        step = self.grid_step
        while step * self.s < 12:
            step *= 5
        while step * self.s > 120:
            step /= 5
        while (x1 - x0) / step > 200 or (y1 - y0) / step > 200:
            step *= 5
        out = []
        for i in range(math.floor(x0 / step), math.ceil(x1 / step) + 1):
            out.append(((i * step, y0, z), (i * step, y1, z), i % 5 == 0))
        for j in range(math.floor(y0 / step), math.ceil(y1 / step) + 1):
            out.append(((x0, j * step, z), (x1, j * step, z), j % 5 == 0))
        return out

    def highlighted(self):
        return self.selection | (self.keep if self.tool == "SUB" else set())

    def axis_screen(self, axis, px):
        dx, dy = dot(axis, self.R), -dot(axis, self.U)
        return QPointF(dx * px, dy * px), math.hypot(dx, dy)

    def draw_origin(self, p):
        o = self.proj((0.0, 0.0, 0.0))
        for axis, col in ((EX, QColor(220, 70, 70)), (EY, QColor(70, 200, 100)), (EZ, QColor(80, 140, 255))):
            v, L = self.axis_screen(axis, 30)
            if L > 0.05:
                p.setPen(QPen(col, 2))
                p.drawLine(o, o + v)

    def draw_ucs(self, p):
        o = QPointF(55, self.height() - 55)
        f = QFont()
        f.setPixelSize(12)
        f.setBold(True)
        p.setFont(f)
        for axis, col, lab in ((EX, QColor(230, 80, 80), "X"), (EY, QColor(80, 220, 110), "Y"),
                               (EZ, QColor(90, 150, 255), "Z")):
            v, L = self.axis_screen(axis, 38)
            if L > 0.05:
                p.setPen(QPen(col, 2.5))
                p.drawLine(o, o + v)
                p.drawText(o + v * 1.15 + QPointF(-4, 5), lab)
        p.setPen(QColor(170, 180, 190))
        mode = "OpenGL" if getattr(self, "gl_ok", False) else "logiciel"
        p.drawText(QPointF(100, self.height() - 12),
                   f"{self.view_name}  ·  {'Ombré' if self.shaded else 'Filaire'}  ·  rendu {mode}")

    def draw_wire(self, p, polylines, pen):
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        for pl in polylines:
            if len(pl) >= 2:
                p.drawPolyline(QPolygonF([self.proj(P) for P in pl]))

    def draw_entity(self, p, e, pen):
        if e["type"] == "dim":
            self.draw_dim(p, e, pen)
        else:
            self.draw_wire(p, entity_wire(e), pen)

    def draw_text(self, p, e, color, selected=False):
        P0 = self.proj(tuple(e["p"]))
        u, v = text_axes(e)
        U = self.proj(add(tuple(e["p"]), u)) - P0
        V = self.proj(add(tuple(e["p"]), v)) - P0
        sx, sy = math.hypot(U.x(), U.y()), math.hypot(V.x(), V.y())
        lines, (x0, y0, W, H) = text_layout(e)
        reach = (abs(x0) + W + abs(y0) + H) * max(sx, sy)
        if P0.x() < -reach or P0.y() < -reach or P0.x() > self.width() + reach or P0.y() > self.height() + reach:
            return
        px = e["h"] / 0.72 * sy
        p.setPen(QPen(color, 1.0))
        if px < 4 or sx < 1e-6:
            box = text_box(e)
            p.drawLine(self.proj(box[0]), self.proj(box[1]))
            return
        font = QFont("Arial")
        font.setPixelSize(max(1, int(round(px))))
        p.save()
        p.translate(P0)
        p.rotate(math.degrees(math.atan2(U.y(), U.x())))
        p.setFont(font)
        for ln, x, y in lines:
            p.drawText(QPointF(x * sx, -y * sy), ln)
        p.restore()
        if selected:
            box = text_box(e)
            p.setPen(QPen(color, 1.0, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawPolygon(QPolygonF([self.proj(P) for P in box]))

    def draw_dim(self, p, e, pen, lines=True):
        a, b, wn, wl, L = dim_points(e)
        if L == 0:
            return
        th = e.get("h", DIM_TEXT_H)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        if lines:
            for q, r in ((tuple(e["p1"]), a), (tuple(e["p2"]), b)):
                dq = sub(r, q)
                lq = length(dq)
                if lq > 1e-9:
                    nq = mul(dq, 1 / lq)
                    p.drawLine(self.proj(add(q, mul(nq, min(0.4 * th, lq)))), self.proj(add(r, mul(nq, 0.6 * th))))
        A, B = self.proj(a), self.proj(b)
        if lines:
            p.drawLine(A, B)
        Ls = math.hypot(B.x() - A.x(), B.y() - A.y())
        if Ls < 1:
            return
        ux, uy = (B.x() - A.x()) / Ls, (B.y() - A.y()) / Ls
        size = min(th * self.s, Ls / 3)
        p.setBrush(pen.color())
        for tip, sx in (((B, -1),) if e.get("one") else ((A, 1), (B, -1))):
            vx, vy, w = ux * sx, uy * sx, size * 0.3
            p.drawPolygon(QPolygonF([tip,
                                     QPointF(tip.x() + vx * size - vy * w, tip.y() + vy * size + vx * w),
                                     QPointF(tip.x() + vx * size + vy * w, tip.y() + vy * size - vx * w)]))
        p.setBrush(Qt.NoBrush)
        px = max(9, int(th / 0.72 * self.s))
        font = QFont("Arial")
        font.setPixelSize(px)
        ang = math.degrees(math.atan2(B.y() - A.y(), B.x() - A.x()))
        if ang > 89.999:            # texte vertical lisible depuis la droite
            ang -= 180
        elif ang < -90.001:
            ang += 180
        txt = dim_label(e, L)
        p.save()
        p.translate((A + B) / 2)
        p.rotate(ang)
        p.setFont(font)
        fm = p.fontMetrics()
        p.drawText(QPointF(-fm.horizontalAdvance(txt) / 2, -fm.descent() - 0.3 * px), txt)
        p.restore()

    def draw_hover(self, p):
        if self.hover is None:
            return
        i, r, _ = self.hover
        sd = solid_data(self.doc.entities[i])
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(90, 170, 255, 70))
        for fi in sd["regions"][r]["faces"]:
            for tri, _ in sd["ftris"][fi]:
                p.drawPolygon(QPolygonF([self.proj(P) for P in tri]))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(120, 190, 255), 2))
        for fi in sd["regions"][r]["faces"]:
            pts, fe = sd["faces"][fi]
            m = len(pts)
            for j in range(m):
                if fe[j]:
                    p.drawLine(self.proj(pts[j]), self.proj(pts[(j + 1) % m]))

    def draw_preview(self, p):
        if not self.tool or self.selecting:
            return
        c, t = self.cursor_w, self.tool
        pen = QPen(PREVIEW_COLOR, 1, Qt.DashLine)
        wires = []
        if self.tool in ARRAY_TOOLS and not self.selecting:
            center = c if (self.tool == "ARRAYPOLAR" and self.step == 0) else None
            tfs = self.array_transforms(center)[:400]
            base = [pl for i in self.selection for pl in entity_wire(self.doc.entities[i])]
            if len(base) * len(tfs) > 6000:
                base = base[:max(1, 6000 // max(1, len(tfs)))]
            for fp, _ in tfs:
                wires += [[fp(P) for P in pl] for pl in base]
            self.draw_wire(p, wires, pen)
            if self.tool == "ARRAYPOLAR":
                ctr = center if center is not None else self.arr["center"]
                if ctr is not None:
                    q = self.proj(ctr)
                    p.setPen(QPen(QColor(255, 120, 120), 1.5))
                    p.drawLine(q + QPointF(-6, 0), q + QPointF(6, 0))
                    p.drawLine(q + QPointF(0, -6), q + QPointF(0, 6))
            return
        if self.tool == "REVOLVE" and not self.selecting and self.pts:
            a = self.pts[0]
            b = self.pts[1] if len(self.pts) > 1 else c
            if dist(a, b) > 1e-9:
                d = norm(sub(b, a))
                ext = 2000.0 / max(self.s, 1e-6)
                p.setPen(QPen(QColor(255, 120, 120), 1, Qt.DashDotLine))
                p.drawLine(self.proj(sub(a, mul(d, ext))), self.proj(add(b, mul(d, ext))))
                p.setPen(QPen(QColor(255, 120, 120), 2))
                p.drawLine(self.proj(a), self.proj(b))
            sel_pen = QPen(SEL_COLOR, 1.6, Qt.DashLine)
            for i in self.profiles:
                self.draw_wire(p, entity_wire(self.doc.entities[i]), sel_pen)
            return
        if self.tool in ("FILLET", "CHAMFER"):
            ents = self.doc.entities
            for (i, k), col, wdt in ([(h, SEL_COLOR, 3.0) for h in self.edge_sel] +
                                     ([(self.edge_hover, PREVIEW_COLOR, 3.0)] if self.edge_hover else [])):
                if i < len(ents):
                    eds = solid_edges(ents[i])
                    if k < len(eds):
                        p.setPen(QPen(col, wdt))
                        p.drawPolyline(QPolygonF([self.proj(P) for P in edge_polyline(eds[k])]))
            return
        if self.tool == "PRESSPULL" and self.step == 1:
            pp = self.pp
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(90, 170, 255, 60))
            for tri in pp["tris"]:
                p.drawPolygon(QPolygonF([self.proj(P) for P in tri]))
            p.setBrush(Qt.NoBrush)
            h = self.cur_height(self.mouse)
            if h is not None and abs(h) > 1e-9:
                d = mul(pp["n"], h)
                for a, b in pp["bnd"]:
                    wires.append([add(a, d), add(b, d)])
                    wires.append([a, add(a, d)] if len(pp["bnd"]) <= 64 else [])
                wires = [w for w in wires if w]
            self.draw_wire(p, wires, pen)
            return
        if self.is_height_step():
            h = self.cur_height(self.mouse)
            if h is not None and abs(h) > 1e-9:
                for s in self.make_solid(h):
                    wires += build_solid(s)["wire"]
                base, n = self.height_ref()
                wires.append([base, add(base, mul(n, h))])
            elif t == "BOX":
                wires.append(self.vals[0] + [self.vals[0][0]])
            elif t in ("CYL", "CONE"):
                cp = circle_pts(self.pts[0], self.vals[0], self.current_plane()[2])
                wires.append(cp + [cp[0]])
        elif not self.pts:
            return
        elif t in ("LINE", "PLINE"):
            wires.append(self.pts + [c])
        elif t in ("RECT", "BOX"):
            corners, _, _ = self.rect_corners(self.pts[0], c)
            wires.append(corners + [corners[0]])
        elif t in ("CIRCLE", "CYL", "CONE"):
            cp = circle_pts(self.pts[0], max(dist(self.pts[0], c), 1e-9), self.current_plane()[2])
            wires += [cp + [cp[0]], [self.pts[0], c]]
        elif t == "SPHERE":
            r = dist(self.pts[0], c)
            if r > 1e-9:
                wires += build_solid({"kind": "sphere", "c": self.pts[0], "r": r})["wire"]
        elif t == "DIM":
            if len(self.pts) == 1:
                wires.append([self.pts[0], c])
            else:
                self.draw_dim(p, {"p1": self.pts[0], "p2": self.pts[1], "o": c}, QPen(PREVIEW_COLOR, 1))
        elif t in ("MOVE", "COPY", "ROTATE"):
            b = self.pts[0]
            if t == "ROTATE":
                ang = math.atan2(c[1] - b[1], c[0] - b[0])
                f = (lambda P: rot_z(P, b, ang))
            else:
                d = sub(c, b)
                f = (lambda P: add(P, d))
            for i in self.selection:
                wires += [[f(P) for P in pl] for pl in entity_wire(self.doc.entities[i])]
            wires.append([b, c])
        self.draw_wire(p, wires, pen)

    def draw_box(self, p):
        if self.box_start is None:
            return
        a, b = self.box_start, self.box_end
        if b.x() < a.x():
            p.setPen(QPen(QColor(90, 220, 120), 1, Qt.DashLine))
            p.setBrush(QColor(90, 220, 120, 40))
        else:
            p.setPen(QPen(QColor(90, 150, 255), 1))
            p.setBrush(QColor(90, 150, 255, 40))
        p.drawRect(QRectF(a, b).normalized())
        p.setBrush(Qt.NoBrush)

    def draw_cursor(self, p):
        working = self.tool and not self.selecting and not self.is_height_step()
        q = self.proj(self.cursor_w) if working else self.mouse
        if self.plane is not None:
            u, v, n, _ = self.plane
            axes = ((u, QColor(230, 90, 90)), (v, QColor(90, 220, 120)), (n, QColor(100, 160, 255)))
        elif self.hover is not None:
            n = tuple(solid_data(self.doc.entities[self.hover[0]])["regions"][self.hover[1]]["n"])
            u, v = basis(n)
            axes = ((u, QColor(230, 90, 90)), (v, QColor(90, 220, 120)), (n, QColor(100, 160, 255)))
        else:
            axes = ((EX, QColor(230, 90, 90)), (EY, QColor(90, 220, 120)), (EZ, QColor(100, 160, 255)))
        if self.pitch > 89.9 and self.plane is None and self.hover is None:
            p.setPen(QPen(CROSS_COLOR, 1))
            p.drawLine(QPointF(0, q.y()), QPointF(self.width(), q.y()))
            p.drawLine(QPointF(q.x(), 0), QPointF(q.x(), self.height()))
        else:
            for axis, col in axes:
                vv, L = self.axis_screen(axis, 45)
                if L > 0.05:
                    p.setPen(QPen(col, 1))
                    p.drawLine(q - vv, q + vv)
        if not working:
            p.setPen(QPen(CROSS_COLOR, 1))
            p.drawRect(QRectF(q.x() - 4, q.y() - 4, 8, 8))
        if self.snap_pt is not None:
            s = self.proj(self.snap_pt)
            p.setPen(QPen(SNAP_COLOR, 2))
            k = 6
            if self.snap_kind == "end":
                p.drawRect(QRectF(s.x() - k, s.y() - k, 2 * k, 2 * k))
            elif self.snap_kind == "mid":
                p.drawPolygon(QPolygonF([QPointF(s.x(), s.y() - k), QPointF(s.x() + k, s.y() + k),
                                         QPointF(s.x() - k, s.y() + k)]))
            elif self.snap_kind == "cen":
                p.drawEllipse(s, k, k)
            else:
                p.drawPolygon(QPolygonF([QPointF(s.x(), s.y() - k), QPointF(s.x() + k, s.y()),
                                         QPointF(s.x(), s.y() + k), QPointF(s.x() - k, s.y())]))

    def draw_overlay(self, p, dims_lines):
        """Éléments 2D dessinés par-dessus la scène."""
        p.setRenderHint(QPainter.Antialiasing)
        self.draw_origin(p)
        sel = self.highlighted()
        for i, e in enumerate(self.doc.entities):
            if e["type"] == "dim":
                col = SEL_COLOR if i in sel else self.layer_color(e)
                self.draw_dim(p, e, QPen(col, 1.0), lines=dims_lines)
            elif e["type"] == "text":
                self.draw_text(p, e, SEL_COLOR if i in sel else self.layer_color(e), i in sel)
        self.draw_hover(p)
        self.draw_preview(p)
        self.draw_box(p)
        if self.mouse_in:
            self.draw_cursor(p)
        self.draw_ucs(p)

    # ---------------------------------------------------- rendu logiciel (secours)
    def render_software(self, p):
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), BG)
        minor, major = QPen(GRID_MINOR, 1), QPen(GRID_MAJOR, 1)
        for a, b, mj in self.grid_lines():
            p.setPen(major if mj else minor)
            p.drawLine(self.proj(a), self.proj(b))
        ents = self.doc.entities
        sel = self.highlighted()
        if self.shaded:
            self.draw_shaded_soft(p, sel)
        for i, e in enumerate(ents):
            if (e["type"] == "solid" and self.shaded) or e["type"] in ("dim", "text"):
                continue
            if i in sel:
                self.draw_wire(p, entity_wire(e), QPen(SEL_COLOR, 1.6, Qt.DashLine))
            else:
                self.draw_wire(p, entity_wire(e), QPen(self.layer_color(e), 1.0))
        self.draw_overlay(p, dims_lines=True)

    def draw_shaded_soft(self, p, sel):
        L = norm(add(add(mul(self.D, 0.55), mul(self.U, 0.65)), mul(self.R, -0.35)))
        items = []
        for i, e in enumerate(self.doc.entities):
            if e["type"] != "solid":
                continue
            col = self.layer_color(e)
            if i in sel:
                col = QColor((col.red() + SEL_COLOR.red()) // 2, (col.green() + SEL_COLOR.green()) // 2,
                             (col.blue() + SEL_COLOR.blue()) // 2)
            rgb = (col.red(), col.green(), col.blue())
            for pts, fe in solid_data(e)["faces"]:
                nr = norm(newell(pts))
                if dot(nr, self.D) <= 1e-9:
                    continue
                dep = sum(self.depth(P) for P in pts) / len(pts)
                k = 0.28 + 0.72 * max(0.0, dot(nr, L))
                items.append((dep, pts, fe, k, rgb))
        items.sort(key=lambda it: it[0])
        edge_pen = QPen(EDGE_COLOR, 1.2)
        for dep, pts, fe, k, rgb in items:
            col = QColor(int(rgb[0] * k), int(rgb[1] * k), int(rgb[2] * k))
            sp = [self.proj(P) for P in pts]
            p.setPen(QPen(col, 1))
            p.setBrush(col)
            p.drawPolygon(QPolygonF(sp))
            if any(fe):
                p.setPen(edge_pen)
                m = len(sp)
                for j in range(m):
                    if fe[j]:
                        p.drawLine(sp[j], sp[(j + 1) % m])
        p.setBrush(Qt.NoBrush)


class SoftCanvas(CanvasLogic, QWidget):
    """Zone 3D dessinée sans carte graphique (secours)."""

    def __init__(self, win):
        super().__init__()
        self.gl_ok = False
        self.init_logic(win)

    def paintEvent(self, ev):
        p = QPainter(self)
        self.render_software(p)
        p.end()


if HAS_GL:
    class GLCanvas(CanvasLogic, QOpenGLWidget):
        """Zone 3D affichée par la carte graphique (OpenGL)."""

        def __init__(self, win):
            super().__init__()
            fmt = QSurfaceFormat()
            fmt.setDepthBufferSize(24)
            fmt.setSamples(4)
            self.setFormat(fmt)
            self.gl_ok = False
            self.gl_info = ""
            self.init_logic(win)
            self._buf_key = None
            self._n_tri = self._n_lin = 0
            self._center, self._radius = (0.0, 0.0, 0.0), 1.0

        # ---- initialisation
        def initializeGL(self):
            try:
                f = self.context().functions()
                self.prog_tri = self.make_program(VERT_TRI, FRAG)
                self.prog_lin = self.make_program(VERT_LINE, FRAG)
                self.buf_tri = self.make_buffer()
                self.buf_lin = self.make_buffer()
                self.buf_grid = self.make_buffer()
                try:
                    self.gl_info = f"{f.glGetString(0x1F01)} — OpenGL {f.glGetString(0x1F02)}"
                except Exception:
                    self.gl_info = "OpenGL"
                self.gl_ok = True
            except Exception as ex:
                self.gl_ok = False
                self.gl_info = str(ex)

        def make_program(self, vs, fs):
            prog = QOpenGLShaderProgram(self)
            if not (prog.addShaderFromSourceCode(QOpenGLShader.Vertex, vs)
                    and prog.addShaderFromSourceCode(QOpenGLShader.Fragment, fs) and prog.link()):
                raise RuntimeError("shaders : " + prog.log())
            return prog

        def make_buffer(self):
            b = QOpenGLBuffer(QOpenGLBuffer.VertexBuffer)
            b.create()
            b.setUsagePattern(QOpenGLBuffer.DynamicDraw)
            return b

        @staticmethod
        def upload(buf, data):
            raw = data.tobytes()
            buf.bind()
            buf.allocate(raw, len(raw))
            buf.release()

        # ---- tampons de la scène
        def build_buffers(self):
            key = (self.scene_ver, frozenset(self.highlighted()), self.shaded,
                   tuple(sorted(self.doc.layers.items())))
            if key == self._buf_key:
                return
            self._buf_key = key
            tri, lin = array("f"), array("f")
            sel = self.highlighted()
            selc, edgec = rgbf(SEL_COLOR), rgbf(EDGE_COLOR)
            lo, hi = [1e18] * 3, [-1e18] * 3

            def grow(P):
                for k in range(3):
                    lo[k] = min(lo[k], P[k])
                    hi[k] = max(hi[k], P[k])

            def seg(a, b, c):
                lin.extend((a[0], a[1], a[2], c[0], c[1], c[2], b[0], b[1], b[2], c[0], c[1], c[2]))

            for i, e in enumerate(self.doc.entities):
                col = rgbf(self.layer_color(e))
                hl = i in sel
                if e["type"] == "solid":
                    sd = solid_data(e)
                    if self.shaded:
                        fc = tuple(0.5 * a + 0.5 * b for a, b in zip(col, selc)) if hl else col
                        for tl in sd["ftris"]:
                            for tri3, ns in tl:
                                for P, N in zip(tri3, ns):
                                    tri.extend((P[0], P[1], P[2], N[0], N[1], N[2], fc[0], fc[1], fc[2]))
                                    grow(P)
                        ec = selc if hl else edgec
                        for pts, fe in sd["faces"]:
                            m = len(pts)
                            for j in range(m):
                                if fe[j]:
                                    seg(pts[j], pts[(j + 1) % m], ec)
                        continue
                    wires = sd["wire"]
                elif e["type"] == "text":
                    for P in text_box(e):
                        grow(P)
                    continue
                else:
                    wires = entity_wire(e)
                c = selc if hl else col
                for pl in wires:
                    for a, b in zip(pl, pl[1:]):
                        seg(a, b, c)
                        grow(a)
                        grow(b)
            self.upload(self.buf_tri, tri)
            self.upload(self.buf_lin, lin)
            self._n_tri, self._n_lin = len(tri) // 9, len(lin) // 6
            if hi[0] >= lo[0]:
                self._center = tuple((lo[k] + hi[k]) / 2 for k in range(3))
                self._radius = max(1.0, dist(lo, hi) / 2)

        def mvp(self):
            w, h = max(self.width(), 1), max(self.height(), 1)
            a, b = 2 * self.s / w, 2 * self.s / h
            zr = 2 * (self._radius + dist(self.T, self._center)) + 4 * (w + h) / self.s + 10
            c = 1.0 / zr
            R, U, D, T = self.R, self.U, self.D, self.T
            return QMatrix4x4([a * R[0], a * R[1], a * R[2], -a * dot(R, T),
                               b * U[0], b * U[1], b * U[2], -b * dot(U, T),
                               -c * D[0], -c * D[1], -c * D[2], c * dot(D, T),
                               0.0, 0.0, 0.0, 1.0])

        def draw_buffer(self, f, prog, buf, count, mode, mvp, normals):
            if count <= 0:
                return
            prog.bind()
            buf.bind()
            stride = (9 if normals else 6) * 4
            prog.enableAttributeArray("a_pos")
            prog.setAttributeBuffer("a_pos", GL_FLOAT, 0, 3, stride)
            if normals:
                prog.enableAttributeArray("a_nrm")
                prog.setAttributeBuffer("a_nrm", GL_FLOAT, 12, 3, stride)
                prog.enableAttributeArray("a_col")
                prog.setAttributeBuffer("a_col", GL_FLOAT, 24, 3, stride)
                L = norm(add(add(mul(self.D, 0.55), mul(self.U, 0.65)), mul(self.R, -0.35)))
                prog.setUniformValue("u_light", QVector3D(*L))
            else:
                prog.enableAttributeArray("a_col")
                prog.setAttributeBuffer("a_col", GL_FLOAT, 12, 3, stride)
            prog.setUniformValue("u_mvp", mvp)
            f.glDrawArrays(mode, 0, count)
            prog.disableAttributeArray("a_pos")
            prog.disableAttributeArray("a_col")
            if normals:
                prog.disableAttributeArray("a_nrm")
            buf.release()
            prog.release()

        def render_gl(self):
            f = self.context().functions()
            f.glClearColor(BG.redF(), BG.greenF(), BG.blueF(), 1.0)
            f.glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            f.glEnable(GL_DEPTH_TEST)
            f.glDepthFunc(GL_LEQUAL)
            f.glEnable(GL_MULTISAMPLE)
            self.build_buffers()
            mvp = self.mvp()
            grid = array("f")
            mn, mj = rgbf(GRID_MINOR), rgbf(GRID_MAJOR)
            for a, b, major in self.grid_lines():
                c = mj if major else mn
                grid.extend((a[0], a[1], a[2], c[0], c[1], c[2], b[0], b[1], b[2], c[0], c[1], c[2]))
            if grid:
                self.upload(self.buf_grid, grid)
                self.draw_buffer(f, self.prog_lin, self.buf_grid, len(grid) // 6, GL_LINES, mvp, False)
            if self._n_tri:
                f.glEnable(GL_POLYGON_OFFSET_FILL)
                f.glPolygonOffset(1.0, 1.0)
                self.draw_buffer(f, self.prog_tri, self.buf_tri, self._n_tri, GL_TRIANGLES, mvp, True)
                f.glDisable(GL_POLYGON_OFFSET_FILL)
            self.draw_buffer(f, self.prog_lin, self.buf_lin, self._n_lin, GL_LINES, mvp, False)
            f.glDisable(GL_DEPTH_TEST)

        def paintGL(self):
            p = QPainter(self)
            if self.gl_ok:
                p.beginNativePainting()
                try:
                    self.render_gl()
                except Exception as ex:
                    self.gl_ok = False
                    self.win.log(f"OpenGL indisponible ({ex}) : passage au rendu logiciel.")
                p.endNativePainting()
            if self.gl_ok:
                self.draw_overlay(p, dims_lines=False)
            else:
                self.render_software(p)
            p.end()


# ================================================================ mise en plan

try:
    from PySide6.QtGui import QPdfWriter, QPageSize, QPageLayout
    from PySide6.QtCore import QMarginsF
    HAS_PDF = True
except Exception:
    HAS_PDF = False
try:
    from PySide6.QtPrintSupport import QPrinter, QPrintDialog
    HAS_PRINT = True
except Exception:
    HAS_PRINT = False

SHEETS = {"A4 paysage": (297.0, 210.0), "A3 paysage": (420.0, 297.0)}
SCALES = [("10:1", 10.0), ("5:1", 5.0), ("2:1", 2.0), ("1:1", 1.0), ("1:2", 0.5), ("1:5", 0.2),
          ("1:10", 0.1), ("1:20", 0.05), ("1:50", 0.02), ("1:100", 0.01), ("1:200", 0.005),
          ("1:500", 0.002), ("1:1000", 0.001)]
DRAW_VIEWS = {"front": (-90.0, 0.0, "VUE DE FACE"), "top": (-90.0, 90.0, "VUE DE DESSUS"),
              "left": (180.0, 0.0, "VUE DE GAUCHE"), "iso": (-45.0, 35.264, "PERSPECTIVE ISOMÉTRIQUE")}


def view_axes(yaw, pitch):
    a, b = math.radians(yaw), math.radians(pitch)
    D = (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))
    R = (-math.sin(a), math.cos(a), 0.0)
    return R, cross(D, R), D


def view_circles(doc, R, U, D):
    """Cercles vus ronds (centre, rayon) et axes de cylindres vus de côté, dans le repère 2D de la vue."""
    circ3 = []
    for e in doc.entities:
        if e["type"] == "solid":
            circ3 += [(ed["c"], ed["n"], ed["rho"]) for ed in solid_edges(e) if ed["kind"] == "circle"]
        elif e["type"] == "circle":
            circ3.append((tuple(e["c"]), tuple(e["n"]), e["r"]))
    rounds, axes = {}, {}
    for c3, n3, r in circ3:
        cx, cy = dot(c3, R), dot(c3, U)
        dn = abs(dot(n3, D))
        if dn > 0.999:
            rounds.setdefault((round(cx, 3), round(cy, 3)), set()).add(round(r, 6))
        elif dn < 0.001:
            dx, dy = dot(n3, R), dot(n3, U)
            L = math.hypot(dx, dy)
            dx, dy = dx / L, dy / L
            if dx < -1e-9 or (abs(dx) <= 1e-9 and dy < 0):
                dx, dy = -dx, -dy
            off, t = cx * dy - cy * dx, cx * dx + cy * dy
            key = (round(math.atan2(dy, dx), 3), round(off, 3))
            a = axes.setdefault(key, [dx, dy, off, t, t, r])
            a[3], a[4], a[5] = min(a[3], t), max(a[4], t), max(a[5], r)
    return [(x, y, r) for (x, y), rs in rounds.items() for r in sorted(rs)], [tuple(a) for a in axes.values()]


def compute_view(doc, yaw, pitch, res=1400):
    """Arêtes d'une vue en projection orthogonale, séparées en vues / cachées (lignes 2D, unités du modèle)."""
    R, U, D = view_axes(yaw, pitch)
    segs, tris = [], []
    for e in doc.entities:
        t = e["type"]
        if t == "solid":
            V, T = to_indexed(e)
            if not T:
                continue
            feat = mesh_features(V, T)
            front = [dot(norm(cross(sub(V[b], V[a]), sub(V[c], V[a]))), D) > 1e-6 for a, b, c in T]
            around = {}
            for ti, (a, b, c) in enumerate(T):
                for i, j in ((a, b), (b, c), (c, a)):
                    around.setdefault((min(i, j), max(i, j)), []).append(ti)
            for key, tl in around.items():
                if key in feat:
                    segs.append((V[key[0]], V[key[1]]))
                elif len(tl) == 2 and front[tl[0]] != front[tl[1]]:
                    segs.append((V[key[0]], V[key[1]]))   # silhouette d'une surface courbe
            tris += [(V[a], V[b], V[c]) for a, b, c in T]
        elif t in ("line", "pline", "circle"):
            for pl in entity_wire(e):
                segs += list(zip(pl, pl[1:]))
    circles, axes = view_circles(doc, R, U, D)
    if not segs:
        return {"vis": [], "hid": [], "bbox": None, "circles": [], "axes": [], "arcs": []}
    Rn, Un, Dn = np.array(R), np.array(U), np.array(D)
    S = np.array(segs, dtype=float)                       # (n, 2, 3)
    pts = S.reshape(-1, 3)
    if tris:
        Tr = np.array(tris, dtype=float)                  # (m, 3, 3)
        pts = np.vstack([pts, Tr.reshape(-1, 3)])
    X, Y = pts @ Rn, pts @ Un
    x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max()
    bbox = (float(x0), float(y0), float(x1), float(y1))
    vis, hid = [], []
    sx, sy, sz = S @ Rn, S @ Un, S @ Dn                   # (n, 2)
    if not tris:
        vis = [(sx[k, 0], sy[k, 0], sx[k, 1], sy[k, 1]) for k in range(len(S))]
        return {"vis": vis, "hid": hid, "bbox": bbox, "circles": circles, "axes": axes,
                "arcs": detect_arcs(vis, max(x1 - x0, y1 - y0, 1e-9) / res)}
    pix = max(x1 - x0, y1 - y0, 1e-9) / res
    nx, ny = int((x1 - x0) / pix) + 3, int((y1 - y0) / pix) + 3
    zbuf = np.full((ny, nx), -np.inf)
    tx, ty, tz = (Tr @ Rn - x0) / pix, (Tr @ Un - y0) / pix, Tr @ Dn
    for k in range(len(Tr)):
        ax, bx, cx = tx[k]
        ay, by, cy = ty[k]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        i0, i1 = max(int(math.floor(min(ax, bx, cx))), 0), min(int(math.ceil(max(ax, bx, cx))), nx - 1)
        j0, j1 = max(int(math.floor(min(ay, by, cy))), 0), min(int(math.ceil(max(ay, by, cy))), ny - 1)
        if i1 < i0 or j1 < j0:
            continue
        gx, gy = np.meshgrid(np.arange(i0, i1 + 1, dtype=float), np.arange(j0, j1 + 1, dtype=float))
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l3 = 1.0 - l1 - l2
        inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        if not inside.any():
            continue
        z = l1 * tz[k, 0] + l2 * tz[k, 1] + l3 * tz[k, 2]
        sub_z = zbuf[j0:j1 + 1, i0:i1 + 1]
        np.maximum(sub_z, np.where(inside, z, -np.inf), out=sub_z)
    # Tolérance adaptative : là où la profondeur varie fort (faces vues par la tranche, contours),
    # on évite de cacher une arête par la surface même qui la porte.
    zf = np.where(np.isfinite(zbuf), zbuf, np.nan)
    pad = np.pad(zf, 1, constant_values=np.nan)
    stack = np.stack([pad[1 + dy:1 + dy + ny, 1 + dx:1 + dx + nx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    import warnings
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        rng = np.nanmax(stack, axis=0) - np.nanmin(stack, axis=0)
    tolmap = 2.5 * pix + np.nan_to_num(rng, nan=0.0)
    for k in range(len(S)):
        ax_, ay_, bx_, by_ = sx[k, 0], sy[k, 0], sx[k, 1], sy[k, 1]
        L = math.hypot(bx_ - ax_, by_ - ay_)
        if L < 1e-12:
            continue
        n = max(2, int(L / pix * 1.5) + 1)
        tt = np.linspace(0.0, 1.0, n)
        px, py = ax_ + (bx_ - ax_) * tt, ay_ + (by_ - ay_) * tt
        pz = sz[k, 0] + (sz[k, 1] - sz[k, 0]) * tt
        ix = np.clip(np.rint((px - x0) / pix).astype(int), 0, nx - 1)
        iy = np.clip(np.rint((py - y0) / pix).astype(int), 0, ny - 1)
        ok = pz >= zbuf[iy, ix] - tolmap[iy, ix]
        start = 0
        for m in range(1, n + 1):
            if m == n or ok[m] != ok[start]:
                a_t = tt[start] if start == 0 else (tt[start - 1] + tt[start]) / 2
                b_t = tt[m - 1] if m == n else (tt[m - 1] + tt[m]) / 2
                piece = (ax_ + (bx_ - ax_) * a_t, ay_ + (by_ - ay_) * a_t,
                         ax_ + (bx_ - ax_) * b_t, ay_ + (by_ - ay_) * b_t)
                (vis if ok[start] else hid).append(piece)
                start = m
    vis, hid = merge_pieces(vis, pix), merge_pieces(hid, pix)
    arcs = detect_arcs(vis, pix)
    for arc in detect_arcs(hid, pix):
        if not any(math.hypot(arc[0] - b[0], arc[1] - b[1]) < 2 * pix and abs(arc[2] - b[2]) < 2 * pix
                   for b in arcs):
            arcs.append(arc)
    return {"vis": vis, "hid": hid, "bbox": bbox, "arcs": arcs,
            "circles": circles, "axes": axes}


def fit_circle(pts):
    A = np.array([[2 * x, 2 * y, 1.0] for x, y in pts])
    b = np.array([x * x + y * y for x, y in pts])
    (cx, cy, c), *_ = np.linalg.lstsq(A, b, rcond=None)
    r = math.sqrt(max(c + cx * cx + cy * cy, 0.0))
    res = max(abs(math.hypot(x - cx, y - cy) - r) for x, y in pts)
    return cx, cy, r, res


def detect_arcs(pieces, pix):
    """Arcs (congés, bords arrondis) formés par des suites de petits segments : [(cx, cy, r, a0, a1)], a0→a1 sens direct."""
    q = max(pix, 1e-9) * 2
    nodes, segs = {}, []
    for ax, ay, bx, by in pieces:
        ka, kb = (round(ax / q), round(ay / q)), (round(bx / q), round(by / q))
        if ka == kb:
            continue
        idx = len(segs)
        segs.append(((ax, ay), (bx, by), ka, kb))
        nodes.setdefault(ka, []).append(idx)
        nodes.setdefault(kb, []).append(idx)
    used, chains = set(), []
    starts = [k for k, v in nodes.items() if len(v) != 2] + list(nodes)
    for start in starts:
        for si in nodes[start]:
            if si in used:
                continue
            pts, cur, s_idx = [], start, si
            while s_idx is not None and s_idx not in used:
                used.add(s_idx)
                a, b, ka, kb = segs[s_idx]
                if not pts:
                    pts.append(a if ka == cur else b)
                nxt_key, nxt_pt = (kb, b) if ka == cur else (ka, a)
                pts.append(nxt_pt)
                cur = nxt_key
                cand = [i for i in nodes.get(cur, []) if i not in used]
                s_idx = cand[0] if len(nodes.get(cur, [])) == 2 and cand else None
            if len(pts) >= 4:
                chains.append(pts)
    arcs = []
    for pts in chains:
        closed = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < q
        turns = []
        for i in range(1, len(pts) - 1):
            v1 = (pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            v2 = (pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
            turns.append(math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1]))
        lens = [math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) for k in range(len(pts) - 1)]

        def similar(k):
            """Les segments k et k+1 ont des longueurs comparables (facettes d'un même arc)."""
            r_ = lens[k + 1] / max(lens[k], 1e-12)
            return 0.4 < r_ < 2.5

        def bend_ok(k):
            return math.radians(0.3) < abs(turns[k]) < math.radians(30) and similar(k)
        i = 0
        while i < len(turns):
            sign = 1 if turns[i] > 0 else -1
            if not bend_ok(i):
                i += 1
                continue
            j = i
            while j + 1 < len(turns) and bend_ok(j + 1) and (turns[j + 1] > 0) == (sign > 0):
                j += 1
            lo, hi = i, j + 2                       # points pts[lo..hi]
            while hi - lo >= 3:
                cx, cy, r, res = fit_circle(pts[lo:hi + 1])
                if res < 0.005 * r + 2 * pix:
                    break
                d_lo = math.hypot(pts[lo + 1][0] - pts[lo][0], pts[lo + 1][1] - pts[lo][1])
                d_hi = math.hypot(pts[hi][0] - pts[hi - 1][0], pts[hi][1] - pts[hi - 1][1])
                if d_lo >= d_hi:
                    lo += 1
                else:
                    hi -= 1
            if hi - lo >= 3:
                cx, cy, r, res = fit_circle(pts[lo:hi + 1])
                if res < 0.005 * r + 2 * pix and r > 2 * pix:
                    a0 = math.atan2(pts[lo][1] - cy, pts[lo][0] - cx)
                    a1 = math.atan2(pts[hi][1] - cy, pts[hi][0] - cx)
                    if sign < 0:
                        a0, a1 = a1, a0
                    span = (a1 - a0) % (2 * math.pi)
                    if not (closed and span > math.radians(340)) and span > math.radians(5):
                        arcs.append((float(cx), float(cy), float(r), a0, a0 + span))
            i = j + 1
    return arcs


def merge_pieces(pieces, tol):
    """Fusionne les morceaux de traits alignés et jointifs (pointillés réguliers, PDF plus léger)."""
    lines = {}
    for ax, ay, bx, by in pieces:
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        if L < 1e-12:
            continue
        ux, uy = dx / L, dy / L
        if ux < -1e-9 or (abs(ux) <= 1e-9 and uy < 0):
            ux, uy = -ux, -uy
        off = ax * uy - ay * ux
        key = (round(math.atan2(uy, ux), 4), round(off / max(tol, 1e-12)))
        t0, t1 = sorted((ax * ux + ay * uy, bx * ux + by * uy))
        lines.setdefault(key, (ux, uy, off, []))[3].append((t0, t1))
    out = []
    for ux, uy, off, iv in lines.values():
        iv.sort()
        cur = list(iv[0])
        for t0, t1 in iv[1:] + [(float("inf"), float("inf"))]:
            if t0 <= cur[1] + tol:
                cur[1] = max(cur[1], t1)
            else:
                # point de la droite : p = t*u + off*n, avec n = (uy, -ux)
                out.append((cur[0] * ux + off * uy, cur[0] * uy - off * ux,
                            cur[1] * ux + off * uy, cur[1] * uy - off * ux))
                cur = [t0, t1]
    return out


def mm_text(p, x, y, txt, size, align=Qt.AlignLeft | Qt.AlignBaseline, bold=False, angle=0.0):
    """Texte de hauteur `size` mm en (x, y) mm (le peintre est en millimètres)."""
    p.save()
    p.translate(x, y)
    if angle:
        p.rotate(angle)
    p.scale(0.1, 0.1)
    f = QFont("Arial")
    f.setPixelSize(max(1, int(round(size * 10 / 0.72))))
    f.setBold(bold)
    p.setFont(f)
    fm = p.fontMetrics()
    w = fm.horizontalAdvance(txt)
    dx = -w / 2 if align & Qt.AlignHCenter else (-w if align & Qt.AlignRight else 0)
    dy = fm.ascent() / 2 - fm.descent() / 2 if align & Qt.AlignVCenter else 0
    p.drawText(QPointF(dx, dy), txt)
    p.restore()


DIM_STYLE = {"h": 3.5, "dec": 2, "sep": ",", "arrow": 3.0}
DIM_RED = QColor(220, 30, 30)
_dim_color = [QColor(0, 0, 0)]


def dim_color():
    return _dim_color[0]


def fmt_dim(v, signed=False):
    """Valeur de cote selon le style : décimales, zéros inutiles retirés, virgule ou point."""
    dec = int(DIM_STYLE.get("dec", 2))
    s = f"{v:+.{dec}f}" if signed else f"{v:.{dec}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    if s in ("-0", "+0", ""):
        s = "0"
    return s.replace(".", DIM_STYLE.get("sep", ","))


def dim_parts(d, value, auto=""):
    """Texte d'une cote : (préfixe + valeur, tolérance, suffixe).
    Tolérance : None, ("inline", texte) ou ("stack", écart sup., écart inf.)."""
    d = d or {}
    num = auto + fmt_dim(value)
    if d.get("txt"):
        num = d["txt"].replace("<>", num)
    main = d.get("pre", "") + num
    tol = d.get("tol") or {}
    kind, out = tol.get("type", "none"), None
    if kind == "sym":
        out = ("inline", "±" + fmt_dim(abs(tol.get("up", 0.0))))
    elif kind == "dev":
        out = ("stack", fmt_dim(tol.get("up", 0.0), signed=tol.get("up", 0.0) != 0),
               fmt_dim(tol.get("low", 0.0), signed=tol.get("low", 0.0) != 0))
    elif kind == "fit" and tol.get("fit"):
        main += " " + tol["fit"]
    return main, out, d.get("suf", "")


def _font(size, bold=False):
    f = QFont("Arial")
    f.setPixelSize(max(1, int(round(size * 10 / 0.72))))
    f.setBold(bold)
    return f


def text_w(txt, size):
    return QFontMetricsF(_font(size)).horizontalAdvance(txt) / 10.0 if txt else 0.0


def label_width(parts):
    main, tol, suf = parts
    h = DIM_STYLE["h"]
    w = text_w(main, h)
    if tol:
        w += 0.6 + (text_w(tol[1], h) if tol[0] == "inline" else max(text_w(tol[1], h * 0.7), text_w(tol[2], h * 0.7)))
    if suf:
        w += 0.4 + text_w(suf, h)
    return w


def draw_label(p, x, y, ang, parts, center=True):
    """Dessine le texte d'une cote (ligne de base en x, y), tolérances superposées comprises."""
    main, tol, suf = parts
    h, hs = DIM_STYLE["h"], DIM_STYLE["h"] * 0.7
    total = label_width(parts)
    p.save()
    p.translate(x, y)
    if ang:
        p.rotate(ang)
    p.setPen(QPen(dim_color(), 0.18))
    xx = -total / 2 if center else 0.0
    mm_text(p, xx, 0, main, h)
    xx += text_w(main, h)
    if tol:
        xx += 0.6
        if tol[0] == "inline":
            mm_text(p, xx, 0, tol[1], h)
            xx += text_w(tol[1], h)
        else:
            mm_text(p, xx, -h * 0.5, tol[1], hs)
            mm_text(p, xx, 0, tol[2], hs)
            xx += max(text_w(tol[1], hs), text_w(tol[2], hs))
    if suf:
        mm_text(p, xx + 0.4, 0, suf, h)
    p.restore()
    return total


def mm_arrow(p, tip, frm, size=None):
    """Flèche pleine dont la pointe est en `tip`, orientée depuis `frm`."""
    size = size or DIM_STYLE["arrow"]
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    L = math.hypot(dx, dy)
    if L < 1e-9:
        return
    ux, uy = dx / L, dy / L
    w = size * 0.3
    p.setPen(Qt.NoPen)
    p.setBrush(dim_color())
    p.drawPolygon(QPolygonF([QPointF(*tip), QPointF(tip[0] - ux * size - uy * w, tip[1] - uy * size + ux * w),
                             QPointF(tip[0] - ux * size + uy * w, tip[1] - uy * size - ux * w)]))
    p.setBrush(Qt.NoBrush)


def thin_pen():
    return QPen(dim_color(), 0.18)


def text_angle(A, B):
    ang = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0]))
    if ang > 90.001 or ang < -90.001:
        ang += 180
    return ang


def mm_dim(p, a, b, off, value, ext_dir):
    """Cote d'encombrement entre a et b (mm papier), ligne de cote décalée de `off` selon ext_dir."""
    ex, ey = ext_dir
    A = (a[0] + ex * off, a[1] + ey * off)
    B = (b[0] + ex * off, b[1] + ey * off)
    p.setPen(thin_pen())
    for (px_, py_), (qx, qy) in ((a, A), (b, B)):
        p.drawLine(QPointF(px_ + ex * 1.0, py_ + ey * 1.0), QPointF(qx + ex * 2.0, qy + ey * 2.0))
    p.drawLine(QPointF(*A), QPointF(*B))
    if math.hypot(B[0] - A[0], B[1] - A[1]) < 1e-6:
        return
    mid = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    mm_arrow(p, A, mid)
    mm_arrow(p, B, mid)
    draw_label(p, mid[0] + ex * 1.2, mid[1] + ey * 1.2, text_angle(A, B), dim_parts(None, value))


def lin_orient(p1, p2, pos):
    """Sens d'une cote linéaire selon l'endroit où on la place (comme COTLIN d'AutoCAD)."""
    out_y = pos[1] < min(p1[1], p2[1]) or pos[1] > max(p1[1], p2[1])
    out_x = pos[0] < min(p1[0], p2[0]) or pos[0] > max(p1[0], p2[0])
    if out_y and not out_x:
        return "h"
    if out_x and not out_y:
        return "v"
    return "h" if abs(p2[0] - p1[0]) >= abs(p2[1] - p1[1]) else "v"


def lin_value(d):
    p1, p2 = d["p1"], d["p2"]
    if d["o"] == "h":
        return abs(p2[0] - p1[0])
    if d["o"] == "v":
        return abs(p2[1] - p1[1])
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def lin_paper(P1, P2, POS, o):
    """Pieds de la ligne de cote (papier) pour une cote h / v / a."""
    if o == "h":
        return (P1[0], POS[1]), (P2[0], POS[1])
    if o == "v":
        return (POS[0], P1[1]), (POS[0], P2[1])
    dx, dy = P2[0] - P1[0], P2[1] - P1[1]
    L = math.hypot(dx, dy) or 1e-9
    nx, ny = -dy / L, dx / L
    dd = (POS[0] - P1[0]) * nx + (POS[1] - P1[1]) * ny
    return (P1[0] + nx * dd, P1[1] + ny * dd), (P2[0] + nx * dd, P2[1] + ny * dd)


def draw_lin_dim(p, P1, P2, POS, o, value, d=None):
    A, B = lin_paper(P1, P2, POS, o)
    p.setPen(thin_pen())
    for Pt, F in ((P1, A), (P2, B)):
        dx, dy = F[0] - Pt[0], F[1] - Pt[1]
        L = math.hypot(dx, dy)
        if L > 1.0:
            ux, uy = dx / L, dy / L
            p.drawLine(QPointF(Pt[0] + ux * 1.0, Pt[1] + uy * 1.0), QPointF(F[0] + ux * 2.0, F[1] + uy * 2.0))
    p.drawLine(QPointF(*A), QPointF(*B))
    mid = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    mm_arrow(p, A, mid)
    mm_arrow(p, B, mid)
    ang = text_angle(A, B)
    nx, ny = math.sin(math.radians(ang)), -math.cos(math.radians(ang))
    draw_label(p, mid[0] + nx * 1.2, mid[1] + ny * 1.2, ang, dim_parts(d, value))


def dia_paper(C, r, AT):
    dx, dy = AT[0] - C[0], AT[1] - C[1]
    L = math.hypot(dx, dy) or 1e-9
    ux, uy = dx / L, dy / L
    return (C[0] - ux * r, C[1] - uy * r), (C[0] + ux * r, C[1] + uy * r), max(L, r)


def _shoulder(p, END, ux, parts):
    side = 1 if ux >= 0 else -1
    sh = label_width(parts) + 2.0
    p.setPen(thin_pen())
    p.drawLine(QPointF(*END), QPointF(END[0] + side * sh, END[1]))
    draw_label(p, END[0] + side * sh / 2, END[1] - 1.2, 0.0, parts)


def draw_dia_dim(p, C, r, AT, value, d=None):
    A, B, L = dia_paper(C, r, AT)
    ux, uy = (B[0] - A[0]) / (2 * r), (B[1] - A[1]) / (2 * r)
    END = (C[0] + ux * max(L, r + 4), C[1] + uy * max(L, r + 4))
    p.setPen(thin_pen())
    p.drawLine(QPointF(*A), QPointF(*END))
    mm_arrow(p, A, C)
    mm_arrow(p, B, C)
    _shoulder(p, END, ux, dim_parts(d, value, "Ø"))


def draw_rad_dim(p, C, r, AT, value, d=None):
    dx, dy = AT[0] - C[0], AT[1] - C[1]
    L = math.hypot(dx, dy) or 1e-9
    ux, uy = dx / L, dy / L
    A = (C[0] + ux * r, C[1] + uy * r)
    END = AT if L > r + 2 else (C[0] + ux * (r + 6), C[1] + uy * (r + 6))
    p.setPen(thin_pen())
    p.drawLine(QPointF(*C), QPointF(*END))
    mm_arrow(p, A, C)
    _shoulder(p, END, ux, dim_parts(d, value, "R"))


def line_inter(l1, l2):
    x1, y1, x2, y2 = l1
    x3, y3, x4, y4 = l2
    d1, d2 = (x2 - x1, y2 - y1), (x4 - x3, y4 - y3)
    den = d1[0] * d2[1] - d1[1] * d2[0]
    L1, L2 = math.hypot(*d1), math.hypot(*d2)
    if L1 < 1e-12 or L2 < 1e-12 or abs(den) < math.sin(math.radians(0.5)) * L1 * L2:
        return None
    t = ((x3 - x1) * d2[1] - (y3 - y1) * d2[0]) / den
    return (x1 + d1[0] * t, y1 + d1[1] * t), (d1[0] / L1, d1[1] / L1), (d2[0] / L2, d2[1] / L2)


def ang_geom(l1, l2, pos):
    """Sommet, angle de départ, ouverture (sens direct), rayon et valeur (°) d'une cote d'angle."""
    r = line_inter(l1, l2)
    if r is None:
        return None
    O, d1, d2 = r
    w = (pos[0] - O[0], pos[1] - O[1])
    R = math.hypot(*w)
    if R < 1e-12:
        return None
    aw = math.atan2(w[1], w[0])
    best = None
    for s1 in (1, -1):
        for s2 in (1, -1):
            a1 = math.atan2(s1 * d1[1], s1 * d1[0])
            a2 = math.atan2(s2 * d2[1], s2 * d2[0])
            span = (a2 - a1) % (2 * math.pi)
            start = a1
            if span > math.pi:
                start, span = a2, 2 * math.pi - span
            if (aw - start) % (2 * math.pi) <= span + 1e-9:
                if best is None or span < best[1]:
                    best = (start, span)
    if best is None:
        return None
    return O, best[0], best[1], R, math.degrees(best[1])


def ang_paper_points(to_p, O, start, span, R, n=40):
    return [to_p((O[0] + R * math.cos(start + span * i / n), O[1] + R * math.sin(start + span * i / n)))
            for i in range(n + 1)]


def draw_ang_dim(p, to_p, l1, l2, pos, d=None):
    g = ang_geom(l1, l2, pos)
    if g is None:
        return
    O, start, span, R, value = g
    pts = ang_paper_points(to_p, O, start, span, R)
    p.setPen(thin_pen())
    p.drawPolyline(QPolygonF([QPointF(*P) for P in pts]))
    mm_arrow(p, pts[0], pts[min(4, len(pts) - 1)])
    mm_arrow(p, pts[-1], pts[max(-5, -len(pts))])
    p.setPen(thin_pen())
    for line, end in ((l1, pts[0]), (l2, pts[-1])):
        a, b = to_p((line[0], line[1])), to_p((line[2], line[3]))
        near = min((a, b), key=lambda X: math.hypot(X[0] - end[0], X[1] - end[1]))
        dx, dy = end[0] - near[0], end[1] - near[1]
        L = math.hypot(dx, dy)
        on_seg = seg_dist2d(QPointF(*end), QPointF(*a), QPointF(*b)) < 0.5
        if L > 1.0 and not on_seg:
            ux, uy = dx / L, dy / L
            p.drawLine(QPointF(near[0] + ux * 1.0, near[1] + uy * 1.0), QPointF(end[0] + ux * 2.0, end[1] + uy * 2.0))
    mid = to_p((O[0] + R * math.cos(start + span / 2), O[1] + R * math.sin(start + span / 2)))
    Op = to_p(O)
    ox, oy = mid[0] - Op[0], mid[1] - Op[1]
    L = math.hypot(ox, oy) or 1e-9
    parts = dim_parts(d, value)
    parts = (parts[0] + ("" if (d or {}).get("txt") else "°"), parts[1], parts[2])
    draw_label(p, mid[0] + ox / L * 3.0, mid[1] + oy / L * 3.0 + 1.2, 0.0, parts)


def axis_pen():
    pen = QPen(QColor(0, 0, 0), 0.18)
    pen.setDashPattern([44.0, 8.0, 3.0, 8.0])
    return pen


def plan_layout(views, sheet, scale_label, show_iso):
    """Calcule l'échelle et la position des vues (projection européenne)."""
    W, H = SHEETS[sheet]
    m, cart_h, gap = 10.0, 34.0, 22.0
    area = (m + 5, m + 5, W - 2 * m - 10, H - 2 * m - cart_h - 10)
    bb = {k: v["bbox"] for k, v in views.items() if v["bbox"]}
    if "front" not in bb:
        return None
    fw, fh = bb["front"][2] - bb["front"][0], bb["front"][3] - bb["front"][1]
    tw, th = bb["top"][2] - bb["top"][0], bb["top"][3] - bb["top"][1]
    lw, lh = bb["left"][2] - bb["left"][0], bb["left"][3] - bb["left"][1]
    need_w = max(fw, tw) + lw
    need_h = max(fh, lh) + th
    fit = min((area[2] - 2 * gap) / max(need_w, 1e-9), (area[3] - 2 * gap) / max(need_h, 1e-9))
    if scale_label == "Auto":
        cands = [sc for sc in SCALES if sc[1] <= fit]
        label, k = cands[0] if cands else SCALES[-1]
    else:
        label, k = next(sc for sc in SCALES if sc[0] == scale_label)
    bw = max(fw, tw) * k + gap + lw * k
    bh = max(fh, lh) * k + gap + th * k
    ox = area[0] + gap * 0.6 + max(0.0, (area[2] - gap - bw) / 2) * 0.5
    oy = area[1] + gap * 0.6 + max(0.0, (area[3] - gap - bh) / 2) * 0.5
    place = {"front": (ox, oy), "left": (ox + max(fw, tw) * k + gap, oy),
             "top": (ox, oy + max(fh, lh) * k + gap)}
    out = {"k": k, "label": label, "W": W, "H": H, "m": m, "cart_h": cart_h, "place": place, "fit": fit}
    if show_iso and "iso" in bb:
        ix0 = place["left"][0]
        iy0 = place["top"][1]
        cw = area[0] + area[2] - ix0
        ch = area[1] + area[3] - iy0
        iw, ih = bb["iso"][2] - bb["iso"][0], bb["iso"][3] - bb["iso"][1]
        if cw > 25 and ch > 25:
            ki = min(cw / max(iw, 1e-9), ch / max(ih, 1e-9)) * 0.85
            out["iso"] = (ix0 + (cw - iw * ki) / 2, iy0 + (ch - ih * ki) / 2, ki)
    return out


def ann_bbox(ann):
    xs, ys = [], []
    for e in ann:
        if e["type"] == "text":
            pts = text_box(e)
        else:
            a, b, *_ = dim_points(e)
            h = 1.5 * e.get("h", DIM_TEXT_H)
            mid = mul(add(a, b), 0.5)
            pts = [a, b, tuple(e["p1"]), tuple(e["p2"]), (mid[0] - h, mid[1] - h, 0), (mid[0] + h, mid[1] + h, 0)]
        xs += [P[0] for P in pts]
        ys += [P[1] for P in pts]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def layout_2d(views, opts):
    """Dessin 2D : la vue de dessus seule, avec les cotes et les textes du dessin, centrée sur la feuille."""
    gb = views["top"]["bbox"]
    if gb is None:
        return None
    ab = ann_bbox(opts.get("ann") or []) or gb
    x0, y0, x1, y1 = min(gb[0], ab[0]), min(gb[1], ab[1]), max(gb[2], ab[2]), max(gb[3], ab[3])
    W, H = SHEETS[opts["sheet"]]
    m, cart_h = 10.0, 34.0
    ax, ay, aw, ah = m + 5, m + 5, W - 2 * m - 10, H - 2 * m - cart_h - 10
    bw, bh = max(x1 - x0, 1e-9), max(y1 - y0, 1e-9)
    fit = min(aw / bw, ah / bh)
    if opts["scale"] == "Auto":
        cands = [sc for sc in SCALES if sc[1] <= fit]
        label, k = cands[0] if cands else (f"1:{math.ceil(1 / fit)}", 1.0 / math.ceil(1 / fit))
    else:
        label, k = next(sc for sc in SCALES if sc[0] == opts["scale"])
    ox, oy = ax + (aw - bw * k) / 2, ay + (ah - bh * k) / 2
    return {"mode": "2d", "k": k, "label": label, "W": W, "H": H, "m": m, "cart_h": cart_h, "fit": fit,
            "place": {"top": (ox + (gb[0] - x0) * k, oy + (y1 - gb[3]) * k)}}


def layout_for(views, opts):
    if opts.get("mode") == "2d":
        return layout_2d(views, opts)
    return plan_layout(views, opts["sheet"], opts["scale"], opts["iso"])


def draw_model_annotation(p, e, to_p, k):
    """Dessine sur la feuille une cote ou un texte du dessin (peintre en millimètres)."""
    black = QColor(0, 0, 0)
    if e["type"] == "text":
        size = e["h"] * k
        if size < 0.2:
            return
        lines, _ = text_layout(e)
        P0 = to_p(e["p"])
        p.setPen(QPen(black, 0.18))
        p.save()
        p.translate(P0[0], P0[1])
        p.rotate(-e.get("rot", 0.0))
        for ln, x, y in lines:
            mm_text(p, x * k, -y * k, ln, size)
        p.restore()
        return
    a, b, wn, wl, L = dim_points(e)
    if L == 0:
        return
    th = e.get("h", DIM_TEXT_H) * k
    A, B = to_p(a), to_p(b)
    p.setPen(QPen(black, 0.18))
    for q, r in ((e["p1"], a), (e["p2"], b)):
        Q, R_ = to_p(q), to_p(r)
        dx, dy = R_[0] - Q[0], R_[1] - Q[1]
        lq = math.hypot(dx, dy)
        if lq > 1e-6:
            ux, uy, g = dx / lq, dy / lq, min(0.4 * th, lq)
            p.drawLine(QPointF(Q[0] + ux * g, Q[1] + uy * g), QPointF(R_[0] + ux * 0.6 * th, R_[1] + uy * 0.6 * th))
    p.drawLine(QPointF(*A), QPointF(*B))
    Ls = math.hypot(B[0] - A[0], B[1] - A[1])
    if Ls < 1e-6:
        return
    mid = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    size = min(th, Ls / 3)
    if not e.get("one"):
        mm_arrow(p, A, mid, size)
    mm_arrow(p, B, mid, size)
    p.setPen(QPen(black, 0.18))
    ang = text_angle(A, B)
    nx, ny = math.sin(math.radians(ang)), -math.cos(math.radians(ang))
    mm_text(p, mid[0] + nx * 0.35 * th, mid[1] + ny * 0.35 * th, dim_label(e, L), th, Qt.AlignHCenter, angle=ang)


def draw_sheet(p, views, opts):
    """Dessine la feuille complète, peintre en millimètres."""
    lay = layout_for(views, opts)
    DIM_STYLE.update({"h": 3.5, "dec": 2, "sep": ",", "arrow": 3.0})
    DIM_STYLE.update(opts.get("style") or {})
    _dim_color[0] = QColor(0, 0, 0)
    W, H = SHEETS[opts["sheet"]]
    p.fillRect(QRectF(0, 0, W, H), QColor(255, 255, 255))
    m = 10.0
    black = QColor(0, 0, 0)
    p.setPen(QPen(black, 0.7))
    p.drawRect(QRectF(m, m, W - 2 * m, H - 2 * m))
    if lay is None:
        mm_text(p, W / 2, H / 2, "Aucun objet à mettre en plan", 6, Qt.AlignHCenter)
        return None
    k = lay["k"]
    vis_pen = QPen(black, 0.5)
    vis_pen.setCapStyle(Qt.RoundCap)
    hid_pen = QPen(black, 0.25)
    hid_pen.setDashPattern([12.0, 6.0])

    def draw_view(key, ox, oy, kk, hidden):
        v = views[key]
        x0, y0, x1, y1 = v["bbox"]
        if hidden:
            p.setPen(hid_pen)
            for ax, ay, bx, by in v["hid"]:
                p.drawLine(QPointF(ox + (ax - x0) * kk, oy + (y1 - ay) * kk),
                           QPointF(ox + (bx - x0) * kk, oy + (y1 - by) * kk))
        p.setPen(vis_pen)
        for ax, ay, bx, by in v["vis"]:
            p.drawLine(QPointF(ox + (ax - x0) * kk, oy + (y1 - ay) * kk),
                       QPointF(ox + (bx - x0) * kk, oy + (y1 - by) * kk))
        return ox, oy, ox + (x1 - x0) * kk, oy + (y1 - y0) * kk

    if lay.get("mode") == "2d":
        ox, oy = lay["place"]["top"]
        draw_view("top", ox, oy, k, opts["hidden"])
        to_p, _ = view_to_paper(views, lay, "top")
        for e in opts.get("ann") or []:
            draw_model_annotation(p, e, to_p, k)
    else:
        rects = {}
        for key in ("front", "top", "left"):
            ox, oy = lay["place"][key]
            rects[key] = draw_view(key, ox, oy, k, opts["hidden"])
            if opts.get("axes", True):
                draw_center_lines(p, views[key], ox, oy, k)
            r = rects[key]
            if opts.get("labels", True):
                mm_text(p, (r[0] + r[2]) / 2, r[3] + 7, DRAW_VIEWS[key][2], 2.5, Qt.AlignHCenter)
        if "iso" in lay:
            ix, iy, ki = lay["iso"]
            r = draw_view("iso", ix, iy, ki, False)
            if opts.get("labels", True):
                mm_text(p, (r[0] + r[2]) / 2, r[3] + 7, DRAW_VIEWS["iso"][2] + " (sans échelle)", 2.5, Qt.AlignHCenter)
        if opts["dims"]:
            for key, (ox, oy, ox2, oy2) in rects.items():
                x0, y0, x1, y1 = views[key]["bbox"]
                if key in ("front", "left"):
                    mm_dim(p, (ox, oy), (ox2, oy), 8, x1 - x0, (0, -1))
                if key in ("front", "top"):
                    mm_dim(p, (ox, oy2), (ox, oy), 8, y1 - y0, (-1, 0))
    bad = opts.get("bad") or set()
    for i, d in enumerate(opts.get("dim_list", [])):
        _dim_color[0] = DIM_RED if i in bad else QColor(0, 0, 0)
        draw_detail_dim(p, views, lay, d)
    if opts.get("temp"):
        _dim_color[0] = QColor(30, 110, 220)
        draw_detail_dim(p, views, lay, opts["temp"])
    _dim_color[0] = QColor(0, 0, 0)
    # cartouche
    cw, ch = 140.0, lay["cart_h"]
    cx, cy = W - m - cw, H - m - ch
    p.setPen(QPen(black, 0.5))
    p.drawRect(QRectF(cx, cy, cw, ch))
    rows = [cy + 12, cy + 23]
    p.setPen(QPen(black, 0.25))
    for yy in rows:
        p.drawLine(QPointF(cx, yy), QPointF(cx + cw, yy))
    p.drawLine(QPointF(cx + 70, rows[0]), QPointF(cx + 70, cy + ch))
    p.drawLine(QPointF(cx + 105, rows[0]), QPointF(cx + 105, cy + ch))
    mm_text(p, cx + 2, cy + 3.5, "TITRE", 1.8)
    mm_text(p, cx + 3, cy + 9.5, opts["title"] or "Sans titre", 5, bold=True)
    mm_text(p, cx + 2, rows[0] + 3.2, "DESSINÉ PAR", 1.8)
    mm_text(p, cx + 3, rows[0] + 8.8, opts["author"], 3.5)
    mm_text(p, cx + 72, rows[0] + 3.2, "DATE", 1.8)
    mm_text(p, cx + 73, rows[0] + 8.8, opts["date"], 3.5)
    mm_text(p, cx + 107, rows[0] + 3.2, "ÉCHELLE", 1.8)
    mm_text(p, cx + 108, rows[0] + 8.8, lay["label"], 3.5, bold=True)
    mm_text(p, cx + 2, rows[1] + 3.2, "LOGICIEL", 1.8)
    mm_text(p, cx + 3, rows[1] + 8.8, APP_NAME, 3.5)
    mm_text(p, cx + 72, rows[1] + 3.2, "FORMAT", 1.8)
    mm_text(p, cx + 73, rows[1] + 8.8, opts["sheet"].split()[0], 3.5)
    mm_text(p, cx + 107, rows[1] + 3.2, "PROJECTION", 1.8)
    # symbole de projection européenne (1er dièdre) : tronc de cône vu de côté puis de face
    sx, sy = cx + 110, rows[1] + 5.5
    p.setPen(QPen(black, 0.25))
    p.drawPolygon(QPolygonF([QPointF(sx, sy + 1.5), QPointF(sx + 9, sy), QPointF(sx + 9, sy + 5),
                             QPointF(sx, sy + 3.5)]))
    p.drawEllipse(QPointF(sx + 18, sy + 2.5), 2.5, 2.5)
    p.drawEllipse(QPointF(sx + 18, sy + 2.5), 1.0, 1.0)
    return lay


def view_to_paper(views, lay, key):
    """Fonctions de passage modèle 2D ↔ papier pour une vue (face, dessus, gauche)."""
    x0, y0, x1, y1 = views[key]["bbox"]
    ox, oy = lay["place"][key]
    k = lay["k"]
    return (lambda P: (ox + (P[0] - x0) * k, oy + (y1 - P[1]) * k),
            lambda Q: (x0 + (Q[0] - ox) / k, y1 - (Q[1] - oy) / k))


def draw_center_lines(p, v, ox, oy, k):
    x0, y0, x1, y1 = v["bbox"]

    def tp(x, y):
        return QPointF(ox + (x - x0) * k, oy + (y1 - y) * k)
    p.setPen(axis_pen())
    ext = 3.0 / k
    biggest = {}
    for cx, cy, r in v["circles"]:
        biggest[(cx, cy)] = max(biggest.get((cx, cy), 0.0), r)
    for (cx, cy), r in biggest.items():
        e = r + ext
        p.drawLine(tp(cx - e, cy), tp(cx + e, cy))
        p.drawLine(tp(cx, cy - e), tp(cx, cy + e))
    for dx, dy, off, t0, t1, r in v["axes"]:
        a, b = t0 - ext, t1 + ext
        p.drawLine(tp(a * dx + off * dy, a * dy - off * dx), tp(b * dx + off * dy, b * dy - off * dx))


def draw_detail_dim(p, views, lay, d):
    if d.get("v") not in lay["place"] or not views[d["v"]]["bbox"]:
        return
    to_p, _ = view_to_paper(views, lay, d["v"])
    if d["t"] == "lin":
        draw_lin_dim(p, to_p(d["p1"]), to_p(d["p2"]), to_p(d["pos"]), d["o"], lin_value(d), d)
    elif d["t"] == "dia":
        C = to_p(d["c"])
        draw_dia_dim(p, C, d["r"] * lay["k"], to_p(d["at"]), 2 * d["r"], d)
    elif d["t"] == "rad":
        draw_rad_dim(p, to_p(d["c"]), d["r"] * lay["k"], to_p(d["at"]), d["r"], d)
    elif d["t"] == "ang":
        draw_ang_dim(p, to_p, d["l1"], d["l2"], d["pos"], d)


def dim_distance(views, lay, d, Q):
    """Distance (mm papier) entre un clic et une cote, pour la supprimer."""
    if d.get("v") not in lay["place"]:
        return 1e9
    to_p, _ = view_to_paper(views, lay, d["v"])
    q = QPointF(*Q)
    if d["t"] == "lin":
        A, B = lin_paper(to_p(d["p1"]), to_p(d["p2"]), to_p(d["pos"]), d["o"])
    elif d["t"] == "dia":
        A, B, L = dia_paper(to_p(d["c"]), d["r"] * lay["k"], to_p(d["at"]))
    elif d["t"] == "rad":
        A, B = to_p(d["c"]), to_p(d["at"])
    else:
        g = ang_geom(d["l1"], d["l2"], d["pos"])
        if g is None:
            return 1e9
        pts = ang_paper_points(to_p, g[0], g[1], g[2], g[3], 20)
        return min(seg_dist2d(q, QPointF(*a), QPointF(*b)) for a, b in zip(pts, pts[1:]))
    return seg_dist2d(q, QPointF(*A), QPointF(*B))


class SheetPreview(QWidget):
    def __init__(self, dlg):
        super().__init__()
        self.dlg = dlg
        self.setMinimumSize(560, 400)
        self.setMouseTracking(True)
        self.tf = (0.0, 0.0, 1.0)

    def to_paper(self, pos):
        ox, oy, k = self.tf
        return ((pos.x() - ox) / k, (pos.y() - oy) / k)

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self.dlg.sheet_click(self.to_paper(ev.position()))
        elif ev.button() == Qt.RightButton:
            self.dlg.cancel_dim()

    def mouseMoveEvent(self, ev):
        self.dlg.sheet_move(self.to_paper(ev.position()))

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(70, 76, 84))
        W, H = SHEETS[self.dlg.opts()["sheet"]]
        k = min((self.width() - 30) / W, (self.height() - 30) / H)
        ox, oy = (self.width() - W * k) / 2, (self.height() - H * k) / 2
        self.tf = (ox, oy, k)
        p.fillRect(QRectF(ox + 4, oy + 4, W * k, H * k), QColor(30, 30, 30, 120))
        p.translate(ox, oy)
        p.scale(k, k)
        draw_sheet(p, self.dlg.views(), self.dlg.opts(temp=True))
        snap = self.dlg.snap_mark
        if snap is not None:
            p.setPen(QPen(QColor(0, 160, 60), 0.4))
            p.drawRect(QRectF(snap[0] - 1.5, snap[1] - 1.5, 3.0, 3.0))
        p.end()


class PlanDialog(QDialog):
    """Mise en plan : vues normalisées, cotes d'encombrement, cartouche, export PDF et impression."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("Mise en plan — " + APP_NAME)
        self.resize(1150, 720)
        self._views = None
        form = QFormLayout()
        self.sheet = QComboBox()
        self.sheet.addItems(list(SHEETS))
        self.scale = QComboBox()
        self.scale.addItems(["Auto"] + [s for s, _ in SCALES])
        self.hidden = QCheckBox("Arêtes cachées (pointillés)")
        self.hidden.setChecked(True)
        self.iso = QCheckBox("Perspective isométrique")
        self.iso.setChecked(True)
        self.dims = QCheckBox("Cotes d'encombrement")
        self.dims.setChecked(True)
        self.axes = QCheckBox("Traits d'axe")
        self.axes.setChecked(True)
        self.labels = QCheckBox("Noms des vues")
        self.labels.setChecked(True)
        saved = dict(win.doc.plan.get("opts", {}))
        self.dim_list = [dict(d) for d in win.doc.plan.get("dims", [])]
        self.mode, self.pending, self.temp, self.snap_mark = None, [], None, None
        self.series, self.moving = None, None
        self.style = dict(saved.get("style") or {"h": 3.5, "dec": 2, "sep": ",", "arrow": 3.0})
        name = win.doc.path.replace("\\", "/").split("/")[-1].rsplit(".", 1)[0] if win.doc.path else ""
        self.title = QLineEdit(name)
        self.author = QLineEdit()
        self.date = QLineEdit(QDate.currentDate().toString("dd/MM/yyyy"))
        self.content = QComboBox()
        self.content.addItems(["Pièce 3D : vues normalisées", "Dessin 2D : vue de dessus, cotes et textes"])
        has_solid = any(e["type"] == "solid" for e in win.doc.entities)
        self.content.setCurrentIndex(0 if has_solid else 1)
        form.addRow("Contenu :", self.content)
        form.addRow("Format :", self.sheet)
        form.addRow("Échelle :", self.scale)
        form.addRow(self.hidden)
        form.addRow(self.iso)
        form.addRow(self.dims)
        form.addRow(self.axes)
        form.addRow(self.labels)
        form.addRow("Titre :", self.title)
        form.addRow("Dessiné par :", self.author)
        form.addRow("Date :", self.date)
        self.info = QLabel()
        self.info.setWordWrap(True)
        form.addRow(self.info)
        if saved:
            self.sheet.setCurrentText(saved.get("sheet", self.sheet.currentText()))
            self.scale.setCurrentText(saved.get("scale", "Auto"))
            if "mode" in saved:
                self.content.setCurrentIndex(1 if saved["mode"] == "2d" else 0)
            for box, key in ((self.hidden, "hidden"), (self.iso, "iso"), (self.dims, "dims"), (self.axes, "axes"),
                             (self.labels, "labels")):
                box.setChecked(saved.get(key, box.isChecked()))
            self.title.setText(saved.get("title", self.title.text()))
            self.author.setText(saved.get("author", ""))
        dim_box = QVBoxLayout()
        dim_box.addWidget(QLabel("<b>Cotes de détail</b>"))
        self.mode_btns = {}
        grid = QGridLayout()
        for n, (key, label) in enumerate((("lin", "Linéaire"), ("chain", "En série"), ("base", "En parallèle"),
                                          ("dia", "Diamètre"), ("rad", "Rayon"), ("ang", "Angle"),
                                          ("edit", "Modifier / tolérance"), ("move", "Déplacer"),
                                          ("del", "Supprimer"))):
            b = QPushButton(label)
            b.setCheckable(True)
            b.clicked.connect(lambda on, k=key: self.set_mode(k if on else None))
            self.mode_btns[key] = b
            grid.addWidget(b, n // 2, n % 2)
        b_style = QPushButton("Style de cote…")
        b_style.clicked.connect(self.edit_style)
        b_clear = QPushButton("Effacer toutes")
        b_clear.clicked.connect(self.clear_dims)
        grid.addWidget(b_style, 5, 0)
        grid.addWidget(b_clear, 5, 1)
        dim_box.addLayout(grid)
        self.help = QLabel()
        self.help.setWordWrap(True)
        self.help.setStyleSheet("color: #7fb3e6;")
        dim_box.addWidget(self.help)
        b_pdf = QPushButton("Exporter en PDF…")
        b_pdf.clicked.connect(self.export_pdf)
        b_print = QPushButton("Imprimer…")
        b_print.clicked.connect(self.print_sheet)
        b_print.setEnabled(HAS_PRINT)
        b_close = QPushButton("Fermer")
        b_close.clicked.connect(self.accept)
        left = QVBoxLayout()
        left.addLayout(form)
        left.addLayout(dim_box)
        left.addStretch(1)
        for b in (b_pdf, b_print, b_close):
            left.addWidget(b)
        lw = QWidget()
        lw.setLayout(left)
        lw.setFixedWidth(300)
        self.preview = SheetPreview(self)
        lay = QHBoxLayout(self)
        lay.addWidget(lw)
        lay.addWidget(self.preview, 1)
        self.content.currentIndexChanged.connect(self.content_changed)
        self.content_changed()
        for wdg in (self.sheet, self.scale):
            wdg.currentIndexChanged.connect(self.refresh)
        for wdg in (self.hidden, self.iso, self.dims, self.axes, self.labels):
            wdg.toggled.connect(self.refresh)
        for wdg in (self.title, self.author, self.date):
            wdg.textChanged.connect(self.refresh)
        self.refresh()

    def views(self):
        if self._views is None:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                self._views = {k: compute_view(self.win.doc, y, pi) for k, (y, pi, _) in DRAW_VIEWS.items()}
            finally:
                QApplication.restoreOverrideCursor()
        return self._views

    def opts(self, temp=False):
        o = {"sheet": self.sheet.currentText(), "scale": self.scale.currentText(),
             "hidden": self.hidden.isChecked(), "iso": self.iso.isChecked(), "dims": self.dims.isChecked(),
             "axes": self.axes.isChecked(), "labels": self.labels.isChecked(), "title": self.title.text(), "author": self.author.text(),
             "date": self.date.text(), "dim_list": self.dim_list, "style": self.style,
             "mode": "2d" if self.content.currentIndex() == 1 else "3d"}
        if o["mode"] == "2d":
            o["ann"] = [e for e in self.win.doc.entities if e["type"] in ("dim", "text")]
        if temp:
            if self.temp:
                o["temp"] = self.temp
            o["bad"] = self.bad_dims()
        return o

    def content_changed(self):
        flat = self.content.currentIndex() == 1
        for box in (self.iso, self.dims, self.axes, self.labels):
            box.setEnabled(not flat)
        if hasattr(self, "preview"):
            self.cancel_dim()
            self.refresh()

    def layout_now(self):
        o = self.opts()
        return layout_for(self.views(), o)

    def save_plan(self):
        o = self.opts()
        keep = {k: o[k] for k in ("sheet", "scale", "hidden", "iso", "dims", "axes", "labels", "title", "author",
                                  "style", "mode")}
        self.win.doc.plan = {"opts": keep, "dims": self.dim_list}
        self.win.doc.dirty = True
        self.win.update_title()

    def done(self, r):
        self.save_plan()
        super().done(r)

    # ---- cotes de détail
    HELP = {"lin": "Cliquez le 1er point puis le 2e (accrochage aux extrémités et aux centres), "
                   "puis l'emplacement de la cote. Clic droit : annuler.",
            "chain": "Cotation en série : 1er point, 2e point, emplacement, puis cliquez les points suivants "
                     "(chaque cote part de la précédente). Clic droit : terminer.",
            "base": "Cotation en parallèle : point de référence, 2e point, emplacement, puis les points suivants "
                    "(toutes les cotes partent de la référence). Clic droit : terminer.",
            "dia": "Cliquez un cercle (dans une vue où il apparaît rond), puis l'emplacement du texte.",
            "rad": "Cliquez un arc (congé, bord arrondi) ou un cercle, puis l'emplacement du texte.",
            "ang": "Cliquez une 1re ligne, puis une 2e, puis l'emplacement de la cote (il choisit l'angle coté).",
            "edit": "Cliquez une cote pour changer son texte ou ajouter une tolérance (±, écarts, H7…).",
            "move": "Cliquez une cote, déplacez la souris, puis cliquez pour la poser. Clic droit : annuler.",
            "del": "Cliquez une cote pour la supprimer."}

    def set_mode(self, mode):
        self.cancel_dim()
        self.mode = mode
        for k, b in self.mode_btns.items():
            b.setChecked(k == mode)
        self.help.setText(self.HELP.get(mode, ""))
        self.preview.update()

    def cancel_dim(self):
        if self.moving is not None:
            i, key, backup = self.moving
            if i < len(self.dim_list):
                self.dim_list[i][key] = backup
        self.pending, self.temp, self.series, self.moving = [], None, None, None
        if self.mode:
            self.help.setText(self.HELP.get(self.mode, ""))
        self.preview.update()

    def clear_dims(self):
        if self.dim_list and QMessageBox.question(self, APP_NAME, "Effacer toutes les cotes de détail ?") \
                == QMessageBox.Yes:
            self.dim_list = []
            self.cancel_dim()
            self.save_plan()
            self.refresh()

    def edit_style(self):
        dlg = DimStyleDialog(self, self.style)
        if dlg.exec() == QDialog.Accepted:
            self.style = dlg.values()
            self.save_plan()
            self.refresh()

    def bad_dims(self):
        views = self.views()
        return {i for i, d in enumerate(self.dim_list) if not dim_ok(views, d)}

    def view_at(self, lay, Q, margin=0.0):
        for key in ("front", "top", "left"):
            v = self.views()[key]
            if not v["bbox"]:
                continue
            if key not in lay["place"]:
                continue
            ox, oy = lay["place"][key]
            x0, y0, x1, y1 = v["bbox"]
            w, h = (x1 - x0) * lay["k"], (y1 - y0) * lay["k"]
            if ox - margin <= Q[0] <= ox + w + margin and oy - margin <= Q[1] <= oy + h + margin:
                return key
        return None

    def snap(self, lay, key, Q):
        """Point accroché (coordonnées modèle de la vue) le plus proche de Q, à 3 mm près."""
        v = self.views()[key]
        to_p, to_m = view_to_paper(self.views(), lay, key)
        cands = [(x, y) for x, y, _ in v["circles"]] + [(a[0], a[1]) for a in v.get("arcs", [])]
        for ax, ay, bx, by in v["vis"] + v["hid"]:
            cands += [(ax, ay), (bx, by)]
        best, bd = None, 3.0
        for c in cands:
            P = to_p(c)
            dd = math.hypot(P[0] - Q[0], P[1] - Q[1])
            if dd < bd:
                best, bd = c, dd
        return best

    def nearest_dim(self, lay, Q):
        views = self.views()
        best = min(range(len(self.dim_list)), key=lambda i: dim_distance(views, lay, self.dim_list[i], Q),
                   default=None)
        if best is not None and dim_distance(views, lay, self.dim_list[best], Q) < 3.0:
            return best
        return None

    def series_dim(self, pt):
        """Cote suivante d'une cotation en série ou en parallèle, jusqu'au point `pt`."""
        s = self.series
        if s["mode"] == "chain":
            return {"t": "lin", "v": s["key"], "p1": list(s["last"]), "p2": list(pt), "pos": list(s["pos"]),
                    "o": s["o"]}
        pos = list(s["pos"])
        ax = 1 if s["o"] == "h" else 0
        pos[ax] += s["dir"] * s["gap"] * s["n"]
        return {"t": "lin", "v": s["key"], "p1": list(s["base"]), "p2": list(pt), "pos": pos, "o": s["o"]}

    def sheet_move(self, Q):
        lay = self.layout_now()
        self.snap_mark = None
        if lay is None or self.mode is None:
            return
        views = self.views()
        if self.moving is not None:
            i, key, _ = self.moving
            d = self.dim_list[i]
            d[key] = list(view_to_paper(views, lay, d["v"])[1](Q))
        elif self.mode in ("lin", "chain", "base"):
            key = self.series["key"] if self.series else (
                self.pending[0][0] if self.pending else self.view_at(lay, Q, 4.0))
            if key and (len(self.pending) < 2 or self.series):
                s = self.snap(lay, key, Q)
                if s is not None:
                    self.snap_mark = view_to_paper(views, lay, key)[0](s)
            if self.series:
                s = self.snap(lay, key, Q)
                pt = s if s is not None else view_to_paper(views, lay, key)[1](Q)
                self.temp = self.series_dim(pt)
            elif len(self.pending) == 2:
                key, p1 = self.pending[0]
                _, p2 = self.pending[1]
                pos = view_to_paper(views, lay, key)[1](Q)
                self.temp = {"t": "lin", "v": key, "p1": p1, "p2": p2, "pos": list(pos),
                             "o": lin_orient(p1, p2, pos)}
        elif self.mode in ("dia", "rad") and self.pending:
            key, c, r = self.pending[0]
            at = view_to_paper(views, lay, key)[1](Q)
            self.temp = {"t": self.mode, "v": key, "c": c, "r": r, "at": list(at)}
        elif self.mode == "ang" and len(self.pending) == 2:
            key, l1 = self.pending[0]
            _, l2 = self.pending[1]
            pos = view_to_paper(views, lay, key)[1](Q)
            self.temp = {"t": "ang", "v": key, "l1": l1, "l2": l2, "pos": list(pos)}
        self.preview.update()

    def pick_round(self, lay, key, Q, arcs_too):
        """Cercle ou arc de la vue `key` sous le clic : (centre, rayon) ou None."""
        v = self.views()[key]
        to_p, to_m = view_to_paper(self.views(), lay, key)
        best, bd = None, 2.5
        for cx, cy, r in v["circles"]:
            C = to_p((cx, cy))
            dd = abs(math.hypot(Q[0] - C[0], Q[1] - C[1]) - r * lay["k"])
            if dd < bd:
                best, bd = ([cx, cy], r), dd
        if arcs_too:
            M_ = to_m(Q)
            for cx, cy, r, a0, a1 in v.get("arcs", []):
                C = to_p((cx, cy))
                dd = abs(math.hypot(Q[0] - C[0], Q[1] - C[1]) - r * lay["k"])
                a = math.atan2(M_[1] - cy, M_[0] - cx)
                if dd < bd and (a - a0) % (2 * math.pi) <= (a1 - a0) + math.radians(8):
                    best, bd = ([cx, cy], r), dd
        return best

    def pick_line(self, lay, key, Q):
        to_p, _ = view_to_paper(self.views(), lay, key)
        best, bd = None, 2.5
        for ax, ay, bx, by in self.views()[key]["vis"]:
            A, B = to_p((ax, ay)), to_p((bx, by))
            if math.hypot(B[0] - A[0], B[1] - A[1]) < 2.0:
                continue
            dd = seg_dist2d(QPointF(*Q), QPointF(*A), QPointF(*B))
            if dd < bd:
                best, bd = [ax, ay, bx, by], dd
        return best

    def add_dim(self, d):
        self.dim_list.append(d)
        self.save_plan()
        self.refresh()

    def sheet_click(self, Q):
        lay = self.layout_now()
        if lay is None or self.mode is None:
            return
        views = self.views()
        if self.moving is not None:
            self.sheet_move(Q)
            self.moving = None
            self.save_plan()
            self.refresh()
            self.help.setText(self.HELP["move"])
            return
        if self.mode in ("del", "edit", "move"):
            i = self.nearest_dim(lay, Q)
            if i is None:
                self.help.setText("Aucune cote ici : cliquez sur la ligne de cote.")
                return
            d = self.dim_list[i]
            if self.mode == "del":
                del self.dim_list[i]
                self.save_plan()
                self.refresh()
            elif self.mode == "edit":
                dlg = DimEditDialog(self, d)
                if dlg.exec() == QDialog.Accepted:
                    dlg.apply(d)
                    self.save_plan()
                    self.refresh()
            else:
                key = "at" if d["t"] in ("dia", "rad") else "pos"
                self.moving = (i, key, list(d[key]))
                self.help.setText("Déplacez la souris puis cliquez pour poser la cote (clic droit : annuler).")
            self.preview.update()
            return
        if self.mode in ("lin", "chain", "base"):
            if self.series:
                s = self.snap(lay, self.series["key"], Q)
                pt = s if s is not None else view_to_paper(views, lay, self.series["key"])[1](Q)
                d = self.series_dim(pt)
                if lin_value(d) < 1e-9:
                    return
                self.add_dim(d)
                self.series["last"] = list(pt)
                self.series["n"] += 1
                return
            if len(self.pending) < 2:
                key = self.pending[0][0] if self.pending else self.view_at(lay, Q, 4.0)
                if key is None:
                    self.help.setText("Cliquez à l'intérieur d'une vue (face, dessus ou gauche).")
                    return
                s = self.snap(lay, key, Q)
                pt = list(s) if s is not None else list(view_to_paper(views, lay, key)[1](Q))
                if self.pending and math.hypot(pt[0] - self.pending[0][1][0], pt[1] - self.pending[0][1][1]) < 1e-9:
                    return
                self.pending.append((key, pt))
                self.help.setText("Cliquez maintenant le 2e point." if len(self.pending) == 1
                                  else "Placez la cote (au-dessus / en dessous : horizontale ; à côté : verticale).")
            else:
                self.sheet_move(Q)
                d = self.temp
                self.add_dim(d)
                self.pending, self.temp = [], None
                if self.mode in ("chain", "base") and d["o"] in ("h", "v"):
                    ax = 1 if d["o"] == "h" else 0
                    sign = 1.0 if d["pos"][ax] >= d["p1"][ax] else -1.0
                    self.series = {"mode": self.mode, "key": d["v"], "o": d["o"], "pos": list(d["pos"]),
                                   "base": list(d["p1"]), "last": list(d["p2"]), "n": 1, "dir": sign,
                                   "gap": 7.0 / lay["k"]}
                    self.help.setText("Cliquez les points suivants. Clic droit : terminer.")
                else:
                    self.help.setText(self.HELP[self.mode])
        elif self.mode in ("dia", "rad"):
            if not self.pending:
                key = self.view_at(lay, Q, 2.0)
                if key is None:
                    return
                best = self.pick_round(lay, key, Q, arcs_too=(self.mode == "rad"))
                if best is None:
                    self.help.setText("Rien à coter ici : cliquez sur le contour d'un cercle"
                                      + (" ou d'un arc." if self.mode == "rad" else " vu rond."))
                    return
                self.pending = [(key, best[0], best[1])]
                self.help.setText("Placez maintenant le texte de la cote.")
            else:
                self.sheet_move(Q)
                self.add_dim(self.temp)
                self.pending, self.temp = [], None
                self.help.setText(self.HELP[self.mode])
        elif self.mode == "ang":
            if len(self.pending) < 2:
                key = self.pending[0][0] if self.pending else self.view_at(lay, Q, 2.0)
                if key is None:
                    return
                line = self.pick_line(lay, key, Q)
                if line is None:
                    self.help.setText("Cliquez sur une ligne visible de la vue.")
                    return
                if self.pending and line_inter(self.pending[0][1], line) is None:
                    self.help.setText("Ces deux lignes sont parallèles : choisissez-en une autre.")
                    return
                self.pending.append((key, line))
                self.help.setText("Cliquez la 2e ligne." if len(self.pending) == 1
                                  else "Placez la cote : son emplacement choisit l'angle coté.")
            else:
                self.sheet_move(Q)
                if self.temp and ang_geom(self.temp["l1"], self.temp["l2"], self.temp["pos"]):
                    self.add_dim(self.temp)
                self.pending, self.temp = [], None
                self.help.setText(self.HELP["ang"])
        self.preview.update()

    def refresh(self):
        lay = layout_for(self.views(), self.opts())
        if lay is None:
            self.info.setText("Rien à mettre en plan : dessinez d'abord un objet.")
        else:
            warn = ""
            if self.opts()["scale"] != "Auto" and lay["k"] > lay["fit"] * 1.001:
                warn = "\n⚠ Cette échelle déborde de la feuille : choisissez une échelle plus petite ou un format plus grand."
            bad = len(self.bad_dims())
            if bad:
                warn += (f"\n⚠ {bad} cote(s) ne correspondent plus à la pièce (en rouge) : "
                         "déplacez-les, refaites-les ou supprimez-les.")
            self.info.setText(f"Échelle utilisée : {lay['label']}{warn}")
        self.preview.update()

    def export_pdf(self):
        if not HAS_PDF:
            QMessageBox.warning(self, APP_NAME, "L'export PDF n'est pas disponible sur cette installation.")
            return
        bad = len(self.bad_dims())
        if bad and QMessageBox.question(
                self, APP_NAME, f"{bad} cote(s) ne correspondent plus à la pièce (en rouge dans l'aperçu).\n"
                                "Exporter quand même ?") != QMessageBox.Yes:
            return
        base = self.title.text().strip() or "mise_en_plan"
        path, _ = QFileDialog.getSaveFileName(self, "Exporter en PDF", base + ".pdf", "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            write_pdf(path, self.views(), self.opts())
        except Exception as ex:
            QMessageBox.critical(self, APP_NAME, f"Échec de l'export PDF :\n{ex}")
            return
        self.win.log(f"Mise en plan exportée : {path}")
        QMessageBox.information(self, APP_NAME, f"PDF enregistré :\n{path}")

    def print_sheet(self):
        W, H = SHEETS[self.opts()["sheet"]]
        printer = QPrinter(QPrinter.HighResolution)
        printer.setPageSize(QPageSize(QPageSize.A3 if W > 300 else QPageSize.A4))
        printer.setPageOrientation(QPageLayout.Landscape)
        printer.setFullPage(True)
        dlg = QPrintDialog(printer, self)
        if dlg.exec() != QDialog.Accepted:
            return
        p = QPainter(printer)
        k = printer.resolution() / 25.4
        p.scale(k, k)
        draw_sheet(p, self.views(), self.opts())
        p.end()
        self.win.log("Mise en plan envoyée à l'imprimante.")


class DimEditDialog(QDialog):
    """Texte et tolérance d'une cote : préfixe, valeur remplacée, suffixe, ±, écarts, ajustement ISO."""

    def __init__(self, parent, d):
        super().__init__(parent)
        self.setWindowTitle("Modifier la cote")
        tol = d.get("tol") or {}
        form = QFormLayout(self)
        self.pre = QLineEdit(d.get("pre", ""))
        self.pre.setPlaceholderText("ex. 4× ")
        self.txt = QLineEdit(d.get("txt", ""))
        self.txt.setPlaceholderText("vide = valeur mesurée ; <> = valeur mesurée dans un texte")
        self.suf = QLineEdit(d.get("suf", ""))
        self.suf.setPlaceholderText("ex.  prof. 10")
        self.kind = QComboBox()
        self.kind.addItems(["Aucune", "Symétrique (±)", "Écarts (sup. / inf.)", "Ajustement ISO (H7, g6…)"])
        self.kind.setCurrentIndex({"none": 0, "sym": 1, "dev": 2, "fit": 3}.get(tol.get("type", "none"), 0))
        self.up = QLineEdit(fmt_len(tol.get("up", 0.1)) if "up" in tol else "0.1")
        self.low = QLineEdit(fmt_len(tol.get("low", -0.1)) if "low" in tol else "-0.1")
        self.fit = QLineEdit(tol.get("fit", "H7"))
        form.addRow("Préfixe :", self.pre)
        form.addRow("Texte :", self.txt)
        form.addRow("Suffixe :", self.suf)
        form.addRow("Tolérance :", self.kind)
        form.addRow("Écart supérieur (ou ±) :", self.up)
        form.addRow("Écart inférieur :", self.low)
        form.addRow("Ajustement :", self.fit)
        btns = QHBoxLayout()
        ok, cancel = QPushButton("OK"), QPushButton("Annuler")
        ok.setDefault(True)
        ok.clicked.connect(self.check_accept)
        cancel.clicked.connect(self.reject)
        btns.addStretch(1)
        btns.addWidget(ok)
        btns.addWidget(cancel)
        form.addRow(btns)
        self.kind.currentIndexChanged.connect(self.update_fields)
        self.update_fields()

    def update_fields(self):
        k = self.kind.currentIndex()
        self.up.setEnabled(k in (1, 2))
        self.low.setEnabled(k == 2)
        self.fit.setEnabled(k == 3)

    @staticmethod
    def num(txt):
        return float(txt.strip().replace(",", ".").replace("+", ""))

    def check_accept(self):
        try:
            if self.kind.currentIndex() in (1, 2):
                self.num(self.up.text())
            if self.kind.currentIndex() == 2:
                self.num(self.low.text())
        except ValueError:
            QMessageBox.warning(self, APP_NAME, "Les écarts doivent être des nombres (ex. 0,1 ou -0,05).")
            return
        self.accept()

    def apply(self, d):
        for key, w in (("pre", self.pre), ("txt", self.txt), ("suf", self.suf)):
            if w.text():
                d[key] = w.text()
            else:
                d.pop(key, None)
        k = self.kind.currentIndex()
        if k == 0:
            d.pop("tol", None)
        elif k == 1:
            d["tol"] = {"type": "sym", "up": abs(self.num(self.up.text()))}
        elif k == 2:
            d["tol"] = {"type": "dev", "up": self.num(self.up.text()), "low": self.num(self.low.text())}
        else:
            d["tol"] = {"type": "fit", "fit": self.fit.text().strip()}


class DimStyleDialog(QDialog):
    """Style de cote : hauteur du texte, décimales, séparateur décimal, taille des flèches."""

    def __init__(self, parent, style):
        super().__init__(parent)
        self.setWindowTitle("Style de cote")
        form = QFormLayout(self)
        self.h = QComboBox()
        self.h.setEditable(True)
        self.h.addItems(["2.5", "3.5", "5"])
        self.h.setCurrentText(fmt_len(style.get("h", 3.5)))
        self.dec = QComboBox()
        self.dec.addItems(["0", "1", "2", "3"])
        self.dec.setCurrentText(str(int(style.get("dec", 2))))
        self.sep = QComboBox()
        self.sep.addItems(["Virgule (12,5)", "Point (12.5)"])
        self.sep.setCurrentIndex(0 if style.get("sep", ",") == "," else 1)
        self.arrow = QComboBox()
        self.arrow.setEditable(True)
        self.arrow.addItems(["2.5", "3", "3.5"])
        self.arrow.setCurrentText(fmt_len(style.get("arrow", 3.0)))
        form.addRow("Hauteur du texte (mm) :", self.h)
        form.addRow("Décimales au plus :", self.dec)
        form.addRow("Séparateur décimal :", self.sep)
        form.addRow("Longueur des flèches (mm) :", self.arrow)
        btns = QHBoxLayout()
        ok, cancel = QPushButton("OK"), QPushButton("Annuler")
        ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        btns.addStretch(1)
        btns.addWidget(ok)
        btns.addWidget(cancel)
        form.addRow(btns)

    def values(self):
        def num(txt, default):
            try:
                return max(0.5, min(20.0, float(txt.replace(",", "."))))
            except ValueError:
                return default
        return {"h": num(self.h.currentText(), 3.5), "dec": int(self.dec.currentText()),
                "sep": "," if self.sep.currentIndex() == 0 else ".", "arrow": num(self.arrow.currentText(), 3.0)}


def dim_ok(views, d):
    """La cote s'appuie-t-elle encore sur la géométrie de la vue ?"""
    v = views.get(d.get("v"))
    if not v or not v["bbox"]:
        return False
    x0, y0, x1, y1 = v["bbox"]
    tol = max(1e-3 * max(x1 - x0, y1 - y0), 0.02)
    segs = v["vis"] + v["hid"]

    def on_geom(pt):
        for cx, cy, _ in v["circles"]:
            if math.hypot(pt[0] - cx, pt[1] - cy) < tol:
                return True
        for a in v.get("arcs", []):
            if math.hypot(pt[0] - a[0], pt[1] - a[1]) < tol:
                return True
        q = QPointF(*pt)
        return any(seg_dist2d(q, QPointF(ax, ay), QPointF(bx, by)) < tol for ax, ay, bx, by in segs)

    def round_ok(c, r, arcs):
        items = [(cx, cy, rr) for cx, cy, rr in v["circles"]] + ([(a[0], a[1], a[2]) for a in v.get("arcs", [])]
                                                                 if arcs else [])
        return any(math.hypot(c[0] - cx, c[1] - cy) < tol and abs(r - rr) < tol for cx, cy, rr in items)
    t = d.get("t")
    if t == "lin":
        return on_geom(d["p1"]) and on_geom(d["p2"])
    if t == "dia":
        return round_ok(d["c"], d["r"], False)
    if t == "rad":
        return round_ok(d["c"], d["r"], True)
    if t == "ang":
        return all(on_geom(((ln[0] + ln[2]) / 2, (ln[1] + ln[3]) / 2)) for ln in (d["l1"], d["l2"]))
    return True


def write_pdf(path, views, opts):
    W, H = SHEETS[opts["sheet"]]
    writer = QPdfWriter(path)
    writer.setPageSize(QPageSize(QPageSize.A3 if W > 300 else QPageSize.A4))
    writer.setPageOrientation(QPageLayout.Landscape)
    writer.setPageMargins(QMarginsF(0, 0, 0, 0))
    writer.setResolution(600)
    writer.setTitle(opts.get("title") or "Mise en plan")
    writer.setCreator(APP_NAME)
    p = QPainter(writer)
    p.setRenderHint(QPainter.Antialiasing)
    k = 600 / 25.4
    p.scale(k, k)
    draw_sheet(p, views, opts)
    p.end()


# ================================================================ interface

class DwgOptionsDialog(QDialog):
    """Active la prise en charge du DWG via l'ODA File Converter, après confirmation du droit d'usage."""

    def __init__(self, win):
        super().__init__(win)
        self.setWindowTitle("Options DWG — ODA File Converter")
        self.setMinimumWidth(560)
        enabled, path = dwg_config()
        lay = QVBoxLayout(self)
        info = QLabel(
            "Le format DWG d'AutoCAD est lu et écrit grâce à l'<b>ODA File Converter</b>, un logiciel gratuit "
            "de l'Open Design Alliance à installer séparément "
            f"(<a href='{ODA_URL}'>page de téléchargement</a>).<br><br>"
            "<b>Licence :</b> d'après l'Open Design Alliance, les non-membres ne peuvent l'utiliser que pour des "
            "applications <b>non commerciales</b>. N'activez cette option que si votre entreprise a vérifié "
            "qu'elle a le droit de l'utiliser (par exemple en étant membre de l'ODA).<br><br>"
            "Sans cette option, échangez avec AutoCAD en <b>DXF</b> (AutoCAD : Enregistrer sous &gt; DXF).")
        info.setWordWrap(True)
        info.setOpenExternalLinks(True)
        lay.addWidget(info)
        self.ok_box = QCheckBox("Mon entreprise a le droit d'utiliser l'ODA File Converter : activer le DWG")
        self.ok_box.setChecked(enabled)
        lay.addWidget(self.ok_box)
        row = QHBoxLayout()
        row.addWidget(QLabel("Emplacement :"))
        self.path = QLineEdit(path)
        row.addWidget(self.path, 1)
        browse = QPushButton("Parcourir…")
        browse.clicked.connect(self.browse)
        row.addWidget(browse)
        lay.addLayout(row)
        self.status = QLabel()
        lay.addWidget(self.status)
        btns = QHBoxLayout()
        b_ok, b_cancel = QPushButton("Enregistrer"), QPushButton("Annuler")
        b_ok.clicked.connect(self.save)
        b_cancel.clicked.connect(self.reject)
        btns.addStretch(1)
        btns.addWidget(b_ok)
        btns.addWidget(b_cancel)
        lay.addLayout(btns)
        self.path.textChanged.connect(self.check)
        self.check()

    def browse(self):
        flt = "ODAFileConverter.exe (ODAFileConverter.exe)" if sys.platform == "win32" else "Tous les fichiers (*)"
        p, _ = QFileDialog.getOpenFileName(self, "ODA File Converter", self.path.text(), flt)
        if p:
            self.path.setText(p)

    def check(self):
        import os
        ok = bool(self.path.text()) and os.path.isfile(self.path.text())
        self.status.setText("✔ Convertisseur trouvé." if ok else "✖ Convertisseur introuvable à cet emplacement.")
        self.status.setStyleSheet("color: #3a9d4a;" if ok else "color: #d04040;")

    def save(self):
        st = settings()
        st.setValue("dwg/enabled", "true" if self.ok_box.isChecked() else "false")
        st.setValue("dwg/odafc_path", self.path.text().strip())
        st.sync()
        self.parent().log("Prise en charge du DWG " + ("activée." if self.ok_box.isChecked() else "désactivée."))
        self.accept()


class CmdLine(QLineEdit):
    def __init__(self, win):
        super().__init__()
        self.win = win

    def keyPressEvent(self, ev):
        k = ev.key()
        if k == Qt.Key_Escape:
            self.clear()
            self.win.canvas.cancel()
            self.win.canvas.setFocus()
        elif k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.win.submit(self.text())
        else:
            super().keyPressEvent(ev)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.doc = Document()
        self.canvas = make_canvas(self)

        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        self.history.setFixedHeight(95)
        self.history.setFocusPolicy(Qt.NoFocus)
        self.prompt_label = QLabel("Commande :")
        self.cmd = CmdLine(self)
        mono = QFont("Consolas")
        mono.setStyleHint(QFont.Monospace)
        for wdg in (self.history, self.prompt_label, self.cmd):
            wdg.setFont(mono)
        row = QHBoxLayout()
        row.addWidget(self.prompt_label)
        row.addWidget(self.cmd, 1)
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        lay.addWidget(self.canvas, 1)
        self.vlay = lay
        lay.addWidget(self.history)
        lay.addLayout(row)
        central = QWidget()
        central.setLayout(lay)
        self.setCentralWidget(central)

        self.build_menus()
        self.build_status()
        self.resize(1300, 850)
        self.update_title()
        self.log("Bienvenue dans MiniCAD 3D. Tapez AIDE (ou F1) pour la liste des commandes.")
        if not HAS_MANIFOLD:
            self.log("Info : pour UNION/SOUSTRACTION/INTERSECTION, installez  pip install numpy manifold3d")
        self.canvas.setFocus()
        QTimer.singleShot(1200, self.check_gl)

    def check_gl(self):
        c = self.canvas
        if isinstance(c, SoftCanvas):
            self.log("Affichage : rendu logiciel.")
            return
        if c.gl_ok:
            self.log(f"Affichage : carte graphique ({c.gl_info}).")
            return
        self.log("OpenGL indisponible sur ce PC : passage au rendu logiciel." +
                 (f" ({c.gl_info})" if c.gl_info else ""))
        new = SoftCanvas(self)
        for attr in ("s", "T", "yaw", "pitch", "view_name", "elev", "grid_on", "snap_on",
                     "ortho_on", "osnap_on", "ducs_on", "shaded", "_placed"):
            setattr(new, attr, getattr(c, attr))
        new.update_view()
        self.vlay.replaceWidget(c, new)
        c.hide()
        c.deleteLater()
        self.canvas = new
        new.setFocus()

    def act(self, text, slot, shortcut=None, checkable=False, checked=False):
        a = QAction(text, self)
        if shortcut:
            a.setShortcut(QKeySequence(shortcut))
        if checkable:
            a.setCheckable(True)
            a.setChecked(checked)
            a.toggled.connect(slot)
        else:
            a.triggered.connect(slot)
        return a

    def cmd_act(self, label, cmd):
        return self.act(label, lambda _=False, c=cmd: self.run(c))

    def build_menus(self):
        mb = self.menuBar()
        f = mb.addMenu("&Fichier")
        f.addAction(self.act("Nouveau", self.new_file, "Ctrl+N"))
        f.addAction(self.act("Ouvrir…", self.open_file, "Ctrl+O"))
        f.addAction(self.act("Enregistrer", self.save_file, "Ctrl+S"))
        f.addAction(self.act("Enregistrer sous…", self.save_file_as, "Ctrl+Shift+S"))
        f.addSeparator()
        f.addAction(self.act("Importer un DXF…", self.import_dxf, "Ctrl+I"))
        f.addAction(self.act("Importer un DWG…", lambda: self.import_dxf(dwg=True)))
        f.addAction(self.act("Exporter en DXF (3D)…", self.export_dxf))
        f.addAction(self.act("Exporter en DWG…", self.export_dwg))
        f.addAction(self.act("Options DWG (ODA File Converter)…", self.dwg_options))
        f.addAction(self.act("Exporter en STL (impression 3D)…", self.export_stl))
        f.addSeparator()
        f.addAction(self.act("Mise en plan / PDF / impression…", self.open_plan, "Ctrl+P"))
        f.addSeparator()
        f.addAction(self.act("Quitter", self.close))

        e = mb.addMenu("&Édition")
        e.addAction(self.act("Annuler", self.undo, "Ctrl+Z"))
        e.addAction(self.act("Effacer la sélection (Suppr)", lambda: self.canvas.erase_selection()))
        e.addAction(self.act("Tout sélectionner", self.select_all, "Ctrl+A"))
        e.addAction(self.act("Mettre la sélection sur le calque courant", self.selection_to_layer))

        tb1 = QToolBar("Dessin")
        tb1.setMovable(False)
        self.addToolBar(tb1)
        d = mb.addMenu("&Dessin")
        for label, cmd in (("Ligne", "LINE"), ("Polyligne", "PLINE"), ("Rectangle", "RECT"),
                           ("Cercle", "CIRCLE"), ("Cote", "DIM")):
            a = self.cmd_act(label, cmd)
            d.addAction(a)
            tb1.addAction(a)
        tb1.addSeparator()
        m = mb.addMenu("&Modification")
        for label, cmd in (("Déplacer", "MOVE"), ("Copier", "COPY"), ("Rotation", "ROTATE"),
                           ("Réseau rect.", "ARRAYRECT"), ("Réseau polaire", "ARRAYPOLAR"), ("Effacer", "ERASE")):
            a = self.cmd_act(label, cmd)
            m.addAction(a)
            tb1.addAction(a)
        tb1.addSeparator()
        tb1.addWidget(QLabel(" Calque : "))
        self.layer_combo = QComboBox()
        self.layer_combo.setMinimumWidth(130)
        self.layer_combo.currentTextChanged.connect(self.set_layer)
        tb1.addWidget(self.layer_combo)
        tb1.addAction(self.act("+ Calque", self.new_layer))
        self.refresh_layers()

        self.addToolBarBreak()
        tb2 = QToolBar("Modélisation 3D")
        tb2.setMovable(False)
        self.addToolBar(tb2)
        s = mb.addMenu("Modé&lisation")
        for label, cmd in (("Boîte", "BOX"), ("Cylindre", "CYL"), ("Cône", "CONE"),
                           ("Sphère", "SPHERE"), ("Extrusion", "EXT"), ("Révolution", "REVOLVE")):
            a = self.cmd_act(label, cmd)
            s.addAction(a)
            tb2.addAction(a)
        s.addSeparator()
        tb2.addSeparator()
        pp = self.cmd_act("Presser/Tirer", "PRESSPULL")
        s.addAction(pp)
        tb2.addAction(pp)
        for label, cmd in (("Raccord", "FILLET"), ("Chanfrein", "CHAMFER")):
            a = self.cmd_act(label, cmd)
            s.addAction(a)
            tb2.addAction(a)
        s.addSeparator()
        tb2.addSeparator()
        for label, cmd in (("Union", "UNION"), ("Soustraction", "SUB"), ("Intersection", "INTER")):
            a = self.cmd_act(label, cmd)
            s.addAction(a)
            tb2.addAction(a)
        s.addSeparator()
        el = self.cmd_act("Élévation du plan", "ELEV")
        s.addAction(el)
        tb2.addSeparator()
        tb2.addAction(el)

        tb2.addSeparator()
        v = mb.addMenu("&Affichage")
        for label, cmd in (("Dessus", "V_TOP"), ("Face", "V_FRONT"), ("Droite", "V_RIGHT"),
                           ("Iso SE", "V_ISOSE"), ("Iso SO", "V_ISOSW")):
            a = self.cmd_act(label, cmd)
            v.addAction(a)
            tb2.addAction(a)
        za = self.cmd_act("Zoom étendu", "ZOOMEXT")
        v.addAction(za)
        tb2.addAction(za)
        self.shade_act = self.act("Ombré", self.set_shaded, "F5", True, True)
        v.addAction(self.shade_act)
        tb2.addAction(self.shade_act)

        h = mb.addMenu("&Aide")
        h.addAction(self.act("Commandes", lambda: self.log(HELP_TEXT), "F1"))

        self.toggles = {
            "osnap": self.act("ACCROBJ", lambda on: self.toggle("osnap_on", on), "F3", True, True),
            "ducs": self.act("SCUD", lambda on: self.toggle("ducs_on", on), "F6", True, True),
            "grid": self.act("GRILLE", lambda on: self.toggle("grid_on", on), "F7", True, True),
            "ortho": self.act("ORTHO", lambda on: self.toggle("ortho_on", on), "F8", True, False),
            "snap": self.act("RESOL", lambda on: self.toggle("snap_on", on), "F9", True, False),
        }
        for a in self.toggles.values():
            self.addAction(a)

    def build_status(self):
        sb = self.statusBar()
        self.coord_label = QLabel()
        self.coord_label.setMinimumWidth(420)
        sb.addWidget(self.coord_label)
        for key in ("snap", "grid", "ortho", "osnap", "ducs"):
            b = QToolButton()
            b.setDefaultAction(self.toggles[key])
            sb.addPermanentWidget(b)

    def set_shaded(self, on):
        self.canvas.shaded = on
        self.canvas.update()

    def toggle(self, attr, value):
        setattr(self.canvas, attr, value)
        label = {"osnap_on": "Accrochage objet", "grid_on": "Grille", "ortho_on": "Ortho",
                 "snap_on": "Résolution", "ducs_on": "SCU dynamique"}[attr]
        self.log(f"<{label} {'activé' if value else 'désactivé'}>")
        self.canvas.update()

    def run(self, cmd):
        self.canvas.start(cmd)
        self.canvas.setFocus()

    def submit(self, text):
        self.history.appendPlainText(f"{self.prompt_label.text()} {text}")
        self.cmd.clear()
        self.canvas.handle_input(text)
        self.canvas.setFocus()

    def set_prompt(self, text):
        self.prompt_label.setText(text)

    def log(self, text):
        self.history.appendPlainText(text)

    def update_status(self):
        x, y, z = self.canvas.cursor_w
        n = len(self.canvas.selection)
        self.coord_label.setText(f"X {x:9.2f}  Y {y:9.2f}  Z {z:9.2f}   ·  Élév {fmt_len(self.canvas.elev)}"
                                 + (f"   ·  {n} sélectionné(s)" if n else ""))

    def changed(self):
        self.doc.dirty = True
        self.update_title()
        self.canvas.scene_changed()

    def update_title(self):
        name = self.doc.path.replace("\\", "/").split("/")[-1] if self.doc.path else "Sans titre"
        self.setWindowTitle(f"{name}{' *' if self.doc.dirty else ''} — {APP_NAME}")

    def undo(self):
        if self.doc.undo():
            self.canvas.selection.clear()
            self.refresh_layers()
            self.log("Annulé.")
            self.changed()
        else:
            self.log("Rien à annuler.")

    def select_all(self):
        self.canvas.selection = set(range(len(self.doc.entities)))
        self.canvas.update()
        self.update_status()

    def selection_to_layer(self):
        if not self.canvas.selection:
            return
        self.doc.snapshot()
        for i in self.canvas.selection:
            self.doc.entities[i]["layer"] = self.doc.current_layer
        self.changed()

    def refresh_layers(self):
        self.layer_combo.blockSignals(True)
        self.layer_combo.clear()
        for name, color in self.doc.layers.items():
            pm = QPixmap(12, 12)
            pm.fill(QColor(color))
            self.layer_combo.addItem(QIcon(pm), name)
        self.layer_combo.setCurrentText(self.doc.current_layer)
        self.layer_combo.blockSignals(False)

    def set_layer(self, name):
        if name in self.doc.layers:
            self.doc.current_layer = name
        self.canvas.setFocus()

    def new_layer(self):
        name, ok = QInputDialog.getText(self, "Nouveau calque", "Nom du calque :")
        name = name.strip()
        if not ok or not name:
            return
        if name in self.doc.layers:
            QMessageBox.information(self, APP_NAME, "Ce calque existe déjà.")
            return
        color = QColorDialog.getColor(QColor("#ffffff"), self, "Couleur du calque")
        if not color.isValid():
            return
        self.doc.snapshot()
        self.doc.layers[name] = color.name()
        self.doc.current_layer = name
        self.refresh_layers()
        self.changed()

    def maybe_save(self):
        if not self.doc.dirty:
            return True
        r = QMessageBox.question(self, APP_NAME, "Enregistrer les modifications ?",
                                 QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        if r == QMessageBox.Save:
            return self.save_file()
        return r == QMessageBox.Discard

    def new_file(self):
        if self.maybe_save():
            self.doc.reset()
            self.canvas.selection.clear()
            self.canvas.end_tool()
            self.refresh_layers()
            self.update_title()
            self.canvas.scene_changed()
            self.canvas.zoom_extents()

    def open_file(self):
        if not self.maybe_save():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Ouvrir", "", "Tous les dessins (*.mcad *.dxf *.dwg);;" + FILE_FILTER + ";;DXF (*.dxf);;DWG (*.dwg)")
        if not path:
            return
        self.open_path(path)

    def open_path(self, path):
        if path.lower().endswith((".dxf", ".dwg")):
            if path.lower().endswith(".dwg"):
                odafc, err = odafc_ready()
                if odafc is None:
                    QMessageBox.information(self, APP_NAME, err)
                    return
            self.doc.reset()
            self.canvas.selection.clear()
            self.canvas.end_tool()
            self.canvas.scene_changed()
            self.import_dxf(path=path)
            self.doc.undo_stack.clear()
            self.doc.dirty = False
            self.refresh_layers()
            self.update_title()
            return
        try:
            self.doc.load(path)
        except Exception as ex:
            QMessageBox.critical(self, APP_NAME, f"Impossible d'ouvrir le fichier :\n{ex}")
            return
        self.canvas.selection.clear()
        self.refresh_layers()
        self.update_title()
        self.canvas.scene_changed()
        self.canvas.zoom_extents()
        self.log(f"Ouvert : {path}")

    def save_file(self):
        if not self.doc.path:
            return self.save_file_as()
        try:
            self.doc.save(self.doc.path)
        except Exception as ex:
            QMessageBox.critical(self, APP_NAME, f"Échec de l'enregistrement :\n{ex}")
            return False
        self.update_title()
        self.log(f"Enregistré : {self.doc.path}")
        return True

    def save_file_as(self):
        path, _ = QFileDialog.getSaveFileName(self, "Enregistrer sous", "dessin.mcad", FILE_FILTER)
        if not path:
            return False
        if not path.lower().endswith(".mcad"):
            path += ".mcad"
        self.doc.path = path
        return self.save_file()

    def open_plan(self):
        if not HAS_NP:
            QMessageBox.warning(self, APP_NAME, "La mise en plan nécessite numpy :\n  pip install numpy")
            return
        if not self.doc.entities:
            self.log("Mise en plan : le dessin est vide.")
            return
        PlanDialog(self).exec()
        self.canvas.setFocus()

    def import_dxf(self, dwg=False, path=None):
        if path is None:
            if dwg:
                odafc, err = odafc_ready()
                if odafc is None:
                    QMessageBox.information(self, APP_NAME, err)
                    return
                path, _ = QFileDialog.getOpenFileName(self, "Importer un DWG", "", "DWG (*.dwg)")
            else:
                path, _ = QFileDialog.getOpenFileName(self, "Importer un DXF", "", "DXF (*.dxf)")
        if not path:
            return
        count0 = len(self.doc.entities)
        kind = "DWG" if path.lower().endswith(".dwg") else "DXF"
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            n, skipped, layers = import_dxf_file(self.doc, path)
        except ImportError:
            QMessageBox.warning(self, APP_NAME, "L'import nécessite le module ezdxf :\n  pip install ezdxf")
            return
        except Exception as ex:
            QMessageBox.critical(self, APP_NAME, f"Impossible de lire ce {kind} :\n{ex}")
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.refresh_layers()
        self.changed()
        self.canvas.zoom_extents()
        msg = f"{kind} importé : {n} objet(s)"
        added = self.doc.entities[count0:]
        nd, nt = sum(e["type"] == "dim" for e in added), sum(e["type"] == "text" for e in added)
        if nd or nt:
            msg += f", dont {nd} cote(s) et {nt} texte(s)"
        if layers:
            msg += f", {layers} calque(s) ajouté(s)"
        if skipped:
            msg += " — ignorés : " + ", ".join(f"{k} ×{v}" for k, v in sorted(skipped.items()))
        self.log(msg)

    def export_dxf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exporter en DXF", "dessin.dxf", "DXF (*.dxf)")
        if not path:
            return
        if not path.lower().endswith(".dxf"):
            path += ".dxf"
        try:
            export_dxf(self.doc, path)
            self.log(f"Exporté en DXF : {path}")
        except Exception as ex:
            QMessageBox.critical(self, APP_NAME, f"Échec de l'export :\n{ex}")

    def export_dwg(self):
        odafc, err = odafc_ready()
        if odafc is None:
            QMessageBox.information(self, APP_NAME, err)
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter en DWG", "dessin.dwg", "DWG (*.dwg)")
        if not path:
            return
        if not path.lower().endswith(".dwg"):
            path += ".dwg"
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            export_dwg_file(self.doc, path)
            self.log(f"Exporté en DWG (AutoCAD 2018) : {path}")
        except Exception as ex:
            QMessageBox.critical(self, APP_NAME, f"Échec de l'export DWG :\n{ex}")
        finally:
            QApplication.restoreOverrideCursor()

    def dwg_options(self):
        DwgOptionsDialog(self).exec()

    def export_stl(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exporter en STL", "modele.stl", "STL (*.stl)")
        if not path:
            return
        if not path.lower().endswith(".stl"):
            path += ".stl"
        try:
            n = export_stl(self.doc, path)
        except Exception as ex:
            QMessageBox.critical(self, APP_NAME, f"Échec de l'export :\n{ex}")
            return
        self.log(f"Exporté en STL : {path} ({n} triangles)" if n else "Aucun solide à exporter.")

    def closeEvent(self, ev):
        if self.maybe_save():
            ev.accept()
        else:
            ev.ignore()


def make_canvas(win):
    if HAS_GL and "--logiciel" not in sys.argv:
        return GLCanvas(win)
    return SoftCanvas(win)


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MiniCAD3D")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    pal = QPalette()
    for role, col in ((QPalette.Window, "#2b3038"), (QPalette.WindowText, "#e6e6e6"),
                      (QPalette.Base, "#1e2329"), (QPalette.AlternateBase, "#2b3038"),
                      (QPalette.Text, "#e6e6e6"), (QPalette.Button, "#353b44"),
                      (QPalette.ButtonText, "#e6e6e6"), (QPalette.Highlight, "#3d7bd9"),
                      (QPalette.HighlightedText, "#ffffff"), (QPalette.ToolTipBase, "#2b3038"),
                      (QPalette.ToolTipText, "#e6e6e6")):
        pal.setColor(role, QColor(col))
    app.setPalette(pal)
    win = MainWindow()
    win.show()
    import os
    files = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isfile(a)]
    if files:
        QTimer.singleShot(300, lambda: win.open_path(files[0]))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
