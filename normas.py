
# ---------- Calibración de sensores ----------
TURB_ADC_CLARA = 2900
TURB_ADC_REF = 1500
TURB_NTU_REF = 1000.0

# Conductividad / SDT (sensor tipo Gravity TDS, entrada en volts).
# SDT (mg/L) = conductividad (µS/cm) * FACTOR_SDT
FACTOR_SDT = 0.5
COEF_TEMP = 0.02  # compensación de temperatura a 25 °C (2 % por °C)

# Si la última lectura es más vieja que esto, se avisa que el equipo no reporta.
MINUTOS_SIN_DATOS = 10


# ---------- Parámetros que mide el dispositivo ----------
PARAMETROS = {
    "ph": {
        "nombre": "pH",
        "unidad": "",
        "decimales": 2,
        "escala": (4, 11),  # tramo de la escala que se dibuja en la barra de las tarjetas
        "que_es": (
            "Indica qué tan ácida (menor a 7) o alcalina (mayor a 7) es el agua. "
            "Valores extremos pueden corroer tuberías, irritar la piel o afectar a la vida acuática."
        ),
    },
    "temperatura": {
        "nombre": "Temperatura",
        "unidad": "°C",
        "decimales": 1,
        "que_es": (
            "Afecta el oxígeno disuelto y la velocidad de reacciones químicas y biológicas. "
            "El agua caliente retiene menos oxígeno."
        ),
    },
    "turbidez": {
        "nombre": "Turbidez",
        "unidad": "NTU",
        "decimales": 1,
        "que_es": (
            "Mide qué tan turbia está el agua por partículas suspendidas (tierra, materia orgánica, microorganismos). "
            "Agua turbia puede proteger a bacterias de la desinfección."
        ),
    },
    "conductividad": {
        "nombre": "Conductividad",
        "unidad": "µS/cm",
        "decimales": 0,
        "que_es": (
            "Refleja la cantidad de sales y minerales disueltos. Valores altos indican salinidad o "
            "contaminación por descargas. De ella se estiman los sólidos disueltos totales (SDT)."
        ),
    },
}


# ---------- Perfiles de uso y sus límites ----------
PERFILES = {
    "consumo": {
        "nombre": "Uso y consumo humano",
        "norma": "NOM-127-SSA1-2021",
        "descripcion": "Agua para beber, preparar alimentos e higiene personal.",
        "limites": {
            "ph": {"min": 6.5, "max": 8.5, "fuente": "NOM-127-SSA1-2021"},
            "turbidez": {"max": 4.0, "fuente": "NOM-127-SSA1-2021"},
            "conductividad": {
                "max": 1000 / FACTOR_SDT,
                "fuente": "NOM-127-SSA1-2021 (SDT ≤ 1000 mg/L)",
            },
            "temperatura": {"fuente": "No regulado por la NOM-127"},
        },
    },
    "descarga": {
        "nombre": "Descarga de aguas residuales",
        "norma": "NOM-001-SEMARNAT-2021",
        "descripcion": "Agua que se vierte a ríos, lagos u otros cuerpos de agua nacionales.",
        "limites": {
            "ph": {"min": 6.0, "max": 9.0, "fuente": "NOM-001-SEMARNAT-2021"},
            "temperatura": {"max": 35.0, "fuente": "NOM-001-SEMARNAT-2021 (promedio mensual)"},
            "turbidez": {"fuente": "No regulado por la NOM-001"},
            "conductividad": {"fuente": "No regulado por la NOM-001"},
        },
    },
    "riego": {
        "nombre": "Riego agrícola",
        "norma": "CE-CCA-001/89 y clasificación de salinidad usada por CONAGUA",
        "descripcion": "Agua para regar cultivos.",
        "limites": {
            "ph": {"min": 4.5, "max": 9.0, "fuente": "CE-CCA-001/89"},
            "conductividad": {
                "max": 2250.0,
                "alerta_max": 750.0,
                "fuente": "Salinidad C1–C2 apta, C3 con precaución, C4 no apta",
            },
            "temperatura": {"fuente": "Sin límite para riego"},
            "turbidez": {"fuente": "Sin límite para riego"},
        },
    },
}


# ---------- Estados (semáforo) ----------
# Cada estado lleva ícono + texto, nunca sólo color.
ESTADOS = {
    "ok": {"texto": "Dentro de norma", "icono": ":material/check_circle:", "color": "green", "orden": 0,
           "hex": "#248A3D", "fondo": "#E7F6EB", "vivo": "#34C759"},
    "precaucion": {"texto": "Precaución", "icono": ":material/warning:", "color": "orange", "orden": 1,
                   "hex": "#C93400", "fondo": "#FFF1DF", "vivo": "#FF9500"},
    "fuera": {"texto": "Fuera de norma", "icono": ":material/cancel:", "color": "red", "orden": 2,
              "hex": "#D70015", "fondo": "#FFEBEA", "vivo": "#FF3B30"},
    "info": {"texto": "Sin límite", "icono": ":material/info:", "color": "gray", "orden": -1,
             "hex": "#6E6E73", "fondo": "#F0F0F3", "vivo": "#8E8E93"},
    "sin_dato": {"texto": "Sin dato", "icono": ":material/remove:", "color": "gray", "orden": -2,
                 "hex": "#6E6E73", "fondo": "#F2F2F5", "vivo": "#AEAEB2"},
}

# Colores para gráficas (paleta validada, ver skill de visualización)
COLOR_SERIE = "#007AFF"
COLOR_OK = "#34C759"
COLOR_CRITICO = "#FF3B30"
COLOR_TINTA_SUAVE = "#86868B"


def zonas(limite: dict) -> tuple:
    """Regresa (min, alerta_min, alerta_max, max); None donde la norma no pone límite."""
    lo, hi = limite.get("min"), limite.get("max")
    if lo is None and hi is None:
        return None, None, None, None
    margen = 0.1 * ((hi - lo) if lo is not None and hi is not None else abs(hi if hi is not None else lo))
    alerta_lo = limite.get("alerta_min", lo + margen if lo is not None else None)
    alerta_hi = limite.get("alerta_max", hi - margen if hi is not None else None)
    return lo, alerta_lo, alerta_hi, hi


def evaluar(valor, limite: dict) -> str:
    """Regresa la llave del estado ('ok', 'precaucion', 'fuera', 'info', 'sin_dato')."""
    if valor is None or valor != valor:  # None o NaN
        return "sin_dato"
    lo, alerta_lo, alerta_hi, hi = zonas(limite)
    if lo is None and hi is None:
        return "info"
    if (lo is not None and valor < lo) or (hi is not None and valor > hi):
        return "fuera"
    if (alerta_lo is not None and valor < alerta_lo) or (alerta_hi is not None and valor > alerta_hi):
        return "precaucion"
    return "ok"


def texto_limite(limite: dict, unidad: str) -> str:
    """Describe el rango permitido en lenguaje simple."""
    lo, hi = limite.get("min"), limite.get("max")
    u = f" {unidad}" if unidad else ""
    if lo is not None and hi is not None:
        return f"Permitido: {lo:g} a {hi:g}{u}"
    if hi is not None:
        return f"Permitido: hasta {hi:g}{u}"
    if lo is not None:
        return f"Permitido: desde {lo:g}{u}"
    return "Sin límite en esta norma"
