"""
Ejecutar con:  streamlit run Dashboard.py
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analisis_ia as A
import datos as D
import estilo as E
import normas as N

st.set_page_config(
    page_title="Calidad del agua",
    page_icon=":material/water_drop:",
    layout="wide",
    initial_sidebar_state="auto",
)
E.aplicar()

INTERVALO_SEG = 30
PERIODOS = {"Última hora": 1, "24 horas": 24, "7 días": 24 * 7, "30 días": 24 * 30}
ETIQUETA_CORTA = {"Última hora": "1 h", "24 horas": "24 h", "7 días": "7 d", "30 días": "30 d"}
TEXTO_PERIODO = {"Última hora": "la última hora", "24 horas": "las últimas 24 horas",
                 "7 días": "los últimos 7 días", "30 días": "los últimos 30 días"}
COLS = list(N.PARAMETROS)


def fmt(valor, param: str) -> str:
    if valor is None or pd.isna(valor):
        return "—"
    p = N.PARAMETROS[param]
    texto = f"{valor:,.{p['decimales']}f}"
    return f"{texto} {p['unidad']}".strip()


def texto_hace(ts) -> tuple[str, int]:
    """'hace 5 min', 'hace 3 h', 'hace 23 días' y los minutos transcurridos."""
    minutos = int((pd.Timestamp.now(tz=D.ZONA) - ts).total_seconds() // 60)
    if minutos < 1:
        return "hace menos de un minuto", minutos
    if minutos < 120:
        return f"hace {minutos} min", minutos
    if minutos < 48 * 60:
        return f"hace {minutos // 60} h", minutos
    return f"hace {minutos // (60 * 24)} días", minutos


# ---------- Barra lateral: controles ----------
with st.sidebar:
    E.marca_sidebar()

    E.etiqueta_sidebar("Robot")
    hueco_robot = st.empty()        
    zona_dispositivo = st.container()

    E.etiqueta_sidebar("Uso del agua")
    with st.container(key="sb_norma"):
        clave_perfil = st.selectbox(
            "¿Para qué se usará el agua?",
            options=list(N.PERFILES),
            format_func=lambda k: N.PERFILES[k]["nombre"],
            help="Cada uso tiene límites distintos según la normatividad mexicana.",
            label_visibility="collapsed",
        )
        perfil = N.PERFILES[clave_perfil]
        E.detalle_norma(perfil)

    E.etiqueta_sidebar("Opciones")
    with st.container(key="sb_opciones"):
        modo_demo = st.toggle(
            "Datos de demostración",
            value=False,
            help="Muestra lecturas simuladas. Útil para conocer el tablero sin el robot conectado.",
        )
        if st.button("Actualizar ahora", icon=":material/refresh:", width="stretch"):
            st.cache_data.clear()
            st.rerun()
    E.pie_sidebar(INTERVALO_SEG)

    error_conexion = None
    dispositivos = []
    if not modo_demo:
        try:
            dispositivos = D.listar_dispositivos_supabase()
        except Exception as e:  # sin internet, credenciales, etc.
            error_conexion = str(e)
            modo_demo = True

    dispositivo = None
    if len(dispositivos) > 1:
        with zona_dispositivo:
            dispositivo = st.selectbox("Robot", dispositivos, label_visibility="collapsed")
    elif dispositivos:
        dispositivo = dispositivos[0]

    try:
        ultima_df = D.datos_demo(1).tail(1) if modo_demo else D.ultima_lectura_supabase(dispositivo)
    except Exception:
        ultima_df = pd.DataFrame()
    with hueco_robot:
        if ultima_df.empty:
            E.tarjeta_robot(dispositivo, None, None, False, modo_demo)
        else:
            fila = ultima_df.iloc[-1]
            txt, mins = texto_hace(fila["recorded_at"])
            E.tarjeta_robot(fila.get("device_id") or dispositivo, fila["recorded_at"], txt,
                            mins < N.MINUTOS_SIN_DATOS, modo_demo)


# ---------- Avisos de conexión ----------
if error_conexion:
    st.error(
        "No fue posible conectar con la base de datos. Se muestran **datos de demostración**. "
        "Revisa tu conexión a internet o el archivo `.env`.",
        icon=":material/cloud_off:",
    )
    with st.expander("Detalle técnico del error"):
        st.code(error_conexion)


def cargar(horas: int):
    if modo_demo:
        df = D.datos_demo(horas)
        return df, df.tail(2)
    return D.cargar_supabase(horas, dispositivo), D.ultima_lectura_supabase(dispositivo)


def agregar_estados(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for c in COLS:
        df[f"estado_{c}"] = df[c].map(lambda v, lim=perfil["limites"][c]: N.evaluar(v, lim))
    orden = {k: v["orden"] for k, v in N.ESTADOS.items()}
    peor = df[[f"estado_{c}" for c in COLS]].apply(lambda fila: max(fila, key=orden.get), axis=1)
    df["estado"] = peor
    return df


# ---------- Secciones ----------
def grafica(df: pd.DataFrame, c: str):
    p, lim = N.PARAMETROS[c], perfil["limites"][c]
    lo, hi = lim.get("min"), lim.get("max")
    y = df[c]
    u = f" {p['unidad']}" if p["unidad"] else ""

    fig = go.Figure()
    if lo is not None or hi is not None:
        y0 = lo if lo is not None else min(0, y.min())
        y1 = hi if hi is not None else max(y.max(), lo) * 1.1
        fig.add_hrect(y0=y0, y1=y1, fillcolor=N.COLOR_OK, opacity=0.08, line_width=0, layer="below")
        for valor, nombre in ((lo, "Mín."), (hi, "Máx.")):
            if valor is not None:
                fig.add_hline(
                    y=valor, line_dash="dot", line_width=1, line_color="#34C759",
                    annotation_text=f"{nombre} {valor:g}{u}", annotation_position="top left",
                    annotation_font=dict(color="#2E9A4A", size=11),
                )

    fig.add_trace(go.Scatter(
        x=df["recorded_at"], y=y, mode="lines", name=p["nombre"],
        line=dict(color=E.COLOR_PARAM[c], width=2.4, shape="linear"),
        hovertemplate=f"{p['nombre']}: <b>%{{y:.{p['decimales']}f}}{u}</b><extra></extra>",
    ))
    malos = df[df[f"estado_{c}"] == "fuera"]
    if not malos.empty:
        fig.add_trace(go.Scatter(
            x=malos["recorded_at"], y=malos[c], mode="markers", name="Fuera de norma",
            marker=dict(color=N.COLOR_CRITICO, size=7, line=dict(width=0)),
            hovertemplate=f"Fuera de norma: <b>%{{y:.{p['decimales']}f}}{u}</b><extra></extra>",
        ))

    rango = [v for v in (y.min(), y.max(), lo, hi) if v is not None and pd.notna(v)]
    pad = (max(rango) - min(rango)) * 0.1 or 1
    fig.update_layout(
        height=260, margin=dict(l=4, r=4, t=26, b=4), hovermode="x unified",
        showlegend=not malos.empty,
        legend=dict(orientation="h", yanchor="bottom", y=1.04, x=1, xanchor="right", bgcolor="rgba(0,0,0,0)"),
        yaxis=dict(title=None, range=[min(rango) - pad, max(rango) + pad], ticksuffix=u if len(u) <= 3 else ""),
        xaxis=dict(title=None, hoverformat="%d/%m/%Y %H:%M", showspikes=True, spikemode="across",
                   spikethickness=1, spikecolor="#C7C7CC", spikedash="solid"),
    )
    st.plotly_chart(fig, width="stretch", theme=None, config={"displaylogo": False, "displayModeBar": False})


def tabla_cumplimiento(df: pd.DataFrame):
    filas = []
    for c in COLS:
        p, est = N.PARAMETROS[c], df[f"estado_{c}"]
        evaluadas = est.isin(["ok", "precaucion", "fuera"])
        filas.append({
            "clave": c, "nombre": p["nombre"], "unidad": p["unidad"], "decimales": p["decimales"],
            "minimo": df[c].min(), "promedio": df[c].mean(), "maximo": df[c].max(),
            "pct": (est[evaluadas] != "fuera").mean() * 100 if evaluadas.any() else None,
            "fuera": int((est == "fuera").sum()),
        })
    E.tabla_cumplimiento(filas)


def tabla_historial(df: pd.DataFrame, horas: int):
    vista = df.sort_values("recorded_at", ascending=False)
    salida = pd.DataFrame({
        "Fecha y hora": vista["recorded_at"],
        "Dispositivo": vista["device_id"],
        "Estado": vista["estado"].map(lambda e: N.ESTADOS[e]["texto"]),
        "pH": vista["ph"],
        "Temperatura (°C)": vista["temperatura"],
        "Turbidez (NTU)": vista["turbidez"],
        "Conductividad (µS/cm)": vista["conductividad"],
        "SDT (mg/L)": vista["sdt"],
    })
    st.dataframe(
        salida, hide_index=True, width="stretch", height=420,
        column_config={
            "Fecha y hora": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm:ss"),
            "pH": st.column_config.NumberColumn(format="%.2f"),
            "Temperatura (°C)": st.column_config.NumberColumn(format="%.1f"),
            "Turbidez (NTU)": st.column_config.NumberColumn(format="%.1f"),
            "Conductividad (µS/cm)": st.column_config.NumberColumn(format="%.0f"),
            "SDT (mg/L)": st.column_config.NumberColumn(format="%.0f"),
        },
    )
    csv = salida.assign(**{"Fecha y hora": salida["Fecha y hora"].dt.strftime("%d/%m/%Y %H:%M:%S")})
    st.download_button(
        "Descargar CSV (Excel)", csv.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"calidad_agua_{horas}h.csv", mime="text/csv", icon=":material/download:",
    )
    with st.expander("Lecturas crudas de los sensores (técnico)"):
        st.dataframe(
            vista[["recorded_at", "device_id", "ph", "temperature_c", "turbidity_adc", "tds_voltage"]],
            hide_index=True, width="stretch",
        )


def eventos_fuera(df: pd.DataFrame) -> list[dict]:
    """Agrupa lecturas fuera de norma consecutivas en eventos (como notificaciones agrupadas)."""
    eventos = []
    for c in COLS:
        lim = perfil["limites"][c]
        lo, hi = lim.get("min"), lim.get("max")
        serie = df[["recorded_at", c, f"estado_{c}"]].sort_values("recorded_at")
        fuera = serie[f"estado_{c}"] == "fuera"
        if not fuera.any():
            continue
        hueco = serie["recorded_at"].diff() > pd.Timedelta(minutes=15)  # sin datos: corta el evento
        grupo = ((fuera != fuera.shift()) | hueco).cumsum()
        for _, g in serie[fuera].groupby(grupo[fuera]):
            exceso = pd.concat([
                (g[c] - hi) if hi is not None else pd.Series(0, index=g.index),
                (lo - g[c]) if lo is not None else pd.Series(0, index=g.index),
            ], axis=1).max(axis=1)
            pico = g.loc[exceso.idxmax(), c]
            eventos.append({
                "clave": c, "inicio": g["recorded_at"].iloc[0], "fin": g["recorded_at"].iloc[-1],
                "lecturas": len(g), "pico": pico, "pico_txt": fmt(pico, c),
                "sentido": "alto" if hi is not None and pico > hi else "bajo",
                "limite": N.texto_limite(lim, N.PARAMETROS[c]["unidad"]),
            })
    return sorted(eventos, key=lambda e: e["fin"], reverse=True)


def tabla_alertas(df: pd.DataFrame):
    eventos = eventos_fuera(df)
    if not eventos:
        E.vacio("Todo en orden", "No hubo lecturas fuera de norma en este periodo.", icono_nombre="ok", color="var(--ok-c)")
        return
    total = sum(e["lecturas"] for e in eventos)
    E.seccion(f"{len(eventos):,} {'evento' if len(eventos) == 1 else 'eventos'} fuera de norma",
              f"{total:,} lecturas en total")
    E.lista_eventos(eventos, ahora=pd.Timestamp.now(tz=D.ZONA))

    with st.expander("Ver cada lectura fuera de norma"):
        registros = []
        for c in COLS:
            p, lim = N.PARAMETROS[c], perfil["limites"][c]
            for _, r in df[df[f"estado_{c}"] == "fuera"].iterrows():
                registros.append({"Fecha y hora": r["recorded_at"], "Parámetro": p["nombre"],
                                  "Valor": fmt(r[c], c), "Límite": N.texto_limite(lim, p["unidad"])})
        st.dataframe(
            pd.DataFrame(registros).sort_values("Fecha y hora", ascending=False),
            hide_index=True, width="stretch", height=360,
            column_config={"Fecha y hora": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm")},
        )


def guia():
    E.seccion("¿Qué significa cada medición?")
    E.guia_parametros([
        (c, N.PARAMETROS[c], N.texto_limite(perfil["limites"][c], N.PARAMETROS[c]["unidad"]),
         perfil["limites"][c].get("fuente", "—"))
        for c in COLS
    ])
    E.seccion("¿Cómo leer los estados?")
    E.guia_estados({
        "ok": "El valor cumple con la norma con margen suficiente.",
        "precaucion": "Cumple, pero está a menos del 10 % del límite. Conviene vigilarlo.",
        "fuera": "El valor no cumple con la norma seleccionada.",
        "info": "La norma no fija un límite para este parámetro; se muestra como referencia.",
    })
    E.seccion("Importante")
    st.markdown(
        "- Este equipo mide **4 parámetros fisicoquímicos**. Las normas incluyen además pruebas "
        "microbiológicas (coliformes), metales y otros compuestos que **requieren laboratorio**.\n"
        "- Un resultado *Dentro de norma* **no garantiza** por sí solo que el agua sea potable.\n"
        "- La turbidez y la conductividad se calculan a partir de la señal del sensor; "
        "su exactitud depende de la calibración del equipo."
    )



def panel_ia(df_est: pd.DataFrame, ultimo: pd.Series, etiqueta_periodo: str, en_linea: bool, hace_txt: str):
    """Botón «Analizar con IA» y, si ya se analizó, la tarjeta con el resultado."""
    periodo_txt = TEXTO_PERIODO[etiqueta_periodo]
    contexto = (ultimo.get("device_id"), clave_perfil, etiqueta_periodo, modo_demo)
    guardado = st.session_state.get("ia_resultado")
    falta_key = not A.hay_key_en_entorno() and not st.session_state.get("_ia_key")

    with st.container(key="ia_caja"):
        if guardado is None:
            izq, der = st.columns([4, 1.4], vertical_alignment="center")
            with izq:
                E.invitacion_ia(periodo_txt)
            pulsado = der.button("Analizar con IA", type="primary", icon=":material/auto_awesome:",
                                 width="stretch", key="ia_btn")
        else:
            E.tarjeta_ia(guardado["analisis"], guardado["meta"])
            if guardado["contexto"] != contexto:
                st.caption("Cambiaste el periodo, el uso del agua o el robot desde este análisis. "
                           "Vuelve a analizar para actualizarlo.")
            b1, b2, _ = st.columns([1.5, 1, 3])
            pulsado = b1.button("Volver a analizar", icon=":material/refresh:", key="ia_btn", width="stretch")
            if b2.button("Cerrar", key="ia_cerrar", width="stretch"):
                del st.session_state["ia_resultado"]
                st.rerun(scope="fragment")

        if falta_key:
            st.text_input(
                "API key de Anthropic", type="password", key="ia_key_campo", placeholder="sk-ant-...",
                help="Se usa solo mientras esta pestaña esté abierta y no se guarda. Para no escribirla "
                     "cada vez, agrégala al archivo .env como ANTHROPIC_API_KEY.",
            )

        if not pulsado:
            return
        if falta_key:
            escrita = (st.session_state.get("ia_key_campo") or "").strip()
            if not escrita:
                st.warning("Escribe tu API key de Anthropic para continuar.", icon=":material/key:")
                return
            st.session_state["_ia_key"] = escrita
        eventos = eventos_fuera(df_est) if not df_est.empty else []
        resumen = A.resumen_datos(df_est, ultimo, perfil, periodo_txt, eventos, en_linea, modo_demo, hace_txt)
        with st.spinner("Claude está analizando los datos. Tarda unos 20 a 40 segundos…"):
            try:
                res = A.analizar(resumen, st.session_state.get("_ia_key"))
            except A.ErrorIA as e:
                if "API key" in str(e):
                    st.session_state.pop("_ia_key", None)   # deja escribirla de nuevo
                st.error(str(e), icon=":material/error:")
                return
        st.session_state["ia_resultado"] = {
            "analisis": res.analisis,
            "contexto": contexto,
            "meta": {"periodo": periodo_txt, "hora": f"{pd.Timestamp.now(tz=D.ZONA):%H:%M}",
                     "modelo": res.modelo, "costo": res.costo_usd, "demo": modo_demo},
        }
        st.rerun(scope="fragment")


# ---------- Contenido que se refresca solo ----------
@st.fragment(run_every=INTERVALO_SEG)
def contenido():
    if "_ir_a_periodo" in st.session_state:
        st.session_state["periodo"] = st.session_state.pop("_ir_a_periodo")
    if not st.session_state.get("periodo"):
        st.session_state["periodo"] = "24 horas"
    etiqueta_periodo = st.session_state["periodo"]
    horas = PERIODOS[etiqueta_periodo]
    try:
        df, recientes = cargar(horas)
    except Exception as e:
        E.encabezado(perfil, dispositivo, None, False, modo_demo)
        st.error("Ocurrió un problema al leer los datos. Se intentará de nuevo automáticamente.", icon=":material/error:")
        with st.expander("Detalle técnico"):
            st.code(str(e))
        return

    if recientes.empty:
        E.encabezado(perfil, dispositivo, None, False, modo_demo)
        st.warning("Todavía no hay lecturas registradas para este dispositivo.", icon=":material/hourglass_empty:")
        return

    ultimo = recientes.iloc[-1]
    previo = recientes.iloc[-2] if len(recientes) > 1 else None

    # Estado de conexión del equipo
    hace_txt, minutos = texto_hace(ultimo["recorded_at"])
    en_linea = minutos < N.MINUTOS_SIN_DATOS
    E.encabezado(perfil, ultimo["device_id"], hace_txt, en_linea, modo_demo)

    estados = {c: N.evaluar(ultimo[c], perfil["limites"][c]) for c in COLS}
    nota = None
    if not en_linea and not modo_demo:
        nota = (f"El robot no reporta desde el {ultimo['recorded_at']:%d/%m/%Y a las %H:%M}; "
                "el veredicto corresponde a esa última lectura.")
    E.veredicto(perfil, estados, nota)
    E.tarjetas(perfil, ultimo, previo, estados, df)
    izq, der = st.columns([3, 2], vertical_alignment="center")
    with izq:
        E.pie_lectura(f"Última lectura: {ultimo['recorded_at']:%d/%m/%Y %H:%M:%S} ({hace_txt})")
    with der:
        st.segmented_control(
            "Periodo", options=list(PERIODOS), format_func=ETIQUETA_CORTA.get,
            key="periodo", label_visibility="collapsed",
        )

    df = agregar_estados(df) if not df.empty else df
    panel_ia(df, ultimo, etiqueta_periodo, en_linea, hace_txt)

    tab_tend, tab_hist, tab_alert, tab_guia = st.tabs(["Tendencias", "Historial", "Alertas", "Guía"])

    if df.empty:
        for i, t in enumerate((tab_tend, tab_hist, tab_alert)):
            with t:
                E.vacio(f"Sin lecturas en {TEXTO_PERIODO[etiqueta_periodo]}",
                        f"La última lectura del equipo es del {ultimo['recorded_at']:%d/%m/%Y}. "
                        "Amplía el periodo para ver su historial.")
                if etiqueta_periodo != "30 días":
                    _, centro, _ = st.columns([2, 1, 2])
                    if centro.button("Ver últimos 30 días", key=f"ir30_{i}", type="primary", width="stretch"):
                        st.session_state["_ir_a_periodo"] = "30 días"
                        st.rerun(scope="fragment")
    else:
        with tab_tend:
            E.seccion("Cumplimiento del periodo", f"{len(df):,} lecturas en {TEXTO_PERIODO[etiqueta_periodo]}")
            tabla_cumplimiento(df)
            E.seccion("Tendencias", "La franja verde marca el rango permitido")
            izq, der = st.columns(2, gap="medium")
            for i, c in enumerate(COLS):
                p, lim = N.PARAMETROS[c], perfil["limites"][c]
                with (izq if i % 2 == 0 else der):
                    with st.container(border=True, key=f"graf_{c}"):
                        E.titulo_grafica(c, p["nombre"] + (f" ({p['unidad']})" if p["unidad"] else ""),
                                         N.texto_limite(lim, p["unidad"]))
                        grafica(df, c)
        with tab_hist:
            tabla_historial(df, horas)
        with tab_alert:
            tabla_alertas(df)
    with tab_guia:
        guia()


contenido()
