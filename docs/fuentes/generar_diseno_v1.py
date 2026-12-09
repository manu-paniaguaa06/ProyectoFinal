"""Genera la documentacion electronica del diseno HYDRA AI V1.0.

Correr desde la raiz del repositorio (Windows, por las fuentes):

    python docs/fuentes/generar_diseno_v1.py

Salidas en docs/pcb/:
    HYDRA_AI_diagrama_cableado_V1.0.pdf y .png   vista de cableado tipo Fritzing / Tinkercad
    HYDRA_AI_esquematico_V1.0.pdf y .png         esquematico tipo KiCad
    HYDRA_AI_netlist_V1.0.csv                    red, componente y pin
    HYDRA_AI_BOM_V1.0.csv                        lista de materiales

Los dos dibujos se verifican contra redes_v1.py: el script calcula las redes a partir de la
geometria de cada dibujo (que extremo toca a cual) y se detiene si no coinciden con la lista.
"""

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

import pymupdf
from reportlab.lib.colors import Color, HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).parent))
import generar_documentos as G  # noqa: E402  registra las fuentes Segoe UI
from redes_v1 import COMPONENTES, REDES, UNIONES_INTERNAS  # noqa: E402

pdfmetrics.registerFont(TTFont("Mono", str(G.FUENTES / "consola.ttf")))
pdfmetrics.registerFont(TTFont("Mono-Negrita", str(G.FUENTES / "consolab.ttf")))

SALIDA = G.RAIZ / "docs" / "pcb"
TINTA, GRIS = G.TINTA, G.GRIS


def oscuro(c, f=0.6):
    return Color(c.red * f, c.green * f, c.blue * f)


def claro(c, f=0.5):
    return Color(c.red + (1 - c.red) * f, c.green + (1 - c.green) * f, c.blue + (1 - c.blue) * f)


# ----------------------------------------------------------------------------
# Lienzo con coordenadas desde la esquina superior izquierda
# ----------------------------------------------------------------------------
class Hoja:
    def __init__(self, ruta, W, H, titulo):
        self.archivo, self.W, self.H = ruta, W, H
        self.c = canvas.Canvas(str(ruta), pagesize=(W, H))
        self.c.setTitle(titulo)
        self.c.setAuthor("HYDRA AI")

    def Y(self, y):
        return self.H - y

    def _estilo(self, fill, stroke, lw, dash=None, alpha=None):
        c = self.c
        c.setLineWidth(lw)
        if fill is not None:
            c.setFillColor(fill)
        if stroke is not None:
            c.setStrokeColor(stroke)
        if dash:
            c.setDash(*dash) if isinstance(dash, tuple) else c.setDash(dash)
        if alpha is not None:
            c.setFillAlpha(alpha)

    def rect(self, x, y, w, h, fill=None, stroke=None, lw=1, r=0, dash=None, alpha=None):
        c = self.c
        c.saveState()
        self._estilo(fill, stroke, lw, dash, alpha)
        f, s = (1 if fill is not None else 0), (1 if stroke is not None else 0)
        if r:
            c.roundRect(x, self.Y(y + h), w, h, r, stroke=s, fill=f)
        else:
            c.rect(x, self.Y(y + h), w, h, stroke=s, fill=f)
        c.restoreState()

    def circulo(self, x, y, r, fill=None, stroke=None, lw=1, alpha=None):
        c = self.c
        c.saveState()
        self._estilo(fill, stroke, lw, alpha=alpha)
        c.circle(x, self.Y(y), r, stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0)
        c.restoreState()

    def linea(self, x1, y1, x2, y2, color, lw=1, cap=1, dash=None):
        c = self.c
        c.saveState()
        c.setStrokeColor(color)
        c.setLineWidth(lw)
        c.setLineCap(cap)
        if dash:
            c.setDash(dash)
        c.line(x1, self.Y(y1), x2, self.Y(y2))
        c.restoreState()

    def poligono(self, pts, fill=None, stroke=None, lw=1, cerrar=True):
        c = self.c
        c.saveState()
        self._estilo(fill, stroke, lw)
        p = c.beginPath()
        p.moveTo(pts[0][0], self.Y(pts[0][1]))
        for x, y in pts[1:]:
            p.lineTo(x, self.Y(y))
        if cerrar:
            p.close()
        c.drawPath(p, stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0)
        c.restoreState()

    def texto(self, x, y, s, tam=10, color=TINTA, fuente="Texto", alinear="i", rot=0):
        c = self.c
        c.saveState()
        c.setFont(fuente, tam)
        c.setFillColor(color)
        c.translate(x, self.Y(y))
        if rot:
            c.rotate(rot)
        if alinear == "c":
            c.drawCentredString(0, 0, s)
        elif alinear == "d":
            c.drawRightString(0, 0, s)
        else:
            c.drawString(0, 0, s)
        c.restoreState()

    def ruta(self, pts, radio):
        p = self.c.beginPath()
        p.moveTo(pts[0][0], self.Y(pts[0][1]))
        for i in range(1, len(pts) - 1):
            (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[i + 1]
            d1, d2 = math.hypot(bx - ax, by - ay), math.hypot(cx - bx, cy - by)
            r = min(radio, d1 / 2, d2 / 2)
            if d1 < 0.01 or d2 < 0.01 or r < 0.5:
                p.lineTo(bx, self.Y(by))
                continue
            p1 = (bx - (bx - ax) / d1 * r, by - (by - ay) / d1 * r)
            p2 = (bx + (cx - bx) / d2 * r, by + (cy - by) / d2 * r)
            p.lineTo(p1[0], self.Y(p1[1]))
            p.curveTo(bx, self.Y(by), bx, self.Y(by), p2[0], self.Y(p2[1]))
        p.lineTo(pts[-1][0], self.Y(pts[-1][1]))
        return p

    def cerrar(self, png, dpi=144):
        self.c.showPage()
        self.c.save()
        doc = pymupdf.open(self.archivo)
        doc[0].get_pixmap(dpi=dpi).save(png)
        doc.close()


class UnionFind:
    def __init__(self):
        self.p = {}

    def buscar(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def unir(self, a, b):
        self.p[self.buscar(a)] = self.buscar(b)


def comparar(nombre, grupos, refs_incluidos):
    """grupos: lista de conjuntos de pines 'REF.PIN' que el dibujo conecta entre si."""
    uf = UnionFind()
    for g in grupos:
        g = list(g)
        for p in g:
            uf.buscar(p)
        for p in g[1:]:
            uf.unir(g[0], p)
    for a, b in UNIONES_INTERNAS:
        if a.split(".")[0] in refs_incluidos and (a in uf.p or b in uf.p):
            uf.unir(a, b)
    dibujo = defaultdict(set)
    for p in list(uf.p):
        dibujo[uf.buscar(p)].add(p)
    dibujo = {frozenset(s) for s in dibujo.values()}
    esperado = {frozenset(p for p in pines if p.split(".")[0] in refs_incluidos) for pines in REDES.values()}
    esperado.discard(frozenset())
    faltan = [sorted(s) for s in esperado - dibujo]
    sobran = [sorted(s) for s in dibujo - esperado]
    if faltan or sobran:
        print(f"[{nombre}] NO coincide con la netlist")
        for s in faltan:
            print("  esperado y no dibujado:", s)
        for s in sobran:
            print("  dibujado y no esperado:", s)
        raise SystemExit(1)
    print(f"[{nombre}] coincide con la netlist: {len(esperado)} redes, "
          f"{sum(len(s) for s in esperado)} pines")


# ============================================================================
# 1. DIAGRAMA DE CABLEADO
# ============================================================================
ROJO, NARANJA, NEGRO = HexColor("#d62828"), HexColor("#f08c00"), HexColor("#262626")
AMARILLO, VERDE, AZUL = HexColor("#f2c200"), HexColor("#2e9e44"), HexColor("#1f6fd1")
MORADO, CAFE = HexColor("#7b3fb5"), HexColor("#8a5a2b")
COLOR_RED = {"+5V": ROJO, "+5V_MOT": ROJO, "+3V3": NARANJA, "GND": NEGRO,
             "PWMA": AZUL, "PWMB": AZUL, "AIN1": MORADO, "AIN2": MORADO, "BIN1": MORADO,
             "BIN2": MORADO, "STBY": MORADO}
BANDAS = {"10 kΩ": ["#7b4a1e", "#151515", "#f08c00"], "15 kΩ": ["#7b4a1e", "#2e9e44", "#f08c00"],
          "4.7 kΩ": ["#f2d000", "#7b3fb5", "#d62828"], "470 Ω": ["#f2d000", "#7b3fb5", "#7b4a1e"]}


class Cableado:
    def __init__(self, h):
        self.h = h
        self.anclas = {}      # nombre -> (x, y)
        self.cables = []      # (pts, color, nodo_a, nodo_b)
        self.buses = defaultdict(list)  # nodo -> [(x1, y1, x2, y2)]

    # -- registro --------------------------------------------------------------
    def ancla(self, nombre, x, y):
        self.anclas[nombre] = (x, y)

    def punto(self, e):
        if isinstance(e, tuple):  # ("bus:GND", x, y)
            nodo, x, y = e
            if not any(self._en_segmento(x, y, s) for s in self.buses[nodo]):
                raise ValueError(f"El punto ({x}, {y}) no esta sobre {nodo}")
            return (x, y), nodo
        return self.anclas[e], e.split("@")[0]

    @staticmethod
    def _en_segmento(x, y, s):
        x1, y1, x2, y2 = s
        return (min(x1, x2) - 0.1 <= x <= max(x1, x2) + 0.1 and min(y1, y2) - 0.1 <= y <= max(y1, y2) + 0.1
                and abs((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) < 0.5)

    def bus(self, nodo, pts):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.buses[nodo].append((x1, y1, x2, y2))

    def cable(self, a, b, color, via=()):
        (pa, na), (pb, nb) = self.punto(a), self.punto(b)
        self.cables.append(([pa, *via, pb], color, na, nb))

    # -- dibujo ----------------------------------------------------------------
    def dibujar_cable(self, pts, color, ancho=3.3, soldar=True):
        h, c = self.h, self.h.c
        p = h.ruta(pts, 8)
        c.saveState()
        c.setLineCap(1)
        c.setLineJoin(1)
        c.setStrokeColor(oscuro(color, 0.55))
        c.setLineWidth(ancho + 1.7)
        c.drawPath(p, stroke=1, fill=0)
        c.setStrokeColor(color)
        c.setLineWidth(ancho)
        c.drawPath(p, stroke=1, fill=0)
        c.restoreState()
        if soldar:
            for x, y in (pts[0], pts[-1]):
                h.circulo(x, y, 2.6, fill=HexColor("#c8c8c8"), stroke=HexColor("#7a7a7a"), lw=0.6)

    def nodos(self):
        uf = UnionFind()
        for pts, _, na, nb in self.cables:
            uf.unir(na, nb)
        grupos = defaultdict(set)
        for n in list(uf.p):
            if not n.startswith("bus:"):
                grupos[uf.buscar(n)].add(n)
        return list(grupos.values())


def resistencia(h, a, b, valor, ref, lado="arriba"):
    (x1, y1), (x2, y2) = a, b
    largo = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / largo, (y2 - y1) / largo
    cuerpo = min(30, largo - 10)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    s1 = (mx - ux * cuerpo / 2, my - uy * cuerpo / 2)
    s2 = (mx + ux * cuerpo / 2, my + uy * cuerpo / 2)
    gris = HexColor("#9c9c9c")
    h.linea(x1, y1, *s1, gris, 1.6)
    h.linea(*s2, x2, y2, gris, 1.6)
    h.linea(*s1, *s2, HexColor("#b89a5e"), 10.5)
    h.linea(*s1, *s2, HexColor("#dcc690"), 8.5)
    bandas = BANDAS[valor] + ["#c9a227"]
    for i, col in enumerate(bandas):
        t = [0.2, 0.36, 0.52, 0.8][i]
        bx, by = s1[0] + (s2[0] - s1[0]) * t, s1[1] + (s2[1] - s1[1]) * t
        px, py = -uy * 4.6, ux * 4.6
        h.linea(bx - ux * 1.3 + px, by - uy * 1.3 + py, bx - ux * 1.3 - px, by - uy * 1.3 - py,
                HexColor(col), 2.6, cap=0)
    etiqueta_comp(h, mx, my, ref, valor, lado, vertical=abs(uy) > 0.5)


def etiqueta_comp(h, x, y, ref, valor, lado, vertical=False):
    if lado == "arriba":
        h.texto(x, y - 10, f"{ref} {valor}", 8.5, TINTA, "Texto-Semi", "c")
    elif lado == "abajo":
        h.texto(x, y + 17, f"{ref} {valor}", 8.5, TINTA, "Texto-Semi", "c")
    elif lado == "izq":
        h.texto(x - 9, y + 3, f"{ref} {valor}", 8.5, TINTA, "Texto-Semi", "d")
    elif lado == "vertical":
        h.texto(x + 15, y, f"{ref} {valor}", 8, TINTA, "Texto-Semi", "c", rot=90)
    else:
        h.texto(x + 9, y + 3, f"{ref} {valor}", 8.5, TINTA, "Texto-Semi")


def capacitor(h, a, b, ref, valor="100 nF", etq=None):
    """etq: (x, y, alineacion) de la etiqueta de dos lineas."""
    (x1, y1), (x2, y2) = a, b
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    gris = HexColor("#9c9c9c")
    h.linea(x1, y1, mx, my, gris, 1.6)
    h.linea(mx, my, x2, y2, gris, 1.6)
    h.rect(mx - 7, my - 6, 14, 12, fill=HexColor("#e3a03a"), stroke=HexColor("#a86d1c"), lw=0.8, r=5)
    h.texto(mx, my + 2.5, "104", 5, HexColor("#5a3a0c"), "Texto-Semi", "c")
    ex, ey, al = etq or (mx + 10, my - 2, "i")
    h.texto(ex, ey, ref, 8, TINTA, "Texto-Semi", al)
    h.texto(ex, ey + 9, valor, 7.5, GRIS, "Texto", al)


def electrolitico(h, a, b, ref, valor, etq):
    (x1, y1), (x2, y2) = a, b
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    h.circulo(mx + 1.5, my + 1.5, 15, fill=HexColor("#000000"), alpha=0.18)
    h.circulo(mx, my, 15, fill=HexColor("#22306e"), stroke=HexColor("#141c44"), lw=1)
    c = h.c
    c.saveState()
    c.setFillColor(HexColor("#aeb6d6"))
    c.wedge(mx - 15, h.Y(my) - 15, mx + 15, h.Y(my) + 15, -30, 60, stroke=0, fill=1)
    c.restoreState()
    h.circulo(mx, my, 9, fill=HexColor("#c9ced6"), stroke=HexColor("#8f96a3"), lw=0.6)
    h.linea(mx - 6, my, mx + 6, my, HexColor("#8f96a3"), 0.8)
    h.linea(mx, my - 6, mx, my + 6, HexColor("#8f96a3"), 0.8)
    h.texto(x1 - 2, y1 - 6, "+", 9, TINTA, "Texto-Semi", "c")
    ex, ey, al = etq
    h.texto(ex, ey, ref, 8, TINTA, "Texto-Semi", al)
    h.texto(ex, ey + 9, valor, 7.5, GRIS, "Texto", al)


def led(h, anodo, catodo, color, ref, nombre):
    (x1, y1), (x2, y2) = anodo, catodo
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    h.circulo(mx + 1.2, my + 1.2, 9.5, fill=HexColor("#000000"), alpha=0.2)
    h.circulo(mx, my, 9.5, fill=oscuro(color, 0.8), stroke=oscuro(color, 0.5), lw=0.8)
    h.circulo(mx, my, 7, fill=color)
    h.circulo(mx - 2.5, my - 2.5, 2.2, fill=claro(color, 0.75))
    h.linea(x2 + (1 if x2 > x1 else -1) * 0.5, my - 9, x2 + (1 if x2 > x1 else -1) * 0.5, my + 9,
            oscuro(color, 0.45), 1.4)
    h.texto(x1 + 3, y1 - 9, "+", 8, TINTA, "Texto-Semi", "c")
    h.texto(mx, my - 14, f"{ref} {nombre}", 8.5, TINTA, "Texto-Semi", "c")


def bornera(h, cab, ref, cx, y, n, arriba=True, etq_der=False):
    w = 20 * n + 4
    x0 = cx - w / 2
    h.rect(x0 + 2, y + 2, w, 34, fill=HexColor("#000000"), alpha=0.15, r=3)
    h.rect(x0, y, w, 34, fill=HexColor("#1f8a3b"), stroke=HexColor("#125a25"), lw=1, r=3)
    for i in range(n):
        px = x0 + 12 + 20 * i
        ys, ye = (y + 11, y + 27) if arriba else (y + 23, y + 7)
        h.circulo(px, ys, 6.5, fill=HexColor("#d9dce0"), stroke=HexColor("#7d8288"), lw=0.8)
        h.linea(px - 4, ys + 3, px + 4, ys - 3, HexColor("#6b7076"), 1.4)
        h.rect(px - 4.5, ye - 3.5, 9, 7, fill=HexColor("#0f3d1c"), r=1)
        num = str(i + 1)
        cab.ancla(f"{ref}.{num}", px, y + 34 if arriba else y)
        cab.ancla(f"{ref}.{num}@cable", px, y if arriba else y + 34)
    if etq_der:
        h.texto(x0 + w + 5, y + 21, ref, 9, TINTA, "Texto-Semi")
    else:
        h.texto(x0 - 5, y + 21, ref, 9, TINTA, "Texto-Semi", "d")


def placa_perforada(h, x0, y0, x1, y1, nombre):
    h.rect(x0 + 3, y0 + 4, x1 - x0, y1 - y0, fill=HexColor("#000000"), alpha=0.12)
    h.rect(x0, y0, x1 - x0, y1 - y0, fill=HexColor("#e6d2a0"), stroke=HexColor("#b89a5e"), lw=1.2)
    paso = 15
    x = x0 + 7.5
    while x < x1 - 4:
        y = y0 + 7.5
        while y < y1 - 4:
            h.circulo(x, y, 3.1, fill=HexColor("#cf9a4e"))
            h.circulo(x, y, 1.3, fill=HexColor("#6b4a1e"))
            y += paso
        x += paso
    h.texto(x0 + 8, y1 - 6, nombre, 8, HexColor("#7a5c22"), "Texto-Semi")


def esp32(h, cab, x0, y0):
    w, alto = 186, 416
    h.rect(x0 + 4, y0 + 5, w, alto, fill=HexColor("#000000"), alpha=0.22, r=8)
    h.rect(x0, y0, w, alto, fill=HexColor("#1b1c1f"), stroke=HexColor("#000000"), lw=1, r=8)
    # antena y blindaje del modulo WROOM
    h.rect(x0 + 34, y0 + 6, w - 68, 20, fill=HexColor("#26313d"), r=2)
    pts = [(x0 + 42, y0 + 22)]
    for i in range(8):
        xx = x0 + 46 + i * 12
        pts += [(xx, y0 + 22), (xx, y0 + 11), (xx + 6, y0 + 11), (xx + 6, y0 + 22)]
    h.poligono(pts, stroke=HexColor("#c79b3b"), lw=1.2, cerrar=False)
    h.rect(x0 + 30, y0 + 28, w - 60, 66, fill=HexColor("#c7cbd1"), stroke=HexColor("#8e949c"), lw=1, r=3)
    h.texto(x0 + w / 2, y0 + 56, "ESP-WROOM-32", 8, HexColor("#3c4148"), "Texto-Semi", "c")
    h.texto(x0 + w / 2, y0 + 70, "Wi-Fi · BT", 6.5, HexColor("#5b616a"), "Texto", "c")
    # serigrafia central
    h.texto(x0 + w / 2, y0 + 212, "U1", 10, HexColor("#b8bcc4"), "Texto-Semi", "c")
    h.texto(x0 + w / 2, y0 + 230, "ESP32", 15, white, "Texto-Semi", "c")
    h.texto(x0 + w / 2, y0 + 246, "DEVKIT V1", 8, HexColor("#b8bcc4"), "Texto-Semi", "c")
    # regulador, botones, LED y USB
    h.rect(x0 + 74, y0 + 318, 38, 22, fill=HexColor("#101012"), stroke=HexColor("#3a3a3d"), lw=0.8)
    h.texto(x0 + 93, y0 + 332, "AMS1117", 5.5, HexColor("#9a9da3"), "Texto", "c")
    for bx, nombre in ((x0 + 48, "EN"), (x0 + 138, "BOOT")):
        h.rect(bx - 9, y0 + 360, 18, 14, fill=HexColor("#c9ccd1"), stroke=HexColor("#7f848b"), lw=0.6, r=2)
        h.circulo(bx, y0 + 367, 4, fill=HexColor("#2a2a2a"))
        h.texto(bx, y0 + 384, nombre, 5.5, HexColor("#c9ccd1"), "Texto-Semi", "c")
    h.circulo(x0 + 93, y0 + 300, 2.5, fill=HexColor("#ff3b30"))
    h.rect(x0 + w / 2 - 17, y0 + alto - 6, 34, 18, fill=HexColor("#b9bec6"), stroke=HexColor("#6f747b"), lw=0.8, r=2)
    izq = ["EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND1", "VIN"]
    der = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "D17", "D16", "D4", "D2", "D15", "GND2", "3V3"]
    serig_der = {"D17": "TX2", "D16": "RX2", "GND2": "GND"}
    for i, (a, b) in enumerate(zip(izq, der)):
        y = y0 + 78 + i * 22
        for px, nombre, ali, dx in ((x0 + 15, a, "i", 10), (x0 + w - 15, b, "d", -10)):
            h.rect(px - 6, y - 6, 12, 12, fill=HexColor("#2c2c2c"))
            h.rect(px - 2.6, y - 2.6, 5.2, 5.2, fill=HexColor("#d4af37"))
            cab.ancla(f"U1.{nombre}", px, y)
            etiqueta = serig_der.get(nombre, nombre.replace("GND1", "GND"))
            h.texto(px + dx, y + 3, etiqueta, 7, white, "Texto-Semi", ali)


def tb6612(h, cab, x0, y0):
    w, alto = 140, 220
    h.rect(x0 + 4, y0 + 5, w, alto, fill=HexColor("#000000"), alpha=0.2, r=5)
    h.rect(x0, y0, w, alto, fill=HexColor("#c8102e"), stroke=HexColor("#7c0a1c"), lw=1, r=5)
    h.rect(x0 + 50, y0 + 80, 40, 60, fill=HexColor("#151515"), r=2)
    for i in range(6):
        h.rect(x0 + 45, y0 + 86 + i * 9, 5, 3, fill=HexColor("#b0b0b0"))
        h.rect(x0 + 90, y0 + 86 + i * 9, 5, 3, fill=HexColor("#b0b0b0"))
    h.texto(x0 + 70, y0 + 106, "TB6612", 6.5, HexColor("#d0d0d0"), "Texto-Semi", "c", rot=90)
    h.rect(x0 + 56, y0 + 160, 28, 16, fill=HexColor("#d9b26a"), r=2)
    izq = ["PWMA", "AIN2", "AIN1", "STBY", "BIN1", "BIN2", "PWMB", "GND1"]
    der = ["VM", "VCC", "GND2", "AO1", "AO2", "BO2", "BO1", "GND3"]
    for i, (a, b) in enumerate(zip(izq, der)):
        y = y0 + 25 + i * 24
        for px, nombre, ali, dx in ((x0 + 12, a, "i", 10), (x0 + w - 12, b, "d", -10)):
            h.circulo(px, y, 5.5, fill=HexColor("#d4af37"), stroke=HexColor("#8a6d14"), lw=0.6)
            h.circulo(px, y, 2.2, fill=HexColor("#2a2a2a"))
            cab.ancla(f"U2.{nombre}", px, y)
            h.texto(px + dx, y + 3, nombre.rstrip("123") if nombre.startswith("GND") else nombre,
                    7, white, "Texto-Semi", ali)
    h.texto(x0 + w / 2, y0 - 8, "U2 TB6612FNG (breakout)", 9, TINTA, "Texto-Semi", "c")


def motor(h, cab, ref, x0, y0, nombre, pines_arriba_abajo):
    h.rect(x0 + 4, y0 + 5, 260, 100, fill=HexColor("#000000"), alpha=0.15, r=8)
    # caja reductora
    h.rect(x0 + 62, y0, 196, 100, fill=HexColor("#f2c230"), stroke=HexColor("#c4951b"), lw=1.2, r=8)
    h.circulo(x0 + 120, y0 + 50, 6, fill=HexColor("#d9a922"), stroke=HexColor("#b4861a"), lw=0.8)
    h.circulo(x0 + 225, y0 + 50, 6, fill=HexColor("#d9a922"), stroke=HexColor("#b4861a"), lw=0.8)
    h.rect(x0 + 180, y0 - 14, 16, 128, fill=HexColor("#f4f4f4"), stroke=HexColor("#bdbdbd"), lw=0.8, r=3)
    # motor
    h.rect(x0 + 6, y0 + 18, 60, 64, fill=HexColor("#c9ced6"), stroke=HexColor("#868c95"), lw=1, r=6)
    h.rect(x0 + 2, y0 + 30, 10, 40, fill=HexColor("#9aa1ab"), r=3)
    for nombre_pin, ty in pines_arriba_abajo:
        h.rect(x0 - 8, ty - 4, 14, 8, fill=HexColor("#c9a24a"), stroke=HexColor("#8a6d1e"), lw=0.6, r=1.5)
        cab.ancla(f"{ref}.{nombre_pin}", x0, ty)
        h.texto(x0 + 16, ty + 3, nombre_pin, 7, TINTA, "Texto-Semi")
    h.texto(x0 + 160, y0 + 47, ref, 12, HexColor("#5a4308"), "Texto-Semi", "c")
    h.texto(x0 + 160, y0 + 62, nombre, 8, HexColor("#5a4308"), "Texto", "c")


def modulo_pines(h, cab, ref, pines, y, color=white):
    for nombre, x in pines:
        h.rect(x - 4, y - 4, 8, 12, fill=HexColor("#2a2a2a"))
        h.rect(x - 1.4, y + 2, 2.8, 10, fill=HexColor("#d4af37"))
        cab.ancla(f"{ref}.{nombre}", x, y + 12)


def sensores(h, cab):
    sombra = HexColor("#000000")
    # --- TDS ---
    h.rect(378, 254, 110, 70, fill=sombra, alpha=0.18, r=4)
    h.rect(375, 250, 110, 70, fill=HexColor("#1c2f5e"), stroke=HexColor("#0e1a38"), lw=1, r=4)
    h.rect(400, 262, 26, 18, fill=HexColor("#111111"), r=2)
    h.rect(442, 262, 30, 14, fill=HexColor("#f2f2f2"), stroke=HexColor("#b5b5b5"), lw=0.6, r=1.5)
    h.texto(385, 300, "TDS", 9, white, "Texto-Semi")
    modulo_pines(h, cab, "U5", [("A", 410), ("GND", 430), ("VCC", 450)], 320)
    for t, x in (("A", 410), ("−", 430), ("+", 450)):
        h.texto(x, 313, t, 6.5, white, "Texto-Semi", "c")
    h.rect(380, 150, 90, 20, fill=HexColor("#1a1a1a"), stroke=HexColor("#000000"), lw=1, r=9)
    h.rect(370, 153, 12, 3, fill=HexColor("#c9ced6"))
    h.rect(370, 164, 12, 3, fill=HexColor("#c9ced6"))
    cab.dibujar_cable([(470, 160), (500, 165), (500, 215), (457, 230), (457, 262)], HexColor("#1a1a1a"), 2.6, False)
    h.texto(430, 140, "U5 · TDS Solviora", 9, TINTA, "Texto-Semi", "c")

    # --- Turbidez (pinout de la imagen del fabricante: GND, OUT, VCC) ---
    h.rect(554, 244, 56, 92, fill=sombra, alpha=0.18, r=3)
    h.rect(551, 240, 56, 92, fill=HexColor("#c62828"), stroke=HexColor("#7f1515"), lw=1, r=3)
    h.rect(561, 230, 36, 16, fill=HexColor("#f4f4f4"), stroke=HexColor("#b5b5b5"), lw=0.6, r=1.5)
    h.circulo(566, 262, 6, fill=HexColor("#e9e9e9"), stroke=HexColor("#9a9a9a"), lw=0.6)
    h.rect(578, 276, 20, 18, fill=HexColor("#151515"), r=1.5)
    h.circulo(595, 258, 3, fill=HexColor("#ff5a4e"))
    modulo_pines(h, cab, "U4", [("GND", 565), ("OUT", 580), ("VCC", 595)], 332)
    for t, x in (("G", 565), ("O", 580), ("V", 595)):
        h.texto(x, 326, t, 6, white, "Texto-Semi", "c")
    h.rect(548, 150, 64, 46, fill=HexColor("#dfe9f1"), stroke=HexColor("#9fb3c4"), lw=1, r=10)
    h.rect(571, 150, 18, 26, fill=HexColor("#ffffff"), stroke=HexColor("#9fb3c4"), lw=0.8)
    cab.dibujar_cable([(580, 196), (580, 231)], HexColor("#1a1a1a"), 2.6, False)
    h.texto(580, 140, "U4 · Turbidez", 9, TINTA, "Texto-Semi", "c")

    # --- pH ---
    h.rect(668, 254, 120, 70, fill=sombra, alpha=0.18, r=4)
    h.rect(665, 250, 120, 70, fill=HexColor("#1e5bb8"), stroke=HexColor("#103a7a"), lw=1, r=4)
    h.circulo(690, 266, 11, fill=HexColor("#cdd2d9"), stroke=HexColor("#7c828b"), lw=1)
    h.circulo(690, 266, 4, fill=HexColor("#e8c25a"))
    for px in (735, 760):
        h.rect(px - 7, 260, 14, 14, fill=HexColor("#2d6fd6"), stroke=HexColor("#0c3a87"), lw=0.6)
        h.circulo(px, 267, 4, fill=HexColor("#f0f0f0"))
    h.texto(675, 300, "pH", 9, white, "Texto-Semi")
    modulo_pines(h, cab, "U3", [("AO", 705), ("GND", 725), ("VCC", 745)], 320)
    for t, x in (("AO", 705), ("G", 725), ("V", 745)):
        h.texto(x, 313, t, 6, white, "Texto-Semi", "c")
    h.rect(662, 150, 120, 22, fill=HexColor("#2b2b2b"), stroke=HexColor("#111111"), lw=1, r=10)
    h.rect(782, 153, 26, 16, fill=HexColor("#dfeef6"), stroke=HexColor("#9fb3c4"), lw=0.8, r=7)
    cab.dibujar_cable([(662, 161), (640, 170), (640, 230), (690, 240), (690, 255)], HexColor("#1a1a1a"), 2.6, False)
    h.texto(725, 140, "U3 · pH (PH014, BNC)", 9, TINTA, "Texto-Semi", "c")

    # --- DHT11 ---
    h.rect(988, 234, 62, 96, fill=sombra, alpha=0.18, r=3)
    h.rect(985, 230, 62, 96, fill=HexColor("#1f4f9a"), stroke=HexColor("#11316a"), lw=1, r=3)
    h.rect(993, 238, 46, 56, fill=HexColor("#3d8de0"), stroke=HexColor("#1d5aa8"), lw=0.8, r=2)
    for i in range(5):
        for j in range(4):
            h.rect(998 + j * 10, 243 + i * 10, 6, 6, fill=HexColor("#1d5aa8"), r=1)
    modulo_pines(h, cab, "U7", [("DATA", 1001), ("GND", 1016), ("VCC", 1031)], 326)
    for t, x in (("S", 1001), ("−", 1016), ("+", 1031)):
        h.texto(x, 318, t, 6.5, white, "Texto-Semi", "c")
    h.texto(1016, 220, "U7 · DHT11 (opcional)", 9, TINTA, "Texto-Semi", "c")

    # --- DS18B20 ---
    h.rect(1240, 196, 110, 20, fill=HexColor("#c4c9d0"), stroke=HexColor("#7d838c"), lw=1, r=9)
    h.rect(1240, 199, 110, 5, fill=HexColor("#e7eaee"))
    h.rect(1226, 198, 18, 16, fill=HexColor("#2b2b2b"), r=3)
    cab.dibujar_cable([(1226, 206), (1200, 210), (1185, 250), (1175, 300)], HexColor("#1a1a1a"), 5.5, False)
    cab.ancla("U6.DATA", 1165, 312)
    cab.ancla("U6.GND", 1172, 312)
    cab.ancla("U6.VCC", 1179, 312)
    h.texto(1295, 186, "U6 · DS18B20 impermeable", 9, TINTA, "Texto-Semi", "c")


def diagrama_cableado(pdf, png):
    W, H = 1920, 1080
    h = Hoja(pdf, W, H, "HYDRA AI — Diagrama de conexiones electrónicas V1.0")
    cab = Cableado(h)
    h.rect(0, 0, W, H, fill=white)
    h.texto(60, 54, "HYDRA AI — Diagrama de conexiones electrónicas V1.0", 26, TINTA, "Texto-Semi")
    h.texto(60, 80, "Vista de cableado del diseño propuesto · ESP32 DevKit V1 de 30 pines sobre dos placas "
                    "perforadas unidas · mismas redes que el esquemático", 12.5, GRIS)

    placa_perforada(h, 360, 370, 940, 1030, "Placa perforada A")
    placa_perforada(h, 940, 370, 1520, 1030, "Placa perforada B")

    # --- buses de alimentacion sobre la placa ---
    cab.bus("bus:GND", [(395, 440), (1508, 440), (1508, 980), (410, 980)])
    cab.bus("bus:GND", [(600, 700), (600, 980)])
    cab.bus("bus:+5V", [(390, 986), (390, 456), (845, 456)])
    cab.bus("bus:+3V3", [(1080, 456), (1480, 456)])

    # --- componentes ---
    esp32(h, cab, 857, 470)
    tb6612(h, cab, 1270, 565)
    sensores(h, cab)
    bornera(h, cab, "J5", 430, 382, 3)
    bornera(h, cab, "J4", 580, 382, 3)
    bornera(h, cab, "J3", 725, 382, 3)
    bornera(h, cab, "J6", 1100, 382, 3)
    bornera(h, cab, "J7", 1165, 382, 3, etq_der=True)
    bornera(h, cab, "J1", 400, 996, 2, arriba=False)
    bornera(h, cab, "J2", 1450, 996, 2, arriba=False)
    motor(h, cab, "M1", 1612, 470, "Motor izquierdo", [("1", 505), ("2", 535)])
    motor(h, cab, "M2", 1612, 810, "Motor derecho", [("2", 845), ("1", 875)])

    # resistencias, capacitores, LEDs y pulsador: (ref, a, b)
    divisores = [("TDS", "J5", "R5", "R6", "C7", "D33", 410, 680),
                 ("TURB", "J4", "R3", "R4", "C6", "D32", 560, 658),
                 ("PH", "J3", "R1", "R2", "C5", "D34", 705, 614)]
    for _, j, rs, ri, cf, pin, s, r in divisores:
        for nombre, x, y in ((f"{rs}.1", s, r), (f"{rs}.2", s + 70, r), (f"{ri}.1", s + 90, r),
                             (f"{ri}.2", s + 90, r - 60), (f"{cf}.1", s + 115, r), (f"{cf}.2", s + 115, r - 36)):
            cab.ancla(nombre, x, y)
    pasivos = {"R7.1": (1170, 520), "R7.2": (1170, 476), "R8.1": (1108, 520), "R8.2": (1108, 476),
               "R9.1": (850, 812), "R9.2": (850, 834),
               "R10.1": (745, 724), "R10.2": (695, 724), "R11.1": (745, 754), "R11.2": (695, 754),
               "R12.1": (745, 784), "R12.2": (695, 784),
               "D1.A": (668, 724), "D1.K": (648, 724), "D2.A": (668, 754), "D2.K": (648, 754),
               "D3.A": (668, 784), "D3.K": (648, 784),
               "SW1.1": (690, 812), "SW1.2": (720, 812), "SW1.3": (690, 842), "SW1.4": (720, 842),
               "C1.1": (575, 856), "C1.2": (575, 890),
               "C2.1": (1420, 510), "C2.2": (1452, 510), "C3.1": (1440, 880), "C3.2": (1476, 880),
               "C4.1": (1440, 810), "C4.2": (1472, 810)}
    for nombre, (x, y) in pasivos.items():
        cab.ancla(nombre, x, y)

    # --- cables ---
    K = cab.cable
    # alimentacion
    K("J1.1", ("bus:+5V", 390, 986), ROJO)
    K("J1.2", ("bus:GND", 410, 980), NEGRO)
    K("J2.2", ("bus:GND", 1460, 980), NEGRO)
    K(("bus:+5V", 390, 856), "C1.1", ROJO)
    K("C1.1", "U1.VIN", ROJO)
    K("C1.2", ("bus:GND", 600, 890), NEGRO)
    K("U1.3V3", ("bus:+3V3", 1200, 456), NARANJA, [(1200, 856)])
    K("U1.GND2", ("bus:GND", 1036, 980), NEGRO, [(1036, 834)])
    K("J2.1", "C3.1", ROJO)
    K("C3.1", "C4.1", ROJO)
    K("C4.1", "U2.VM", ROJO, [(1440, 590)])
    K("C3.2", ("bus:GND", 1508, 880), NEGRO)
    K("C4.2", ("bus:GND", 1508, 810), NEGRO)
    K(("bus:+3V3", 1420, 456), "C2.1", NARANJA)
    K("C2.1", "U2.VCC", NARANJA, [(1420, 614)])
    K("C2.2", ("bus:GND", 1508, 510), NEGRO)
    K("U2.GND2", ("bus:GND", 1508, 638), NEGRO)
    # sensores analogicos: bornera, divisor y GPIO
    for nombre, j, rs, ri, cf, pin, s, r in divisores:
        K(f"{j}.1", f"{rs}.1", AMARILLO)
        K(f"{j}.2", ("bus:GND", s + 20, 440), NEGRO)
        K(f"{j}.3", ("bus:+5V", s + 40, 456), ROJO)
        K(f"{rs}.2", f"{ri}.1", AMARILLO)
        K(f"{ri}.1", f"{cf}.1", AMARILLO)
        K(f"{cf}.1", f"U1.{pin}", AMARILLO)
        K(f"{ri}.2", ("bus:GND", s + 90, 440), NEGRO)
        K(f"{cf}.2", ("bus:GND", s + 115, 440), NEGRO)
    # sensores digitales con pull-up
    K("J6.1", "R8.1", VERDE, [(1080, 520)])
    K("R8.1", "U1.D22", VERDE, [(1108, 570)])
    K("R8.2", ("bus:+3V3", 1108, 456), NARANJA)
    K("J6.2", ("bus:GND", 1100, 440), NEGRO)
    K("J6.3", ("bus:+3V3", 1120, 456), NARANJA)
    K("J7.1", "R7.1", VERDE, [(1145, 520)])
    K("R7.1", "U1.D4", VERDE, [(1170, 768)])
    K("R7.2", ("bus:+3V3", 1170, 456), NARANJA)
    K("J7.2", ("bus:GND", 1165, 440), NEGRO)
    K("J7.3", ("bus:+3V3", 1185, 456), NARANJA)
    # cables de los modulos a sus borneras
    for mod, j, orden in (("U5", "J5", ["A", "GND", "VCC"]), ("U4", "J4", ["OUT", "GND", "VCC"]),
                          ("U3", "J3", ["AO", "GND", "VCC"]), ("U7", "J6", ["DATA", "GND", "VCC"]),
                          ("U6", "J7", ["DATA", "GND", "VCC"])):
        for i, pin in enumerate(orden):
            col = {"GND": NEGRO, "VCC": ROJO if j in ("J3", "J4", "J5") else NARANJA}.get(
                pin, AMARILLO if j in ("J3", "J4", "J5") else VERDE)
            (xa, ya), (xb, yb) = cab.anclas[f"{mod}.{pin}"], cab.anclas[f"{j}.{i + 1}@cable"]
            via = [(xa, ya + (yb - ya) * 0.45), (xb, ya + (yb - ya) * 0.55)] if abs(xa - xb) > 1 else []
            K(f"{mod}.{pin}", f"{j}.{i + 1}@cable", col, via)
    # controlador de motores
    K("U1.D13", "R9.1", MORADO)
    K("R9.2", "U1.GND1", NEGRO)
    paquete = [("R9.1", "U2.STBY", 843, 937, 1215), ("U1.D14", "U2.BIN1", 836, 944, 1225),
               ("U1.D27", "U2.PWMA", 829, 951, 1235), ("U1.D26", "U2.AIN2", 822, 958, 1245),
               ("U1.D25", "U2.AIN1", 815, 965, 1255)]
    for a, b, xk, fila, xr in paquete:
        (xa, ya), (xb, yb) = cab.anclas[a], cab.anclas[b]
        red = {"U2.STBY": "STBY", "U2.BIN1": "BIN1", "U2.PWMA": "PWMA", "U2.AIN2": "AIN2", "U2.AIN1": "AIN1"}[b]
        K(a, b, COLOR_RED[red], [(xk, ya), (xk, fila), (xr, fila), (xr, yb)])
    K("U1.D17", "U2.PWMB", AZUL, [(1268, 724), (1268, 734)])
    K("U1.D16", "U2.BIN2", MORADO, [(1262, 746), (1262, 710)])
    K("U2.AO1", "M1.1", CAFE, [(1540, 662), (1540, 505)])
    K("U2.AO2", "M1.2", CAFE, [(1556, 686), (1556, 535)])
    K("U2.BO2", "M2.2", CAFE, [(1572, 710), (1572, 845)])
    K("U2.BO1", "M2.1", CAFE, [(1528, 734), (1528, 875)])
    # LEDs y pulsador
    leds = [("U1.D18", "R10.1", 1045, 906, 790), ("U1.D19", "R11.1", 1052, 913, 783),
            ("U1.D21", "SW1.2", 1059, 920, 776), ("U1.D23", "R12.1", 1066, 927, 769)]
    for a, b, xs, fila, xu in leds:
        (xa, ya), (xb, yb) = cab.anclas[a], cab.anclas[b]
        K(a, b, VERDE, [(xs, ya), (xs, fila), (xu, fila), (xu, yb)])
    for r, d in (("R10", "D1"), ("R11", "D2"), ("R12", "D3")):
        K(f"{r}.2", f"{d}.A", VERDE)
        K(f"{d}.K", ("bus:GND", 600, cab.anclas[f"{d}.K"][1]), NEGRO)
    K("SW1.3", ("bus:GND", 600, 842), NEGRO)

    # --- dibujo en capas: buses, componentes pasivos, cables ---
    for nodo, segs in cab.buses.items():
        color = {"bus:GND": NEGRO, "bus:+5V": ROJO, "bus:+3V3": NARANJA}[nodo]
        for x1, y1, x2, y2 in segs:
            cab.dibujar_cable([(x1, y1), (x2, y2)], color, 3.6, soldar=False)
    h.texto(462, 436, "GND", 7.5, TINTA, "Texto-Semi")
    h.texto(462, 452, "+5V", 7.5, ROJO, "Texto-Semi")
    h.texto(1235, 452, "+3V3", 7.5, oscuro(NARANJA, 0.8), "Texto-Semi")
    for _, j, rs, ri, cf, pin, s, r in divisores:
        resistencia(h, (s, r), (s + 70, r), "10 kΩ", rs, "arriba")
        resistencia(h, (s + 90, r), (s + 90, r - 60), "15 kΩ", ri, "izq")
        capacitor(h, (s + 115, r), (s + 115, r - 36), cf, etq=(s + 124, r - 22, "i"))
    resistencia(h, (1108, 520), (1108, 476), "10 kΩ", "R8", "vertical")
    resistencia(h, (1170, 520), (1170, 476), "4.7 kΩ", "R7", "vertical")
    # R9 parada junto al header del ESP32 (vista superior)
    h.linea(850, 812, 850, 834, HexColor("#9c9c9c"), 1.6)
    h.circulo(850, 817, 5.5, fill=HexColor("#dcc690"), stroke=HexColor("#b89a5e"), lw=0.8)
    h.circulo(850, 817, 3.4, stroke=HexColor("#7b4a1e"), lw=1.2)
    h.linea(768, 826, 843, 819, HexColor("#8a8a8a"), 0.8, dash=[2, 2])
    h.texto(766, 829, "R9 10 kΩ", 8.5, TINTA, "Texto-Semi", "d")
    for r, y in (("R10", 724), ("R11", 754), ("R12", 784)):
        resistencia(h, (745, y), (695, y), "470 Ω", r, "arriba")
    led(h, (668, 724), (648, 724), HexColor("#30c04f"), "D1", "verde")
    led(h, (668, 754), (648, 754), HexColor("#2f7bff"), "D2", "azul")
    led(h, (668, 784), (648, 784), HexColor("#ffcc00"), "D3", "amarillo")
    h.rect(688, 810, 34, 34, fill=HexColor("#000000"), alpha=0.18, r=3)
    h.rect(688, 810, 34, 34, fill=HexColor("#2e2e2e"), stroke=HexColor("#111111"), lw=1, r=3)
    h.circulo(705, 827, 10, fill=HexColor("#151515"), stroke=HexColor("#3c3c3c"), lw=1)
    h.texto(684, 832, "SW1 pulsador", 8.5, TINTA, "Texto-Semi", "d")
    capacitor(h, (575, 856), (575, 890), "C1", etq=(566, 874, "d"))
    capacitor(h, (1420, 510), (1452, 510), "C2", etq=(1458, 494, "i"))
    capacitor(h, (1440, 810), (1472, 810), "C4", etq=(1432, 806, "d"))
    electrolitico(h, (1440, 880), (1476, 880), "C3", "470 µF", (1432, 878, "d"))
    for pts, color, _, _ in cab.cables:
        cab.dibujar_cable(pts, color)
    for nombre in ("SW1.1", "SW1.2", "SW1.3", "SW1.4"):
        x, y = cab.anclas[nombre]
        h.rect(x - 2.5, y - 2.5, 5, 5, fill=HexColor("#c8c8c8"), stroke=HexColor("#7a7a7a"), lw=0.5)

    # cables de las fuentes externas
    for x, col in ((390, ROJO), (410, NEGRO)):
        cab.dibujar_cable([(x, 1030), (x, 1052)], col, 3.3, soldar=False)
    h.texto(422, 1050, "J1 · a fuente regulada de 5 V (lógica)", 9, TINTA, "Texto-Semi")
    for x, col in ((1440, ROJO), (1460, NEGRO)):
        cab.dibujar_cable([(x, 1030), (x, 1052)], col, 3.3, soldar=False)
    h.texto(1472, 1050, "J2 · a fuente regulada de 5 V (motores)", 9, TINTA, "Texto-Semi")
    h.texto(1452, 580, "VM 5 V motores", 7.5, ROJO, "Texto-Semi")

    # leyenda
    leyenda = [(ROJO, "5 V"), (NARANJA, "3.3 V"), (NEGRO, "GND"), (AMARILLO, "Analógica"),
               (VERDE, "Digital"), (AZUL, "PWM"), (MORADO, "Control de motores"), (CAFE, "Potencia a motores")]
    x = 700
    for col, nombre in leyenda:
        cab.dibujar_cable([(x, 1047), (x + 22, 1047)], col, 3.3, soldar=False)
        h.texto(x + 28, 1050.5, nombre, 9, TINTA)
        x += 40 + pdfmetrics.stringWidth(nombre, "Texto", 9)

    # notas
    notas = ["Divisores 10 kΩ / 15 kΩ: 5 V en el sensor → 3.0 V en el GPIO.",
             "Pines del ESP32 según DevKit V1 de 30 pines; TB6612FNG según",
             "breakout tipo SparkFun. Verificar contra la tarjeta comprada.",
             "Orden físico de pines de pH, TDS y DHT11: cambia por fabricante;",
             "conectar por nombre (VCC, GND, señal).",
             "Las tierras se unen; +5V, +5V_MOT y +3V3 no."]
    h.rect(1560, 935, 340, 125, fill=HexColor("#f5f5f7"), stroke=HexColor("#e3e3e8"), lw=1, r=6)
    h.texto(1574, 955, "Notas", 10, TINTA, "Texto-Semi")
    for i, s in enumerate(notas):
        h.texto(1574, 973 + i * 14.5, s, 8.5, TINTA)

    h.cerrar(png, dpi=144)
    return cab.nodos()


# ============================================================================
# 2. ESQUEMATICO TIPO KiCad
# ============================================================================
K_CUERPO, K_RELLENO = HexColor("#840000"), HexColor("#ffffc2")
K_CABLE, K_TEXTO, K_REF = HexColor("#008400"), HexColor("#008484"), HexColor("#008484")
K_FONDO, K_REJILLA = HexColor("#fffdf6"), HexColor("#efe8d6")


class Esquema:
    def __init__(self, h):
        self.h = h
        self.uf = UnionFind()
        self.pin_en = {}  # punto -> ref.pin

    @staticmethod
    def k(x, y):
        return (round(x, 1), round(y, 1))

    def unir(self, a, b):
        self.uf.unir(("p",) + self.k(*a), ("p",) + self.k(*b))

    def nombre(self, pt, red):
        self.uf.unir(("p",) + self.k(*pt), ("red", red))

    def pin(self, ref_pin, pt):
        self.pin_en[self.k(*pt)] = ref_pin
        self.uf.buscar(("p",) + self.k(*pt))

    # cables verdes: una lista de puntos; cada vertice es nodo
    def cable(self, *pts):
        for a, b in zip(pts, pts[1:]):
            self.h.linea(*a, *b, K_CABLE, 1.6)
            self.unir(a, b)

    def union(self, x, y):
        self.h.circulo(x, y, 3.2, fill=K_CABLE)

    def redes(self):
        grupos = defaultdict(set)
        for pt, rp in self.pin_en.items():
            grupos[self.uf.buscar(("p",) + pt)].add(rp)
        return list(grupos.values())


def k_texto(h, x, y, s, tam=9, color=K_TEXTO, alinear="i", fuente="Mono", rot=0):
    h.texto(x, y, s, tam, color, fuente, alinear, rot)


def k_res(h, e, ref, valor, x, y, vertical=True, invertir=False):
    """Resistencia IEC. (x, y) = extremo de arriba o izquierdo (pin 1, o pin 2 si invertir)."""
    if vertical:
        p1, p2 = (x, y), (x, y + 60)
        h.linea(x, y, x, y + 15, K_CUERPO, 1.4)
        h.linea(x, y + 45, x, y + 60, K_CUERPO, 1.4)
        h.rect(x - 5, y + 15, 10, 30, stroke=K_CUERPO, lw=1.4)
        k_texto(h, x + 9, y + 28, ref, 9, K_REF)
        k_texto(h, x + 9, y + 39, valor, 9, K_TEXTO)
    else:
        p1, p2 = (x, y), (x + 60, y)
        h.linea(x, y, x + 15, y, K_CUERPO, 1.4)
        h.linea(x + 45, y, x + 60, y, K_CUERPO, 1.4)
        h.rect(x + 15, y - 5, 30, 10, stroke=K_CUERPO, lw=1.4)
        k_texto(h, x + 30, y - 9, f"{ref} {valor}", 9, K_REF, "c")
    if invertir:
        p1, p2 = p2, p1
    e.pin(f"{ref}.1", p1)
    e.pin(f"{ref}.2", p2)
    return p1, p2


def k_cap(h, e, ref, valor, x, y, polar=False):
    """Capacitor vertical. (x, y) = pin 1 (arriba). Largo 50."""
    h.linea(x, y, x, y + 22, K_CUERPO, 1.4)
    h.linea(x, y + 28, x, y + 50, K_CUERPO, 1.4)
    h.linea(x - 11, y + 22, x + 11, y + 22, K_CUERPO, 2)
    if polar:
        c = h.c
        c.saveState()
        c.setStrokeColor(K_CUERPO)
        c.setLineWidth(2)
        c.arc(x - 11, h.Y(y + 36) - 8, x + 11, h.Y(y + 36) + 8, 20, 140)
        c.restoreState()
        k_texto(h, x - 16, y + 18, "+", 10, K_CUERPO, "c")
    else:
        h.linea(x - 11, y + 28, x + 11, y + 28, K_CUERPO, 2)
    k_texto(h, x + 15, y + 22, ref, 9, K_REF)
    k_texto(h, x + 15, y + 33, valor, 9, K_TEXTO)
    e.pin(f"{ref}.1", (x, y))
    e.pin(f"{ref}.2", (x, y + 50))
    return (x, y), (x, y + 50)


def k_gnd(h, e, x, y, dir="abajo"):
    if dir == "abajo":
        h.linea(x, y, x, y + 8, K_CUERPO, 1.4)
        h.poligono([(x - 8, y + 8), (x + 8, y + 8), (x, y + 16)], stroke=K_CUERPO, lw=1.4)
    else:  # derecha
        h.linea(x, y, x + 8, y, K_CUERPO, 1.4)
        h.poligono([(x + 8, y - 8), (x + 8, y + 8), (x + 16, y)], stroke=K_CUERPO, lw=1.4)
    e.nombre((x, y), "GND")


def k_vcc(h, e, x, y, red, dir="arriba"):
    if dir == "arriba":
        h.linea(x, y, x, y - 12, K_CUERPO, 1.4)
        h.linea(x - 7, y - 12, x + 7, y - 12, K_CUERPO, 1.6)
        h.poligono([(x - 4, y - 12), (x + 4, y - 12), (x, y - 18)], fill=K_CUERPO)
        k_texto(h, x, y - 22, red, 9, K_CUERPO, "c", "Mono-Negrita")
    else:  # derecha
        h.linea(x, y, x + 12, y, K_CUERPO, 1.4)
        h.linea(x + 12, y - 7, x + 12, y + 7, K_CUERPO, 1.6)
        k_texto(h, x + 17, y + 3.5, red, 9, K_CUERPO, "i", "Mono-Negrita")
    e.nombre((x, y), red)


def k_etiqueta(h, e, x, y, red, lado):
    """Etiqueta global. (x, y) = punto de conexion. lado: hacia donde se dibuja la etiqueta."""
    w = pdfmetrics.stringWidth(red, "Mono", 9) + 14
    if lado == "izq":
        pts = [(x, y), (x - 7, y - 7), (x - w, y - 7), (x - w, y + 7), (x - 7, y + 7)]
        tx = x - w / 2 - 3
    else:
        pts = [(x, y), (x + 7, y - 7), (x + w, y - 7), (x + w, y + 7), (x + 7, y + 7)]
        tx = x + w / 2 + 3
    h.poligono(pts, fill=HexColor("#fff6f0"), stroke=K_CUERPO, lw=1.1)
    k_texto(h, tx, y + 3.2, red, 9, K_CUERPO, "c")
    e.nombre((x, y), red)


def k_conector(h, e, ref, x, y, pines, titulo):
    """Conector con pines a la derecha. pines: [(numero, nombre)]. Devuelve puntos de los pines."""
    alto = 20 * len(pines) + 10
    h.rect(x, y, 44, alto, fill=K_RELLENO, stroke=K_CUERPO, lw=1.4)
    pts = {}
    for i, (num, nombre) in enumerate(pines):
        py = y + 15 + 20 * i
        h.linea(x + 44, py, x + 70, py, K_CUERPO, 1.4)
        k_texto(h, x + 40, py + 3.2, nombre, 8, K_TEXTO, "d")
        k_texto(h, x + 52, py - 3, num, 7.5, K_CUERPO, "c")
        pts[num] = (x + 70, py)
        e.pin(f"{ref}.{num}", (x + 70, py))
    k_texto(h, x, y - 6, ref, 9.5, K_REF, "i", "Mono-Negrita")
    k_texto(h, x, y + alto + 13, titulo, 8.5, K_TEXTO)
    return pts


def k_ic(h, e, ref, x, y, w, izq, der, paso, titulo, valor):
    """Circuito con pines a los lados. izq/der: [(pin, nombre visible)]."""
    n = max(len(izq), len(der))
    alto = paso * n + 30
    h.rect(x, y, w, alto, fill=K_RELLENO, stroke=K_CUERPO, lw=1.6)
    pts = {}
    for lado, lista in (("i", izq), ("d", der)):
        for i, (pin, visible) in enumerate(lista):
            if pin is None:
                continue
            py = y + 25 + paso * i
            if lado == "i":
                h.linea(x - 28, py, x, py, K_CUERPO, 1.4)
                k_texto(h, x + 5, py + 3.2, visible, 8.5, K_TEXTO)
                pts[pin] = (x - 28, py)
            else:
                h.linea(x + w, py, x + w + 28, py, K_CUERPO, 1.4)
                k_texto(h, x + w - 5, py + 3.2, visible, 8.5, K_TEXTO, "d")
                pts[pin] = (x + w + 28, py)
            e.pin(f"{ref}.{pin}", pts[pin])
    k_texto(h, x, y - 18, ref, 10, K_REF, "i", "Mono-Negrita")
    k_texto(h, x, y - 6, valor, 9, K_TEXTO)
    k_texto(h, x, y + alto + 14, titulo, 8.5, K_TEXTO)
    return pts


def k_led(h, e, ref, x, y, color_nombre):
    """LED horizontal, anodo en (x, y), catodo en (x + 60, y)."""
    h.linea(x, y, x + 20, y, K_CUERPO, 1.4)
    h.linea(x + 40, y, x + 60, y, K_CUERPO, 1.4)
    h.poligono([(x + 20, y - 9), (x + 20, y + 9), (x + 38, y)], fill=K_RELLENO, stroke=K_CUERPO, lw=1.4)
    h.linea(x + 39, y - 9, x + 39, y + 9, K_CUERPO, 1.8)
    for dx in (0, 7):
        h.linea(x + 28 + dx, y - 11, x + 35 + dx, y - 18, K_CUERPO, 1)
        h.poligono([(x + 35 + dx, y - 18), (x + 31 + dx, y - 17), (x + 34 + dx, y - 14)], fill=K_CUERPO)
    k_texto(h, x + 30, y + 22, f"{ref} {color_nombre}", 9, K_REF, "c")
    e.pin(f"{ref}.A", (x, y))
    e.pin(f"{ref}.K", (x + 60, y))


def k_motor(h, e, ref, x, y, nombre):
    """Motor vertical: pin 1 en (x, y), pin 2 en (x, y + 40)."""
    h.linea(x, y, x, y + 8, K_CUERPO, 1.4)
    h.linea(x, y + 32, x, y + 40, K_CUERPO, 1.4)
    h.circulo(x, y + 20, 12, fill=K_RELLENO, stroke=K_CUERPO, lw=1.4)
    k_texto(h, x, y + 24, "M", 10, K_CUERPO, "c", "Mono-Negrita")
    k_texto(h, x + 6, y + 5, "1", 7, K_CUERPO)
    k_texto(h, x + 6, y + 40, "2", 7, K_CUERPO)
    k_texto(h, x + 18, y + 17, ref, 9, K_REF, "i", "Mono-Negrita")
    k_texto(h, x + 18, y + 28, nombre, 8, K_TEXTO)
    e.pin(f"{ref}.1", (x, y))
    e.pin(f"{ref}.2", (x, y + 40))


def k_pulsador(h, e, x, y):
    """Pulsador horizontal: pin 1 en (x, y), pin 3 en (x + 70, y)."""
    h.linea(x, y, x + 20, y, K_CUERPO, 1.4)
    h.linea(x + 50, y, x + 70, y, K_CUERPO, 1.4)
    h.circulo(x + 22, y, 2.5, stroke=K_CUERPO, lw=1.2)
    h.circulo(x + 48, y, 2.5, stroke=K_CUERPO, lw=1.2)
    h.linea(x + 18, y - 9, x + 52, y - 9, K_CUERPO, 1.6)
    h.linea(x + 35, y - 9, x + 35, y - 18, K_CUERPO, 1.4)
    h.linea(x + 29, y - 18, x + 41, y - 18, K_CUERPO, 1.4)
    k_texto(h, x + 35, y + 16, "SW1", 9, K_REF, "c", "Mono-Negrita")
    k_texto(h, x + 6, y - 4, "1", 7, K_CUERPO, "c")
    k_texto(h, x + 64, y - 4, "3", 7, K_CUERPO, "c")
    e.pin("SW1.1", (x, y))
    e.pin("SW1.3", (x + 70, y))


def k_seccion(h, x0, y0, x1, y1, titulo):
    h.rect(x0, y0, x1 - x0, y1 - y0, stroke=HexColor("#8c8473"), lw=1, dash=[5, 3], fill=None)
    h.rect(x0, y0, pdfmetrics.stringWidth(titulo, "Mono-Negrita", 10) + 16, 20, fill=HexColor("#f1ead8"))
    k_texto(h, x0 + 8, y0 + 14, titulo, 10, HexColor("#4a4232"), "i", "Mono-Negrita")


def esquematico(pdf, png):
    W, H = 1920, 1080
    h = Hoja(pdf, W, H, "HYDRA AI — Esquemático electrónico para PCB V1.0")
    e = Esquema(h)
    h.rect(0, 0, W, H, fill=K_FONDO)
    for x in range(20, W, 20):
        h.linea(x, 0, x, H, K_REJILLA, 0.4)
    for y in range(20, H, 20):
        h.linea(0, y, W, y, K_REJILLA, 0.4)
    h.rect(12, 12, W - 24, H - 24, stroke=HexColor("#6f6757"), lw=1.4)
    h.rect(18, 18, W - 36, H - 36, stroke=HexColor("#6f6757"), lw=0.6)
    k_texto(h, 40, 62, "HYDRA AI — Esquemático electrónico para PCB V1.0", 20, HexColor("#2e2a22"), "i",
            "Mono-Negrita")

    # 1. Alimentacion -----------------------------------------------------------
    k_seccion(h, 40, 90, 460, 420, "1. Alimentación y desacoplamiento")
    j1 = k_conector(h, e, "J1", 70, 150, [("1", "+"), ("2", "−")], "Entrada 5 V lógica")
    e.cable(j1["1"], (190, 165))
    k_vcc(h, e, 190, 165, "+5V", "derecha")
    e.cable(j1["2"], (230, 185), (230, 195))
    k_gnd(h, e, 230, 195)
    j2 = k_conector(h, e, "J2", 70, 270, [("1", "+"), ("2", "−")], "Entrada 5 V motores")
    e.cable(j2["1"], (190, 285))
    k_vcc(h, e, 190, 285, "+5V_MOT", "derecha")
    e.cable(j2["2"], (230, 305), (230, 315))
    k_gnd(h, e, 230, 315)
    k_vcc(h, e, 370, 160, "+5V")
    e.cable((370, 160), (370, 175))
    k_cap(h, e, "C1", "100nF", 370, 175)
    k_gnd(h, e, 370, 225)
    for i, s in enumerate(["C1 filtra la entrada de +5V.", "+3V3 sale del regulador del ESP32.",
                           "+5V, +5V_MOT y +3V3 no se unen.", "Todas las tierras se unen en GND."]):
        k_texto(h, 60, 365 + i * 13, s, 8.5, HexColor("#4a4232"))

    # 2. ESP32 ----------------------------------------------------------------------
    k_seccion(h, 480, 90, 940, 1040, "2. Microcontrolador ESP32")
    izq = [("VIN", "VIN"), ("GND1", "GND"), ("D34", "GPIO34"), ("D32", "GPIO32"), ("D33", "GPIO33"),
           ("D25", "GPIO25"), ("D26", "GPIO26"), ("D27", "GPIO27"), ("D14", "GPIO14"), ("D13", "GPIO13")]
    der = [("3V3", "3V3"), ("GND2", "GND"), ("D4", "GPIO4"), ("D22", "GPIO22"), ("D16", "GPIO16/RX2"),
           ("D17", "GPIO17/TX2"), ("D18", "GPIO18"), ("D19", "GPIO19"), ("D23", "GPIO23"), ("D21", "GPIO21")]
    u1 = k_ic(h, e, "U1", 640, 170, 160, izq, der, 64, "ESP32 DevKit V1 · solo pines usados",
              "ESP32-WROOM-32")
    redes_izq = {"D34": "PH_ADC", "D32": "TURB_ADC", "D33": "TDS_ADC", "D25": "AIN1", "D26": "AIN2",
                 "D27": "PWMA", "D14": "BIN1", "D13": "STBY"}
    redes_der = {"D4": "DS_DATA", "D22": "DHT_DATA", "D16": "BIN2", "D17": "PWMB", "D18": "LED_VERDE",
                 "D19": "LED_AZUL", "D23": "LED_AMARILLO", "D21": "BOTON"}
    x, y = u1["VIN"]
    e.cable((x, y), (x - 30, y))
    k_vcc(h, e, x - 30, y, "+5V")
    x, y = u1["GND1"]
    e.cable((x, y), (x - 30, y))
    k_gnd(h, e, x - 30, y)
    for pin, red in redes_izq.items():
        x, y = u1[pin]
        e.cable((x, y), (x - 20, y))
        k_etiqueta(h, e, x - 20, y, red, "izq")
    x, y = u1["3V3"]
    e.cable((x, y), (x + 30, y))
    k_vcc(h, e, x + 30, y, "+3V3")
    x, y = u1["GND2"]
    e.cable((x, y), (x + 30, y))
    k_gnd(h, e, x + 30, y)
    for pin, red in redes_der.items():
        x, y = u1[pin]
        e.cable((x, y), (x + 20, y))
        k_etiqueta(h, e, x + 20, y, red, "der")
    for i, s in enumerate(["GPIO34, 32 y 33 son del ADC1: leen con el WiFi encendido.",
                           "GPIO34 es solo de entrada.",
                           "GPIO21 se configura como INPUT_PULLUP.",
                           "Distribución física: DevKit V1 de 30 pines;",
                           "verificar contra la tarjeta comprada."]):
        k_texto(h, 500, 900 + i * 14, s, 8.5, HexColor("#4a4232"))

    # 3. Sensores analogicos --------------------------------------------------------
    k_seccion(h, 960, 90, 1440, 620, "3. Sensores analógicos y divisores de voltaje")
    filas = [("J3", "Sensor de pH (U3)", "R1", "R2", "C5", "PH_AO", "PH_ADC", 145),
             ("J4", "Sensor de turbidez (U4)", "R3", "R4", "C6", "TURB_AO", "TURB_ADC", 290),
             ("J5", "Sensor TDS (U5)", "R5", "R6", "C7", "TDS_AO", "TDS_ADC", 435)]
    for j, titulo, rs, ri, cf, red_ao, red_adc, yb in filas:
        p = k_conector(h, e, j, 985, yb, [("1", "SIG"), ("2", "GND"), ("3", "VCC")], titulo)
        x, y = p["2"]
        e.cable((x, y), (x + 14, y))
        k_gnd(h, e, x + 14, y, "derecha")
        x, y = p["3"]
        e.cable((x, y), (x + 14, y))
        k_vcc(h, e, x + 14, y, "+5V", "derecha")
        x, y = p["1"]
        e.cable((x, y), (x + 25, y), (1120, y))
        k_texto(h, x + 22, y - 5, red_ao, 8, K_TEXTO)
        e.nombre((x + 25, y), red_ao)
        r1, r2 = k_res(h, e, rs, "10k", 1120, y, vertical=False)
        e.cable(r2, (1230, y))
        e.union(1230, y)
        e.cable((1230, y), (1290, y))
        e.union(1290, y)
        e.cable((1290, y), (1345, y))
        k_etiqueta(h, e, 1345, y, red_adc, "der")
        k_res(h, e, ri, "15k", 1230, y, vertical=True)
        k_gnd(h, e, 1230, y + 60)
        k_cap(h, e, cf, "100nF", 1290, y)
        k_gnd(h, e, 1290, y + 50)
    for i, s in enumerate(["Divisor 10 kΩ / 15 kΩ: 5 V → 3.0 V en el GPIO.",
                           "El firmware multiplica la lectura por 1.667 (o se recalibra)."]):
        k_texto(h, 980, 588 + i * 13, s, 8.5, HexColor("#4a4232"))

    # 4. Sensores digitales -----------------------------------------------------------
    k_seccion(h, 960, 640, 1440, 1040, "4. Sensores digitales DS18B20 y DHT11")
    for j, titulo, rp, valor, red, yb in (("J7", "DS18B20 (U6)", "R7", "4.7k", "DS_DATA", 745),
                                          ("J6", "DHT11 opcional (U7)", "R8", "10k", "DHT_DATA", 900)):
        p = k_conector(h, e, j, 985, yb, [("1", "SIG"), ("2", "GND"), ("3", "VCC")], titulo)
        x, y = p["2"]
        e.cable((x, y), (x + 14, y))
        k_gnd(h, e, x + 14, y, "derecha")
        x, y = p["3"]
        e.cable((x, y), (x + 14, y))
        k_vcc(h, e, x + 14, y, "+3V3", "derecha")
        x, y = p["1"]
        e.cable((x, y), (1200, y))
        e.union(1200, y)
        e.cable((1200, y), (1345, y))
        k_etiqueta(h, e, 1345, y, red, "der")
        k_res(h, e, rp, valor, 1200, y - 60, vertical=True, invertir=True)
        k_vcc(h, e, 1200, y - 60, "+3V3")
    k_texto(h, 980, 1022, "Si el módulo DHT11 ya trae su pull-up, R8 no se coloca.", 8.5, HexColor("#4a4232"))

    # 5. TB6612FNG y motores ------------------------------------------------------------
    k_seccion(h, 1460, 90, 1880, 770, "5. Controlador TB6612FNG y motores")
    izq2 = [("PWMA", "PWMA"), ("AIN1", "AIN1"), ("AIN2", "AIN2"), ("BIN1", "BIN1"), ("BIN2", "BIN2"),
            ("PWMB", "PWMB"), ("STBY", "STBY"), ("GND1", "GND")]
    der2 = [("VCC", "VCC"), ("VM", "VM"), (None, ""), ("AO1", "AO1"), ("AO2", "AO2"), ("BO1", "BO1"),
            ("BO2", "BO2"), ("GND2", "GND"), ("GND3", "GND")]
    u2 = k_ic(h, e, "U2", 1640, 160, 100, izq2, der2, 40, "Breakout TB6612FNG", "TB6612FNG")
    for pin in ("PWMA", "AIN1", "AIN2", "BIN1", "BIN2", "PWMB"):
        x, y = u2[pin]
        e.cable((x, y), (x - 20, y))
        k_etiqueta(h, e, x - 20, y, pin, "izq")
    x, y = u2["STBY"]
    e.cable((x, y), (x - 30, y))
    e.union(x - 30, y)
    e.cable((x - 30, y), (x - 50, y))
    k_etiqueta(h, e, x - 50, y, "STBY", "izq")
    k_res(h, e, "R9", "10k", x - 30, y, vertical=True)
    k_gnd(h, e, x - 30, y + 60)
    x, y = u2["GND1"]
    e.cable((x, y), (x, y + 8))
    k_gnd(h, e, x, y + 8)
    x, y = u2["VCC"]
    e.cable((x, y), (x + 25, y))
    k_vcc(h, e, x + 25, y, "+3V3")
    x, y = u2["VM"]
    e.cable((x, y), (x + 70, y))
    k_vcc(h, e, x + 70, y, "+5V_MOT")
    for a, b, m, nombre in (("AO1", "AO2", "M1", "Motor izq."), ("BO1", "BO2", "M2", "Motor der.")):
        (xa, ya), (xb, yb) = u2[a], u2[b]
        e.cable((xa, ya), (1810, ya))
        e.cable((xb, yb), (1810, yb))
        k_motor(h, e, m, 1810, ya, nombre)
    for pin in ("GND2", "GND3"):
        x, y = u2[pin]
        e.cable((x, y), (x + 20, y))
        k_gnd(h, e, x + 20, y, "derecha")
    for xc, ref, valor, red, polar in ((1520, "C2", "100nF", "+3V3", False),
                                       (1640, "C3", "470uF", "+5V_MOT", True),
                                       (1760, "C4", "100nF", "+5V_MOT", False)):
        k_vcc(h, e, xc, 620, red)
        e.cable((xc, 620), (xc, 630))
        k_cap(h, e, ref, valor, xc, 630, polar)
        k_gnd(h, e, xc, 680)
    for i, s in enumerate(["C2, C3 y C4 van junto al TB6612FNG.",
                           "VCC = lógica 3.3 V; VM = 5 V de motores.",
                           "R9 mantiene el driver apagado al arrancar."]):
        k_texto(h, 1480, 722 + i * 13, s, 8.5, HexColor("#4a4232"))

    # 6. LEDs -----------------------------------------------------------------------
    k_seccion(h, 40, 440, 460, 780, "6. Indicadores LED")
    for i, (red, r, d, nombre) in enumerate((("LED_VERDE", "R10", "D1", "verde"),
                                             ("LED_AZUL", "R11", "D2", "azul"),
                                             ("LED_AMARILLO", "R12", "D3", "amarillo"))):
        y = 515 + i * 85
        k_etiqueta(h, e, 180, y, red, "izq")
        e.cable((180, y), (200, y))
        r1, r2 = k_res(h, e, r, "470", 200, y, vertical=False)
        e.cable(r2, (290, y))
        k_led(h, e, d, 290, y, nombre)
        e.cable((350, y), (380, y))
        k_gnd(h, e, 380, y)
    for i, s in enumerate(["Un GPIO en alto enciende su LED.",
                           "Con 3.3 V y 470 Ω el LED azul (Vf ≈ 3 V)",
                           "queda tenue; bajar R11 si se quiere más brillo."]):
        k_texto(h, 60, 735 + i * 13, s, 8.5, HexColor("#4a4232"))

    # 7. Pulsador ---------------------------------------------------------------------
    k_seccion(h, 40, 800, 460, 1040, "7. Pulsador")
    k_etiqueta(h, e, 170, 890, "BOTON", "izq")
    e.cable((170, 890), (200, 890))
    k_pulsador(h, e, 200, 890)
    e.cable((270, 890), (310, 890))
    k_gnd(h, e, 310, 890)
    for i, s in enumerate(["GPIO21 con INPUT_PULLUP:", "en reposo lee 1; al presionar, 0."]):
        k_texto(h, 60, 975 + i * 13, s, 8.5, HexColor("#4a4232"))

    # Cajetin ---------------------------------------------------------------------------
    x0, y0, x1, y1 = 1460, 790, 1880, 1040
    h.rect(x0, y0, x1 - x0, y1 - y0, fill=white, stroke=HexColor("#6f6757"), lw=1.4)
    filas = [("Proyecto", "HYDRA AI"), ("Documento", "Esquemático electrónico"), ("Versión", "V1.0"),
             ("Microcontrolador", "ESP32"), ("Aplicación", "Monitoreo inteligente de calidad del agua"),
             ("Estado", "Prototipo preliminar"), ("Fecha", "Diciembre de 2026 · Hoja 1 de 1")]
    alto = (y1 - y0) / len(filas)
    for i, (k, v) in enumerate(filas):
        y = y0 + i * alto
        if i:
            h.linea(x0, y, x1, y, HexColor("#6f6757"), 0.8)
        k_texto(h, x0 + 10, y + alto / 2 + 3.5, k, 9, HexColor("#6f6757"))
        k_texto(h, x0 + 140, y + alto / 2 + 3.5, v, 10, HexColor("#2e2a22"), "i", "Mono-Negrita")
    h.linea(x0 + 130, y0, x0 + 130, y1, HexColor("#6f6757"), 0.8)

    h.cerrar(png, dpi=144)
    return e.redes()


# ============================================================================
# 3. Netlist y lista de materiales
# ============================================================================
def exportar_csv():
    with open(SALIDA / "HYDRA_AI_netlist_V1.0.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["red", "componente", "pin", "descripcion", "valor"])
        for red, pines in REDES.items():
            for p in pines:
                ref, pin = p.split(".")
                desc, valor, _ = COMPONENTES[ref]
                w.writerow([red, ref, pin, desc, valor])
    with open(SALIDA / "HYDRA_AI_BOM_V1.0.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["componente", "descripcion", "valor o modelo", "va en la placa"])
        for ref, (desc, valor, en_placa) in COMPONENTES.items():
            w.writerow([ref, desc, valor, "si" if en_placa else "no, se conecta por bornera o cable"])


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    grupos_cab = diagrama_cableado(SALIDA / "HYDRA_AI_diagrama_cableado_V1.0.pdf",
                                   SALIDA / "HYDRA_AI_diagrama_cableado_V1.0.png")
    comparar("Diagrama de cableado", grupos_cab, set(COMPONENTES))
    grupos_esq = esquematico(SALIDA / "HYDRA_AI_esquematico_V1.0.pdf", SALIDA / "HYDRA_AI_esquematico_V1.0.png")
    refs_esq = {r for r, (_, _, en_placa) in COMPONENTES.items() if en_placa} | {"M1", "M2"}
    comparar("Esquemático", grupos_esq, refs_esq)
    exportar_csv()
    print("Listo en", SALIDA)
