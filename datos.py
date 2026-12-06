import os
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import normas as N

load_dotenv()

ZONA = "America/Mexico_City"
TABLA = "sensor_readings"
PAGINA = 1000 


@st.cache_resource
def get_client():
    from supabase import create_client

    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY")
    if not url or not key:
        raise RuntimeError("Faltan SUPABASE_URL / SUPABASE_KEY en el archivo .env")
    return create_client(url, key)


# ---------- Conversiones ----------
def turbidez_ntu(adc: pd.Series) -> pd.Series:
    pendiente = N.TURB_NTU_REF / (N.TURB_ADC_REF - N.TURB_ADC_CLARA)
    return ((adc - N.TURB_ADC_CLARA) * pendiente).clip(lower=0)


def conductividad_us(voltaje: pd.Series, temperatura: pd.Series) -> pd.Series:
    """Curva del sensor Gravity TDS con compensación de temperatura a 25 °C."""
    temp = temperatura.fillna(25.0)
    v = voltaje / (1 + N.COEF_TEMP * (temp - 25.0))
    return (133.42 * v**3 - 255.86 * v**2 + 857.39 * v).clip(lower=0)


def procesar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["recorded_at"] = pd.to_datetime(df["recorded_at"], format="ISO8601", utc=True).dt.tz_convert(ZONA)
    df["temperatura"] = pd.to_numeric(df["temperature_c"], errors="coerce")
    df["ph"] = pd.to_numeric(df["ph"], errors="coerce")
    df["turbidez"] = turbidez_ntu(pd.to_numeric(df["turbidity_adc"], errors="coerce"))
    df["conductividad"] = conductividad_us(pd.to_numeric(df["tds_voltage"], errors="coerce"), df["temperatura"])
    df["sdt"] = df["conductividad"] * N.FACTOR_SDT
    return df.sort_values("recorded_at").reset_index(drop=True)


# ---------- Supabase ----------
@st.cache_data(ttl=30, show_spinner="Cargando lecturas…")
def cargar_supabase(horas: int, dispositivo: str | None) -> pd.DataFrame:
    desde = (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat()
    filas, inicio = [], 0
    while True:
        q = get_client().table(TABLA).select("*").gte("recorded_at", desde)
        if dispositivo:
            q = q.eq("device_id", dispositivo)
        res = q.order("recorded_at", desc=True).range(inicio, inicio + PAGINA - 1).execute()
        filas.extend(res.data)
        if len(res.data) < PAGINA or len(filas) >= 50_000:
            break
        inicio += PAGINA
    df = pd.DataFrame(filas)
    return procesar(df) if not df.empty else df


@st.cache_data(ttl=300, show_spinner="Conectando con la base de datos…")
def listar_dispositivos_supabase() -> list[str]:
    res = get_client().table(TABLA).select("device_id").order("recorded_at", desc=True).limit(1000).execute()
    return sorted({r["device_id"] for r in res.data if r.get("device_id")})


@st.cache_data(ttl=30)
def ultima_lectura_supabase(dispositivo: str | None) -> pd.DataFrame:
    """La lectura más reciente sin importar el periodo elegido."""
    q = get_client().table(TABLA).select("*")
    if dispositivo:
        q = q.eq("device_id", dispositivo)
    res = q.order("recorded_at", desc=True).limit(2).execute()
    df = pd.DataFrame(res.data)
    return procesar(df) if not df.empty else df


# ---------- Datos de demostración ----------
def datos_demo(horas: int) -> pd.DataFrame:
    """Lecturas simuladas cada minuto para probar la interfaz sin conexión."""
    fin = pd.Timestamp.now(tz="UTC").floor("min")
    t = pd.date_range(end=fin, periods=min(horas * 60, 20_000), freq="min")
    rng = np.random.default_rng(7)
    x = np.arange(len(t))
    ciclo = np.sin(2 * np.pi * x / (24 * 60))
    df = pd.DataFrame(
        {
            "recorded_at": t.astype(str),
            "device_id": "demo-01",
            "temperature_c": 22 + 3 * ciclo + rng.normal(0, 0.3, len(t)),
            "ph": 7.4 + 0.5 * ciclo + rng.normal(0, 0.08, len(t)),
            "turbidity_adc": N.TURB_ADC_CLARA - 2 - np.abs(ciclo) + rng.normal(0, 0.4, len(t)),
            "tds_voltage": 0.55 + 0.1 * ciclo + rng.normal(0, 0.02, len(t)),
        }
    )
    for centro in (len(t) // 3, 2 * len(t) // 3):
        sl = slice(max(centro - 15, 0), centro + 15)
        df.loc[df.index[sl], "turbidity_adc"] -= 12
        df.loc[df.index[sl], "ph"] += 1.2
    return procesar(df)
