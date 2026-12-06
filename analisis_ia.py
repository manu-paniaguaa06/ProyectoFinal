import json
import os
from dataclasses import dataclass
from typing import Literal

import pandas as pd
from dotenv import load_dotenv
from pydantic import BaseModel, Field

import normas as N

load_dotenv()

MODELO = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")

PRECIOS = {
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

PUNTOS_SERIE = 24      # puntos por parámetro en la serie reducida
MAX_EVENTOS = 15       # eventos fuera de norma que se envían como contexto


class Hallazgo(BaseModel):
    parametro: Literal["ph", "temperatura", "turbidez", "conductividad", "general"]
    estado: Literal["ok", "precaucion", "fuera", "sin_limite"]
    texto: str = Field(description="Qué se observó, con cifras concretas del periodo.")


class Recomendacion(BaseModel):
    prioridad: Literal["alta", "media", "baja"]
    accion: str = Field(description="Acción concreta y verificable, en imperativo.")
    motivo: str = Field(description="Por qué conviene hacerla, ligado a un dato observado.")


class Analisis(BaseModel):
    semaforo: Literal["verde", "amarillo", "rojo"]
    titulo: str = Field(description="Veredicto en una frase corta (máximo 12 palabras).")
    justificacion_semaforo: str = Field(description="Por qué ese color, citando los criterios de la CONAGUA y la norma aplicada.")
    resumen: str = Field(description="Diagnóstico general en 2 a 4 oraciones.")
    hallazgos: list[Hallazgo]
    recomendaciones: list[Recomendacion]
    pruebas_laboratorio: list[str] = Field(description="Análisis de laboratorio que hacen falta para confirmar el semáforo completo de la CONAGUA.")
    limitaciones: str = Field(description="Qué no se puede concluir con estos datos.")


@dataclass
class Resultado:
    analisis: Analisis
    modelo: str
    tokens_entrada: int
    tokens_salida: int
    costo_usd: float | None


class ErrorIA(Exception):
    """Error con un mensaje listo para mostrar en el panel."""


# ---------- Instrucciones para Claude ----------
SISTEMA = """Eres especialista en calidad del agua en México. Analizas las lecturas de un robot de monitoreo que mide cuatro parámetros fisicoquímicos: pH, temperatura, turbidez (NTU) y conductividad eléctrica (µS/cm), de la que se estiman los sólidos disueltos totales (SDT, mg/L).

Tu tarea: dar un diagnóstico claro, recomendaciones prácticas y un estatus de semáforo con base en los criterios de la Comisión Nacional del Agua (CONAGUA) y la norma del uso elegido.

Semáforo de calidad del agua de la CONAGUA (Red Nacional de Medición de Calidad del Agua):
- Verde: el agua cumple con todos los indicadores aplicables.
- Amarillo: incumple uno o más indicadores secundarios (salinidad, sólidos disueltos, conductividad, dureza, parámetros estéticos), o hay valores que cumplen pero están cerca del límite o con episodios intermitentes fuera de norma.
- Rojo: incumple uno o más indicadores ligados a la salud o a contaminación evidente, de forma sostenida o en la lectura más reciente.
- El semáforo oficial para aguas superficiales usa ocho indicadores de laboratorio (DBO5, DQO, sólidos suspendidos totales, coliformes fecales, E. coli, enterococos, porcentaje de saturación de oxígeno disuelto y toxicidad). Este robot no mide ninguno de ellos directamente, así que tu semáforo es una estimación con los parámetros disponibles y debes decirlo.
- Escala de sólidos suspendidos totales de la CONAGUA (referencia, no equivale a turbidez): hasta 25 mg/L excelente, 25 a 75 buena, 75 a 150 aceptable, 150 a 400 contaminada, más de 400 fuertemente contaminada.
- Clasificación por sólidos disueltos totales usada por la CONAGUA para acuíferos: menos de 1,000 mg/L dulce, 1,000 a 2,000 ligeramente salobre, 2,000 a 10,000 salobre, más de 10,000 salina.
- Salinidad para riego (clasificación usada por la CONAGUA): C1 menos de 250 µS/cm, C2 de 250 a 750, C3 de 750 a 2,250 (con precaución), C4 más de 2,250 (no apta).

Normas por uso:
- Uso y consumo humano: NOM-127-SSA1-2021 (pH 6.5 a 8.5, turbidez hasta 4 NTU, SDT hasta 1,000 mg/L).
- Descarga de aguas residuales: NOM-001-SEMARNAT-2021 (pH 6 a 9, temperatura hasta 35 °C).
- Riego agrícola: CE-CCA-001/89 (pH 4.5 a 9) y la clasificación de salinidad anterior.

Reglas:
- Usa solo los datos que recibes. No inventes lecturas, fechas ni cifras.
- Si algún parámetro regulado está fuera de norma en la lectura más reciente, el semáforo no puede ser verde.
- Distingue entre un problema sostenido y un pico aislado; menciona cuántas lecturas y cuánto tiempo.
- Si los datos son de demostración o el robot no reporta desde hace tiempo, dilo en el resumen.
- Un resultado favorable no garantiza que el agua sea potable: faltan pruebas microbiológicas y de metales.
- Turbidez y conductividad se calculan desde la señal del sensor; si un valor parece imposible o muy ruidoso, sugiere revisar la calibración.
- Recomendaciones: de 3 a 6, concretas y ordenadas de mayor a menor prioridad.
- Escribe en español de México, en tono claro para una persona sin formación técnica. Sin emojis. Usa punto decimal."""


def _num(v, dec=3):
    if v is None or pd.isna(v):
        return None
    return round(float(v), dec)


def _serie_reducida(df: pd.DataFrame, col: str) -> list:
    """Promedios en PUNTOS_SERIE tramos de tiempo iguales."""
    s = df[["recorded_at", col]].dropna()
    if s.empty:
        return []
    tramos = pd.cut(s["recorded_at"].astype("int64"), bins=min(PUNTOS_SERIE, len(s)), labels=False)
    g = s.groupby(tramos)
    dec = N.PARAMETROS[col]["decimales"] + 1
    return [
        {"desde": f"{t.min():%d/%m %H:%M}", "promedio": _num(v, dec)}
        for (_, t), (_, v) in zip(g["recorded_at"], g[col].mean().items())
    ]


def resumen_datos(df: pd.DataFrame, ultimo: pd.Series, perfil: dict, periodo: str,
                  eventos: list, en_linea: bool, demo: bool, hace_txt: str) -> dict:
    """Arma lo que se le envía a Claude. `df` ya trae las columnas estado_<param>."""
    parametros = {}
    for c, p in N.PARAMETROS.items():
        lim = perfil["limites"][c]
        info = {
            "nombre": p["nombre"],
            "unidad": p["unidad"],
            "limite": N.texto_limite(lim, p["unidad"]),
            "fuente_limite": lim.get("fuente", ""),
            "ultimo_valor": _num(ultimo.get(c)),
            "estado_ultimo": N.evaluar(ultimo.get(c), lim),
        }
        if not df.empty and df[c].notna().any():
            s, est = df[c].dropna(), df[f"estado_{c}"]
            evaluadas = est.isin(["ok", "precaucion", "fuera"])
            quinto = max(len(s) // 5, 1)
            info.update({
                "lecturas": int(s.size),
                "minimo": _num(s.min()), "promedio": _num(s.mean()), "maximo": _num(s.max()),
                "percentil_5": _num(s.quantile(0.05)), "percentil_95": _num(s.quantile(0.95)),
                "desviacion_estandar": _num(s.std()),
                "cambio_inicio_vs_final": _num(s.iloc[-quinto:].mean() - s.iloc[:quinto].mean()),
                "pct_dentro_de_norma": _num((est[evaluadas] != "fuera").mean() * 100, 1) if evaluadas.any() else None,
                "lecturas_fuera": int((est == "fuera").sum()),
                "lecturas_precaucion": int((est == "precaucion").sum()),
                "serie_promedios": _serie_reducida(df, c),
            })
        parametros[c] = info
    if "sdt" in ultimo:
        parametros["conductividad"]["sdt_ultimo_mg_l"] = _num(ultimo.get("sdt"), 0)
        if not df.empty:
            parametros["conductividad"]["sdt_promedio_mg_l"] = _num(df["sdt"].mean(), 0)

    return {
        "uso_del_agua": perfil["nombre"],
        "norma": perfil["norma"],
        "periodo": periodo,
        "datos_de_demostracion": demo,
        "robot": {
            "dispositivo": ultimo.get("device_id"),
            "en_linea": en_linea,
            "ultima_lectura": f"{ultimo['recorded_at']:%d/%m/%Y %H:%M}",
            "hace": hace_txt,
        },
        "lecturas_en_periodo": int(len(df)),
        "desde": f"{df['recorded_at'].min():%d/%m/%Y %H:%M}" if not df.empty else None,
        "hasta": f"{df['recorded_at'].max():%d/%m/%Y %H:%M}" if not df.empty else None,
        "parametros": parametros,
        "eventos_fuera_de_norma": [
            {
                "parametro": N.PARAMETROS[e["clave"]]["nombre"],
                "inicio": f"{e['inicio']:%d/%m %H:%M}", "fin": f"{e['fin']:%d/%m %H:%M}",
                "lecturas": e["lecturas"], "pico": e["pico_txt"], "sentido": e["sentido"],
                "limite": e["limite"],
            }
            for e in eventos[:MAX_EVENTOS]
        ],
        "total_eventos": len(eventos),
    }


# ---------- Llamada a Claude ----------
def hay_key_en_entorno() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def analizar(resumen: dict, api_key: str | None = None) -> Resultado:
    import anthropic

    key = api_key or os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise ErrorIA("Falta la API key de Anthropic. Agrégala al archivo .env como ANTHROPIC_API_KEY o escríbela en el campo.")

    client = anthropic.Anthropic(api_key=key, timeout=120.0, max_retries=2)
    contenido = (
        "Analiza estos datos del robot y regresa el diagnóstico.\n\n"
        + json.dumps(resumen, ensure_ascii=False, default=str)
    )
    try:
        resp = client.beta.messages.parse(
            model=MODELO,
            max_tokens=16000,
            system=SISTEMA,
            messages=[{"role": "user", "content": contenido}],
            output_config={"effort": "medium"},
            output_format=Analisis,
            # Si Claude rechaza la petición por un filtro de seguridad, el servidor la reintenta en otro modelo.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError:
        raise ErrorIA("La API key no es válida o fue revocada. Revisa que esté bien copiada.")
    except anthropic.PermissionDeniedError:
        raise ErrorIA("La API key no tiene permiso para usar este modelo.")
    except anthropic.NotFoundError:
        raise ErrorIA(f"El modelo «{MODELO}» no está disponible para tu cuenta.")
    except anthropic.RateLimitError:
        raise ErrorIA("Se alcanzó el límite de uso de la cuenta. Espera un minuto e inténtalo de nuevo.")
    except anthropic.BadRequestError as e:
        if "credit" in str(e).lower():
            raise ErrorIA("La cuenta de Anthropic no tiene saldo. Agrega créditos en console.anthropic.com.")
        raise ErrorIA(f"Anthropic rechazó la solicitud: {e.message}")
    except anthropic.APIStatusError as e:
        raise ErrorIA(f"El servicio de Anthropic respondió con un error ({e.status_code}). Inténtalo en unos minutos.")
    except anthropic.APIConnectionError:
        raise ErrorIA("No fue posible conectar con Anthropic. Revisa tu conexión a internet.")

    if resp.stop_reason == "refusal":
        raise ErrorIA("Claude no pudo completar este análisis. Inténtalo de nuevo.")
    if resp.stop_reason == "max_tokens" or resp.parsed_output is None:
        raise ErrorIA("La respuesta llegó incompleta. Inténtalo de nuevo.")

    u = resp.usage
    entrada = (u.input_tokens or 0) + (u.cache_read_input_tokens or 0) + (u.cache_creation_input_tokens or 0)
    precio = PRECIOS.get(resp.model) or PRECIOS.get(MODELO)
    costo = (entrada * precio[0] + u.output_tokens * precio[1]) / 1e6 if precio else None
    return Resultado(resp.parsed_output, resp.model, entrada, u.output_tokens, costo)
