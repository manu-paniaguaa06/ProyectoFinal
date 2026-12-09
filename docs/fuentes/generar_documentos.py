"""Genera los documentos de entrega de HYDRA AI.

Correr desde la raiz del repositorio (necesita Windows por las fuentes Segoe UI):

    pip install reportlab pymupdf pillow
    python docs/fuentes/generar_documentos.py

Salidas:
    docs/diagrama_conexiones.pdf y docs/diagrama_conexiones.png
    docs/booklet/HYDRA_AI_Booklet.pdf
    presentacion/HYDRA AI · Propuesta de piloto.pdf (agrega al final la filmina del equipo)

Los textos del Booklet estan en este archivo: para corregir algo, se edita aqui y se vuelve a correr.
"""

import io
import os
from pathlib import Path

import pymupdf
from PIL import Image as PILImage
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

RAIZ = Path(__file__).resolve().parents[2]
PRESENTACION = RAIZ / "presentacion" / "HYDRA AI · Propuesta de piloto.pdf"
PAGINAS_ORIGINALES = 12  # la presentacion original; la filmina del equipo va despues
REPO = "https://github.com/manu-paniaguaa06/ProyectoFinal"
REPO_CORTO = "github.com/manu-paniaguaa06/ProyectoFinal"

EQUIPO = [
    ("Jose Manuel Paniagua Amate", "A01715208"),
    ("Sebastian Villegas Olaya", "A01714719"),
    ("Valeria Rodríguez Jiménez", "A01714375"),
    ("Edwin Arturo Salgado Santana", "A00842140"),
]

# Colores de la presentacion final
TINTA = HexColor("#1d1d1f")
GRIS = HexColor("#6e6e73")
GRIS_OSCURO = HexColor("#a1a1a6")  # texto secundario sobre fondo oscuro
LINEA = HexColor("#e3e3e8")
LINEA_OSCURA = HexColor("#3a3a3c")
FONDO = HexColor("#f5f5f7")
ACENTO = HexColor("#0a84ff")  # un solo trabajo: senales del diagrama y enlaces

FUENTES = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
pdfmetrics.registerFont(TTFont("Texto", str(FUENTES / "segoeui.ttf")))
pdfmetrics.registerFont(TTFont("Texto-Semi", str(FUENTES / "seguisb.ttf")))
pdfmetrics.registerFontFamily("Texto", normal="Texto", bold="Texto-Semi",
                              italic="Texto", boldItalic="Texto-Semi")


# ----------------------------------------------------------------------------
# Utilidades de dibujo con coordenadas desde la esquina superior izquierda
# ----------------------------------------------------------------------------
class Lienzo:
    def __init__(self, c: canvas.Canvas, alto: float):
        self.c, self.alto = c, alto

    def rect(self, x, y, w, h, relleno=white, borde=LINEA, radio=10):
        c = self.c
        c.setFillColor(relleno)
        c.setStrokeColor(borde or relleno)
        c.setLineWidth(1)
        c.roundRect(x, self.alto - y - h, w, h, radio, stroke=1 if borde else 0, fill=1)

    def texto(self, x, y, s, fuente="Texto", tam=11, color=TINTA, espacio=0, derecha=False):
        c = self.c
        c.setFont(fuente, tam)
        c.setFillColor(color)
        if derecha:
            x -= pdfmetrics.stringWidth(s, fuente, tam) + espacio * len(s)
        c.drawString(x, self.alto - y, s, charSpace=espacio)

    def parrafo(self, x, y, s, ancho, fuente="Texto", tam=11, color=GRIS, interlinea=None):
        interlinea = interlinea or tam * 1.4
        for linea in simpleSplit(s, fuente, tam, ancho):
            self.texto(x, y, linea, fuente, tam, color)
            y += interlinea
        return y

    def linea(self, x1, y1, x2, y2, color=TINTA, grosor=1.5):
        c = self.c
        c.setStrokeColor(color)
        c.setLineWidth(grosor)
        c.line(x1, self.alto - y1, x2, self.alto - y2)

    def punto(self, x, y, r=4, relleno=white, borde=ACENTO):
        c = self.c
        c.setFillColor(relleno)
        c.setStrokeColor(borde)
        c.setLineWidth(2)
        c.circle(x, self.alto - y, r, stroke=1, fill=1)


# ----------------------------------------------------------------------------
# 1. Diagrama de conexiones (prototipo en protoboard)
# ----------------------------------------------------------------------------
SENSORES = [
    ("Temperatura · DS18B20", "Digital, bus OneWire. Pull-up de 4.7 kΩ de DATA a 3V3.",
     "Rojo VCC · Negro GND · Amarillo DATA", "GPIO 4"),
    ("pH · PH014 con electrodo", "Salida analógica: el voltaje sube cuando el pH baja.",
     "VCC · GND · Po (salida)", "GPIO 34"),
    ("Turbidez · módulo de 3.3 a 5 V", "Salida analógica: entre más turbia el agua, menor voltaje.",
     "GND · OUT · VCC (en ese orden)", "GPIO 35"),
    ("Conductividad · TDS Solviora", "Salida analógica de la sonda TDS.",
     "VCC · GND · A (salida)", "GPIO 33"),
]


def dibujar_diagrama(ruta_pdf: Path, ruta_png: Path):
    W, H = 960, 660
    c = canvas.Canvas(str(ruta_pdf), pagesize=(W, H))
    c.setTitle("HYDRA AI · Diagrama de conexiones")
    L = Lienzo(c, H)
    c.setFillColor(FONDO)
    c.rect(0, 0, W, H, stroke=0, fill=1)

    L.texto(48, 52, "DIAGRAMA DE CONEXIONES", "Texto-Semi", 10, GRIS, espacio=1)
    L.texto(48, 88, "Prototipo en protoboard: un ESP32 y cuatro sensores", "Texto-Semi", 26)

    # Sensores
    xs, ws, hs, sep, y0 = 48, 300, 90, 14, 124
    centros = []
    for i, (nombre, desc, pines, _) in enumerate(SENSORES):
        top = y0 + i * (hs + sep)
        L.rect(xs, top, ws, hs)
        L.texto(xs + 18, top + 27, nombre, "Texto-Semi", 14)
        L.parrafo(xs + 18, top + 47, desc, ws - 36, tam=10.5, interlinea=14)
        L.texto(xs + 18, top + 78, pines, "Texto", 10.5, TINTA)
        centros.append(top + hs / 2)

    # ESP32
    xe, we = 476, 190
    top_e, alto_e = y0, 4 * hs + 3 * sep + 64  # espacio abajo para el nombre de la tarjeta
    L.rect(xe, top_e, we, alto_e, relleno=TINTA, borde=None, radio=12)
    L.texto(xe + 20, top_e + alto_e - 40, "ESP32", "Texto-Semi", 18, white)
    L.texto(xe + 20, top_e + alto_e - 20, "Tarjeta de desarrollo · ADC de 12 bits", "Texto", 9.5, GRIS_OSCURO)

    for cy, (_, _, _, pin) in zip(centros, SENSORES):
        L.linea(xs + ws, cy, xe, cy, ACENTO, 2)
        L.punto(xe, cy)
        L.texto(xe + 16, cy + 4.5, pin, "Texto-Semi", 12, white)

    # Alimentacion
    xa, wa = 712, 200
    top_a, alto_a = y0, 2 * hs + sep
    pines_poder = [("3V3", top_a + 52), ("GND", top_a + 92), ("VIN 5 V", top_a + 132)]
    for nombre, cy in pines_poder:
        L.linea(xe + we, cy, xa, cy, GRIS, 1.5)
        L.punto(xe + we, cy, borde=GRIS)
        L.texto(xe + we - 16, cy + 4.5, nombre, "Texto-Semi", 12, white, derecha=True)
    L.rect(xa, top_a, wa, alto_a)
    L.texto(xa + 16, top_a + 27, "Alimentación", "Texto-Semi", 14)
    y = top_a + 50
    for s in ["El ESP32 se alimenta por USB (5 V).",
              "3V3 y GND del ESP32 van a los rieles del protoboard.",
              "Cada sensor: VCC al riel de su voltaje y GND al riel común."]:
        y = L.parrafo(xa + 16, y, s, wa - 32, tam=10.5, interlinea=14) + 6

    # Notas del ADC
    top_n = top_a + alto_a + sep
    L.rect(xa, top_n, wa, alto_e - alto_a - sep)
    L.texto(xa + 16, top_n + 27, "Cuidado con el ADC", "Texto-Semi", 14)
    y = top_n + 50
    for s in ["GPIO 33, 34 y 35 son del ADC1: siguen leyendo con el WiFi encendido (el ADC2 no).",
              "GPIO 34 y 35 son solo de entrada.",
              "El ADC acepta hasta 3.3 V: si un sensor va a 5 V, su salida necesita un divisor de voltaje."]:
        y = L.parrafo(xa + 16, y, s, wa - 32, tam=10.5, interlinea=14) + 6

    L.texto(48, 630, "Pines tomados de robot_4_sensores_supabase.ino. Cada lectura es el promedio de 20 "
                     "muestras del ADC.", "Texto", 10, GRIS)
    c.showPage()
    c.save()

    doc = pymupdf.open(ruta_pdf)
    doc[0].get_pixmap(dpi=200).save(ruta_png)
    doc.close()


# ----------------------------------------------------------------------------
# 2. Filmina de identificacion del equipo (va al final de la presentacion)
# ----------------------------------------------------------------------------
def filmina_equipo() -> bytes:
    W, H = 960, 540
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(W, H))
    L = Lienzo(c, H)
    c.setFillColor(TINTA)
    c.rect(0, 0, W, H, stroke=0, fill=1)

    L.texto(72, 92, "EQUIPO", "Texto-Semi", 12, GRIS_OSCURO, espacio=1.5)
    L.texto(72, 150, "HYDRA AI", "Texto-Semi", 46, white)
    L.texto(72, 184, "Monitoreo de calidad del agua en tiempo real, comparado contra la norma mexicana",
            "Texto", 16, GRIS_OSCURO)

    for i, (nombre, matricula) in enumerate(EQUIPO):
        x = 72 + (i % 2) * 430
        y = 262 + (i // 2) * 74
        L.texto(x, y, nombre, "Texto-Semi", 20, white)
        L.texto(x, y + 26, matricula, "Texto", 15, GRIS_OSCURO)

    L.linea(72, 420, 888, 420, LINEA_OSCURA, 1)
    L.texto(72, 458, "Tecnológico de Monterrey", "Texto-Semi", 16, white)
    L.texto(72, 482, "Proyecto final · Diciembre de 2026", "Texto", 13, GRIS_OSCURO)
    L.texto(502, 458, "Repositorio con el Booklet", "Texto", 13, GRIS_OSCURO)
    L.texto(502, 482, REPO_CORTO, "Texto-Semi", 16, white)
    ancho = pdfmetrics.stringWidth(REPO_CORTO, "Texto-Semi", 16)
    c.linkURL(REPO, (502, H - 488, 502 + ancho, H - 466), relative=0)
    c.showPage()
    c.save()
    return buf.getvalue()


def actualizar_presentacion():
    original = pymupdf.open(PRESENTACION)
    if len(original) < PAGINAS_ORIGINALES:
        raise SystemExit(f"La presentacion tiene {len(original)} paginas; se esperaban {PAGINAS_ORIGINALES}.")
    salida = pymupdf.open()
    salida.insert_pdf(original, from_page=0, to_page=PAGINAS_ORIGINALES - 1)
    salida.insert_pdf(pymupdf.open("pdf", filmina_equipo()))
    salida.set_metadata({**original.metadata, "title": "HYDRA AI · Presentación final"})
    original.close()
    temporal = PRESENTACION.with_suffix(".tmp.pdf")
    salida.save(temporal, garbage=3, deflate=True)
    salida.close()
    temporal.replace(PRESENTACION)


# ----------------------------------------------------------------------------
# 3. Booklet
# ----------------------------------------------------------------------------
E = {
    "etiqueta": ParagraphStyle("etiqueta", fontName="Texto-Semi", fontSize=8.5, leading=12,
                               textColor=GRIS),
    "titulo": ParagraphStyle("titulo", fontName="Texto-Semi", fontSize=32, leading=36,
                             textColor=TINTA, spaceBefore=6, spaceAfter=6),
    "subtitulo": ParagraphStyle("subtitulo", fontName="Texto", fontSize=13, leading=18,
                                textColor=GRIS, spaceAfter=14),
    "h1": ParagraphStyle("h1", fontName="Texto-Semi", fontSize=15, leading=20, textColor=TINTA,
                         spaceBefore=16, spaceAfter=6, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="Texto-Semi", fontSize=11, leading=15, textColor=TINTA,
                         spaceBefore=8, spaceAfter=3, keepWithNext=1),
    "cuerpo": ParagraphStyle("cuerpo", fontName="Texto", fontSize=10, leading=14.5, textColor=TINTA,
                             spaceAfter=6, alignment=TA_LEFT),
    "celda": ParagraphStyle("celda", fontName="Texto", fontSize=9, leading=12, textColor=TINTA),
    "celda_titulo": ParagraphStyle("celda_titulo", fontName="Texto-Semi", fontSize=8.5, leading=11,
                                   textColor=GRIS),
    "pie": ParagraphStyle("pie", fontName="Texto", fontSize=8.5, leading=12, textColor=GRIS,
                          spaceBefore=4, spaceAfter=10),
    "referencia": ParagraphStyle("referencia", fontName="Texto", fontSize=9, leading=13,
                                 textColor=TINTA, spaceAfter=5, leftIndent=12, firstLineIndent=-12),
}
ANCHO_UTIL = letter[0] - 2 * 60


def P(texto, estilo="cuerpo"):
    return Paragraph(texto, E[estilo])


def enlace(url, texto=None):
    return f'<a href="{url}" color="#0a84ff">{texto or url}</a>'


def lista(items):
    return ListFlowable([ListItem(P(t), leftIndent=14, value="•") for t in items],
                        bulletType="bullet", start="•", leftIndent=14, bulletFontName="Texto",
                        bulletColor=GRIS, spaceAfter=6)


def tabla(filas, anchos):
    datos = [[P(c, "celda_titulo") for c in filas[0]]] + [[P(c, "celda") for c in f] for f in filas[1:]]
    t = Table(datos, colWidths=anchos, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, TINTA),
        ("LINEBELOW", (0, 1), (-1, -1), 0.5, LINEA),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return t


def figura(fuente, pie, ancho=ANCHO_UTIL, recorte_alto=None, recorte_arriba=0.0):
    """fuente: ruta o bytes PNG. Se conserva la franja vertical entre recorte_arriba y recorte_alto
    (fracciones de la altura de la imagen)."""
    img = PILImage.open(io.BytesIO(fuente) if isinstance(fuente, bytes) else fuente)
    if recorte_alto or recorte_arriba:
        img = img.crop((0, int(img.height * recorte_arriba), img.width,
                        int(img.height * (recorte_alto or 1.0))))
    if img.width > 2000:
        img = img.resize((2000, int(img.height * 2000 / img.width)), PILImage.LANCZOS)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "PNG", optimize=True)
    buf.seek(0)
    alto = ancho * img.height / img.width
    imagen = Image(buf, width=ancho, height=alto, hAlign="LEFT")
    return KeepTogether([Spacer(1, 4), imagen, P(pie, "pie")])


def pie_de_pagina(c, doc):
    c.saveState()
    c.setStrokeColor(LINEA)
    c.setLineWidth(0.5)
    c.line(60, 46, letter[0] - 60, 46)
    c.setFont("Texto", 8.5)
    c.setFillColor(GRIS)
    c.drawString(60, 32, "HYDRA AI · Booklet del proyecto")
    c.drawRightString(letter[0] - 60, 32, str(doc.page))
    c.restoreState()


def booklet(ruta: Path, diagrama_png: Path):
    pres = pymupdf.open(PRESENTACION)
    arquitectura = pres[8].get_pixmap(dpi=160).tobytes("png")
    pres.close()
    img = RAIZ / "imagenes"

    h = []
    h.append(P("TECNOLÓGICO DE MONTERREY · PROYECTO FINAL · DICIEMBRE DE 2026", "etiqueta"))
    h.append(P("HYDRA AI", "titulo"))
    h.append(P("Monitoreo de calidad del agua en tiempo real, comparado contra la norma mexicana",
               "subtitulo"))
    h.append(tabla([["INTEGRANTE", "MATRÍCULA"]] + [list(m) for m in EQUIPO], [300, 192]))
    h.append(Spacer(1, 10))
    h.append(P(f"<b>Repositorio del proyecto:</b> {enlace(REPO)}. Ahí están los programas, el diagrama "
               "de conexiones, la presentación final, el video del prototipo y este Booklet."))

    h.append(P("Resumen", "h1"))
    h.append(P("HYDRA AI es un prototipo de monitoreo de calidad del agua. Un ESP32 con cuatro sensores "
               "mide pH, temperatura, turbidez y conductividad cada 60 segundos y manda la lectura por "
               "WiFi a una función en Supabase, que valida la clave del dispositivo y la guarda en una "
               "base de datos PostgreSQL. Un panel web hecho en Streamlit compara cada lectura contra la "
               "norma mexicana que corresponde al uso del agua (consumo humano, descarga de aguas "
               "residuales o riego agrícola) y la marca como dentro de norma, precaución o fuera de norma. "
               "Con un botón, el panel pide a Claude, el modelo de IA de Anthropic, un diagnóstico del "
               "periodo con recomendaciones. El sistema es una alerta temprana: no sustituye el análisis "
               "de un laboratorio acreditado."))

    h.append(P("1. Problema", "h1"))
    h.append(P("Hoy la calidad del agua se suele revisar cuando alguien se queja. Eso deja tres huecos:"))
    h.append(lista([
        "<b>El agua puede verse limpia y no estarlo.</b> El pH y las sales disueltas no se ven a simple vista.",
        "<b>Medir a mano es esporádico.</b> Entre una muestra y la siguiente pasan días o semanas sin datos.",
        "<b>Los datos sueltos no muestran tendencias.</b> Con lecturas aisladas no se sabe si el agua "
        "mejora, empeora o tuvo un pico.",
    ]))

    h.append(P("2. Objetivo", "h1"))
    h.append(P("Construir un sistema que mida de forma continua cuatro parámetros fisicoquímicos del agua, "
               "los guarde en la nube y los compare en automático contra la norma mexicana que aplica. "
               "Objetivos específicos:"))
    h.append(lista([
        "Leer pH, temperatura, turbidez y conductividad con un ESP32 y mandar cada lectura a la nube cada 60 segundos.",
        "Guardar cada lectura con su dispositivo, fecha y hora, aceptando solo dispositivos con clave válida.",
        "Mostrar en un panel web el estado de cada parámetro contra la norma elegida, con tendencias, "
        "historial y alertas.",
        "Generar con IA un diagnóstico del periodo con recomendaciones y las pruebas de laboratorio que "
        "hacen falta para confirmarlo.",
    ]))

    h.append(P("3. Arquitectura", "h1"))
    h.append(P("Cada lectura va del sensor al panel sin que nadie la capture: el robot mide y manda, la "
               "nube valida la clave del dispositivo y guarda, y el panel consulta, evalúa contra la norma "
               "y muestra."))
    h.append(figura(arquitectura, "Figura 1. Recorrido de una lectura, tomado de la presentación final.",
                    recorte_arriba=0.34))

    h.append(P("4. Hardware", "h1"))
    h.append(P("El prototipo está armado en protoboard. Los sensores analógicos van a pines del ADC1 del "
               "ESP32, que sigue funcionando con el WiFi encendido."))
    h.append(tabla([
        ["COMPONENTE", "QUÉ HACE", "PIN"],
        ["ESP32 NodeMCU (ESP32-WROOM-32), WiFi y Bluetooth 4.2", "Lee los sensores, se conecta por WiFi y manda las lecturas.", "—"],
        ["Sensor de temperatura DS18B20 impermeable, cable de 1 m", "Temperatura en °C por el bus digital OneWire.", "GPIO 4"],
        ["Sensor de pH PH014 genérico, con electrodo", "Voltaje que el firmware convierte a pH.", "GPIO 34"],
        ["Sensor de turbidez de 3.3 a 5 V, 40 mA", "Lectura del ADC que el panel convierte a NTU.", "GPIO 35"],
        ["Sensor de conductividad TDS Solviora", "Voltaje que el panel convierte a µS/cm y a sólidos disueltos.", "GPIO 33"],
        ["Protoboard y cables", "Montaje del prototipo.", "—"],
    ], [180, 252, 60]))
    h.append(figura(diagrama_png, "Figura 2. Diagrama de conexiones del prototipo en protoboard. También "
                                  "está en el repositorio como docs/diagrama_conexiones.pdf."))

    h.append(P("Diseño V1.0 para PCB", "h2"))
    h.append(P("Para la siguiente etapa se diseñó una placa sobre dos placas perforadas unidas, con el ESP32 al "
               "centro. Agrega el controlador TB6612FNG con dos motores de 3 a 6 V para que el robot se mueva, "
               "tres LEDs de estado (funcionamiento, WiFi y base de datos), un pulsador y un DHT11 opcional para "
               "la temperatura y humedad del ambiente. Cada entrada analógica lleva un divisor de 10 kΩ y 15 kΩ "
               "con un capacitor de 100 nF, para que una señal de 5 V llegue como 3.0 V al ESP32. La lógica, los "
               "motores y los 3.3 V van por líneas separadas y solo comparten la tierra."))
    h.append(P("Los dos diagramas salen de una sola lista de conexiones (docs/pcb/HYDRA_AI_netlist_V1.0.csv) y "
               "un script comprueba que los dos dibujos produzcan exactamente esas conexiones. Este diseño todavía "
               "no está armado: el prototipo que funciona hoy es el de la Figura 2. Al pasar a esta placa, la "
               "turbidez cambia de GPIO 35 a GPIO 32 y el firmware tiene que compensar los divisores."))
    pcb = RAIZ / "docs" / "pcb"
    h.append(figura(pcb / "HYDRA_AI_diagrama_cableado_V1.0.png",
                    "Figura 3. Diagrama de cableado del diseño V1.0. En alta resolución en "
                    "docs/pcb/HYDRA_AI_diagrama_cableado_V1.0.pdf."))
    h.append(figura(pcb / "HYDRA_AI_esquematico_V1.0.png",
                    "Figura 4. Esquemático electrónico del diseño V1.0, con las mismas conexiones. En alta "
                    "resolución en docs/pcb/HYDRA_AI_esquematico_V1.0.pdf."))

    h.append(KeepTogether([P("Calibración y conversiones", "h2"), lista([
        "<b>pH.</b> Calibración en dos puntos con soluciones de pH 7 y pH 4, que dieron 1.551 V y 1.960 V. "
        "El pH se calcula con la recta entre esos dos puntos: pH = 7 + (4 − 7) · (V − 1.551) / (1.960 − 1.551).",
        "<b>Turbidez.</b> Recta entre dos referencias del ADC: 2900 para agua clara (0 NTU) y 1500 para "
        "1000 NTU. Los valores negativos se toman como cero.",
        "<b>Conductividad.</b> Curva de los sensores tipo Gravity TDS, EC = 133.42·V³ − 255.86·V² + 857.39·V, con "
        "compensación de temperatura a 25 °C (2 % por °C). Los sólidos disueltos totales se estiman como "
        "SDT = 0.5 · EC.",
        "<b>Ruido.</b> Cada lectura analógica es el promedio de 20 muestras tomadas cada 20 ms.",
    ])]))

    h.append(P("5. Software", "h1"))
    h.append(P("Firmware del robot", "h2"))
    h.append(P("<b>robot_4_sensores_supabase.ino</b>, para Arduino IDE con las librerías OneWire y "
               "DallasTemperature. Cada 60 segundos mide los cuatro sensores y manda un JSON por HTTPS a la "
               "función de Supabase, con la clave del dispositivo en el encabezado x-device-key. Si la "
               "temperatura no es válida no manda nada; si el pH sale de 0 a 14 lo manda vacío. Si se pierde "
               "el WiFi, reintenta la conexión cada 10 segundos."))
    h.append(P("Nube", "h2"))
    h.append(P("Una función de Supabase recibe la lectura, valida la clave del dispositivo y la guarda en la "
               "tabla sensor_readings de PostgreSQL, con los campos device_id, temperature_c, ph, "
               "turbidity_adc, tds_voltage y recorded_at."))
    h.append(P("Panel web", "h2"))
    h.append(P("Hecho en Python con Streamlit y Plotly. Se elige el robot, el uso del agua y el periodo "
               "(última hora, 24 horas, 7 días o 30 días), y se actualiza solo cada 30 segundos. Muestra una "
               "tarjeta por parámetro con su estado y cuatro pestañas: Tendencias, Historial (con descarga "
               "en CSV), Alertas (cada evento fuera de norma con hora y duración) y Guía. Funciona en el "
               "celular y tiene un modo de datos de demostración para usarlo sin el robot conectado."))
    h.append(tabla([
        ["ARCHIVO", "QUÉ CONTIENE"],
        ["Dashboard.py", "La página del panel."],
        ["datos.py", "Conexión a Supabase, conversión de las lecturas y datos de demostración."],
        ["normas.py", "Límites de cada norma, calibración de los sensores y evaluación de cada lectura."],
        ["analisis_ia.py", "El análisis con Claude."],
        ["estilo.py", "Colores y estilos del panel."],
    ], [130, 362]))

    h.append(P("Evaluación contra la norma", "h2"))
    h.append(P("El mismo dato se juzga distinto según el uso del agua. Cada lectura queda como dentro de "
               "norma, precaución (en el 10 % del rango más cercano al límite) o fuera de norma; los "
               "parámetros que una norma no regula se muestran como sin límite."))
    h.append(tabla([
        ["USO DEL AGUA", "NORMA", "LÍMITES QUE APLICA EL PANEL"],
        ["Uso y consumo humano", "NOM-127-SSA1-2021",
         "pH de 6.5 a 8.5; turbidez hasta 4 NTU; SDT hasta 1000 mg/L"],
        ["Descarga de aguas residuales", "NOM-001-SEMARNAT-2021",
         "pH de 6 a 9; temperatura hasta 35 °C (promedio mensual)"],
        ["Riego agrícola", "CE-CCA-001/89 y clasificación de salinidad de la CONAGUA",
         "pH de 4.5 a 9; conductividad hasta 2250 µS/cm, con precaución desde 750 µS/cm"],
    ], [130, 150, 212]))

    h.append(P("Análisis con IA", "h2"))
    h.append(P("Con un botón, el panel manda a Claude un resumen del periodo: la última lectura, una serie "
               "reducida de 24 puntos por parámetro y hasta 15 eventos fuera de norma. La respuesta llega "
               "con estructura fija: semáforo verde, amarillo o rojo con su justificación según los "
               "criterios de la CONAGUA, hallazgos por parámetro, de 3 a 6 recomendaciones por prioridad y "
               "las pruebas de laboratorio que hacen falta para confirmar el diagnóstico."))

    h.append(P("6. Resultados", "h1"))
    h.append(P("La cadena completa funciona: el robot lee los cuatro sensores, cada lectura llega a la nube, "
               "el panel la evalúa contra la norma y el análisis con IA genera su diagnóstico."))
    h.append(figura(img / "01_panel_datos_reales_claro.png",
                    "Figura 5. Panel con la última lectura real del robot esp32_001, del 2 de diciembre de 2026, "
                    "evaluada para consumo humano. La turbidez sale fuera de norma; la calibración de ese "
                    "sensor sigue en desarrollo.", recorte_alto=0.72))
    h.append(figura(img / "04_tendencias.png",
                    "Figura 6. Pestaña Tendencias con datos de demostración: cumplimiento del periodo y "
                    "gráfica de cada parámetro con la franja del rango permitido.", ancho=340, recorte_alto=0.5))
    h.append(figura(img / "06_alertas.png",
                    "Figura 7. Pestaña Alertas con datos de demostración: cada evento fuera de norma con su "
                    "horario, duración y valor más alto.", ancho=400))
    h.append(figura(img / "08_analisis_ia.png",
                    "Figura 8. Análisis con IA sobre datos de demostración: semáforo, hallazgos por parámetro "
                    "y recomendaciones.", ancho=400, recorte_alto=0.45))

    h.append(P("7. Alcances y trabajo futuro", "h1"))
    h.append(P("HYDRA AI avisa a tiempo y dice qué analizar, pero no confirma la potabilidad. El semáforo "
               "oficial de la CONAGUA usa indicadores de laboratorio que un sensor en campo no mide, como "
               "DBO5, DQO, sólidos suspendidos, coliformes fecales y E. coli. Lo que sigue:"))
    h.append(lista([
        "Calibración final de los sensores de pH y turbidez, en sitio.",
        "Armar la placa del diseño V1.0 y actualizar el firmware: turbidez en GPIO 32, compensación de los "
        "divisores y control de motores, LEDs y pulsador.",
        "Navegación del robot con dos motores, para medir en distintos puntos del cuerpo de agua.",
        "Alertas al celular cuando una lectura sale de norma.",
        "Acciones correctivas propuestas por la IA que solo se ejecuten si el usuario las autoriza desde el panel.",
        "Validar el certificado TLS en el firmware y sacar las credenciales de WiFi y del dispositivo del "
        "código fuente.",
    ]))

    h.append(P("8. Conclusiones", "h1"))
    h.append(P("El prototipo demuestra la cadena completa sin captura manual: el robot mide, la nube guarda "
               "y el panel evalúa cada lectura contra la norma. Elegir la norma correcta es parte del "
               "diagnóstico, porque el mismo dato cumple para un uso y no para otro. La tarea pendiente más "
               "importante es la calibración en sitio de los sensores de pH y turbidez; mientras tanto, el "
               "sistema sirve como alerta temprana que indica cuándo y qué mandar a un laboratorio."))

    h.append(P("9. Cómo replicarlo", "h1"))
    h.append(lista([
        "Armar el circuito de la Figura 2 y cargar robot_4_sensores_supabase.ino con Arduino IDE, poniendo "
        "la red WiFi, la URL de la función y la clave del dispositivo.",
        "Crear en Supabase la tabla sensor_readings y la función que valida la clave del dispositivo.",
        "Instalar las dependencias del panel (requirements.txt), copiar .env.example como .env con los datos "
        "de Supabase y la clave de Anthropic, y correr streamlit run Dashboard.py.",
        f"Los pasos completos están en el README del repositorio: {enlace(REPO, REPO_CORTO)}.",
    ]))

    h.append(P("Referencias", "h1"))
    for r in [
        "Secretaría de Salud. NOM-127-SSA1-2021, Agua para uso y consumo humano. Límites permisibles de la "
        "calidad del agua. Diario Oficial de la Federación, 2 de mayo de 2022.",
        "SEMARNAT. NOM-001-SEMARNAT-2021, Que establece los límites permisibles de contaminantes en las "
        "descargas de aguas residuales en cuerpos receptores propiedad de la nación. Diario Oficial de la "
        "Federación, 11 de marzo de 2022.",
        "SEDUE. Criterios Ecológicos de Calidad del Agua CE-CCA-001/89. Diario Oficial de la Federación, "
        "13 de diciembre de 1989.",
        "Espressif Systems. ESP32 Series Datasheet. "
        + enlace("https://www.espressif.com/sites/default/files/documentation/esp32_datasheet_en.pdf"),
        "Analog Devices. DS18B20 Programmable Resolution 1-Wire Digital Thermometer. "
        + enlace("https://www.analog.com/media/en/technical-documentation/data-sheets/DS18B20.pdf"),
        "DFRobot. Gravity: Analog TDS Sensor/Meter for Arduino (SEN0244). "
        + enlace("https://wiki.dfrobot.com/Gravity__Analog_TDS_Sensor___Meter_For_Arduino_SKU__SEN0244"),
        "Supabase. Documentación. " + enlace("https://supabase.com/docs"),
        "Streamlit. Documentación. " + enlace("https://docs.streamlit.io"),
        "Anthropic. Documentación de la API de Claude. " + enlace("https://docs.claude.com"),
    ]:
        h.append(P(r, "referencia"))

    doc = SimpleDocTemplate(str(ruta), pagesize=letter, leftMargin=60, rightMargin=60, topMargin=56,
                            bottomMargin=64, title="HYDRA AI · Booklet del proyecto",
                            author=", ".join(n for n, _ in EQUIPO),
                            subject="Monitoreo de calidad del agua en tiempo real")
    doc.build(h, onFirstPage=pie_de_pagina, onLaterPages=pie_de_pagina)


if __name__ == "__main__":
    docs = RAIZ / "docs"
    (docs / "booklet").mkdir(parents=True, exist_ok=True)
    pdf_diag, png_diag = docs / "diagrama_conexiones.pdf", docs / "diagrama_conexiones.png"
    dibujar_diagrama(pdf_diag, png_diag)
    actualizar_presentacion()
    booklet(docs / "booklet" / "HYDRA_AI_Booklet.pdf", png_diag)
    print("Listo:", pdf_diag.name, png_diag.name, "HYDRA_AI_Booklet.pdf", PRESENTACION.name)
