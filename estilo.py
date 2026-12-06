import base64
from datetime import datetime
from html import escape
from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

import normas as N

FUENTE = '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Inter, Roboto, sans-serif'
TINTA = "#1D1D1F"
TINTA_2 = "#6E6E73"   
TINTA_3 = "#86868B"  
LINEA = "#E3E3E8"

COLOR_PARAM = {
    "ph": "#AF52DE",            
    "temperatura": "#FF9500",   
    "turbidez": "#30B0C7",      
    "conductividad": "#5856D6",
}
ICONO_PARAM = {"ph": "matraz", "temperatura": "termometro", "turbidez": "olas", "conductividad": "rayo"}

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]

# ---------- Íconos ----------
_PATHS = {
    "ok": '<circle cx="12" cy="12" r="9.5"/><path d="m8 12.5 2.7 2.7L16.2 9.6"/>',
    "precaucion": '<path d="M10.3 3.9 2.4 17.6A2 2 0 0 0 4.1 20.6h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9.5v4"/><path d="M12 17h.01"/>',
    "fuera": '<circle cx="12" cy="12" r="9.5"/><path d="m15 9-6 6M9 9l6 6"/>',
    "info": '<circle cx="12" cy="12" r="9.5"/><path d="M12 16v-4.5M12 8h.01"/>',
    "sin_dato": '<circle cx="12" cy="12" r="9.5"/><path d="M8 12h8"/>',
    "gota": '<path d="M12 2.8s-6.5 7.1-6.5 11.6a6.5 6.5 0 0 0 13 0C18.5 9.9 12 2.8 12 2.8z"/>',
    "reloj": '<circle cx="12" cy="12" r="9.5"/><path d="M12 7v5l3 2"/>',
    "chip": '<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 1.5v3M15 1.5v3M9 19.5v3M15 19.5v3M1.5 9h3M1.5 15h3M19.5 9h3M19.5 15h3"/>',
    "matraz": '<path d="M10 2v7.5a2 2 0 0 1-.2.9L4.7 20.5a1 1 0 0 0 .9 1.5h12.8a1 1 0 0 0 .9-1.5l-5.1-10.1a2 2 0 0 1-.2-.9V2"/><path d="M8.5 2h7"/><path d="M7 16h10"/>',
    "termometro": '<path d="M14 4v10.5a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0z"/>',
    "olas": '<path d="M2 6c.6.5 1.2 1 2.5 1C7 7 7 5 9.5 5c2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 12c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 18c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/>',
    "rayo": '<path d="M4 14a1 1 0 0 1-.8-1.6l9.9-10.2a.5.5 0 0 1 .9.5l-1.9 6A1 1 0 0 0 13 10h7a1 1 0 0 1 .8 1.6l-9.9 10.2a.5.5 0 0 1-.9-.5l1.9-6A1 1 0 0 0 11 14z"/>',
    "flecha": '<path d="m9 6 6 6-6 6"/>',
    "robot": '<path d="M12 1.8v2.6"/><rect x="5.5" y="4.4" width="13" height="9.6" rx="4"/><circle cx="9.6" cy="9" r="1.1"/><circle cx="14.4" cy="9" r="1.1"/><path d="M12 14v4.2M9.2 18.2h5.6"/><path d="M2 21.4c1.6 0 1.6-1 3.2-1s1.6 1 3.2 1 1.6-1 3.2-1 1.6 1 3.2 1 1.6-1 3.2-1 1.6 1 3.2 1"/>',
}


def icono(nombre: str, tam: int = 16) -> str:
    """Ícono como máscara CSS: toma el color del texto (currentColor)."""
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" '
           'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">' + _PATHS[nombre] + "</svg>")
    url = "url('data:image/svg+xml;utf8," + quote(svg) + "')"
    return (f'<i class="ic" aria-hidden="true" style="width:{tam}px;height:{tam}px;'
            f'-webkit-mask-image:{url};mask-image:{url}"></i>')


def mosaico(param: str, tam: int = 26) -> str:
    """Cuadrito de color con el ícono en blanco, como los de Ajustes en iOS."""
    return (f'<span class="mosaico" style="background:var(--p-{param});width:{tam}px;height:{tam}px">'
            f'{icono(ICONO_PARAM[param], int(tam * 0.6))}</span>')


# ---------- CSS ----------
CSS = f"""
<style>
:root {{
  --fondo:#F5F5F7; --sup:#FFFFFF; --tinta:#1D1D1F; --tinta-2:#6E6E73; --tinta-3:#86868B; --linea:#E3E3E8;
  --cuerpo:#3A3A3C; --relleno:rgba(120,120,128,.14); --seg:rgba(118,118,128,.12); --seg-sel:#FFFFFF;
  --chip-bg:rgba(255,255,255,.75); --nota-bg:#FFF6E5; --nota-tx:#A05A00; --gris-icono:#AEAEB2;
  --barra-lat:rgba(236,236,241,.78); --azul:#007AFF; --sb-tarjeta:#FFFFFF; --azul-f:rgba(0,122,255,.1);
  --ok-c:#248A3D; --ok-f:#E7F6EB; --ok-v:#34C759;   --pr-c:#C93400; --pr-f:#FFF1DF; --pr-v:#FF9500;
  --fu-c:#D70015; --fu-f:#FFEBEA; --fu-v:#FF3B30;   --in-c:#6E6E73; --in-f:#F0F0F3; --in-v:#8E8E93;
  --sd-c:#6E6E73; --sd-f:#F2F2F5; --sd-v:#AEAEB2;
  --p-ph:#AF52DE; --p-temperatura:#FF9500; --p-turbidez:#30B0C7; --p-conductividad:#5856D6;
  --pt-ph:#9A3FC4; --pt-temperatura:#C25E00; --pt-turbidez:#11798C; --pt-conductividad:#4B49C2;
  --r-lg:22px; --r-md:16px;
  --sombra:0 1px 1px rgba(0,0,0,.02), 0 4px 18px rgba(0,0,0,.05);
  --sombra-hover:0 2px 4px rgba(0,0,0,.03), 0 14px 34px rgba(0,0,0,.09);
  --suave:cubic-bezier(.25,.1,.25,1);
}}
/* Modo oscuro: sigue el ajuste del sistema, como las apps de Apple */
@media (prefers-color-scheme: dark) {{
  :root {{
    --fondo:#000000; --sup:#1C1C1E; --tinta:#F5F5F7; --tinta-2:#A1A1A6; --tinta-3:#8E8E93; --linea:#38383A;
    --cuerpo:#D1D1D6; --relleno:rgba(120,120,128,.32); --seg:rgba(118,118,128,.24); --seg-sel:#636366;
    --chip-bg:rgba(44,44,46,.72); --nota-bg:rgba(255,159,10,.14); --nota-tx:#FFB340; --gris-icono:#636366;
    --barra-lat:rgba(28,28,30,.82); --azul:#0A84FF; --sb-tarjeta:#2C2C2E; --azul-f:rgba(10,132,255,.18);
    --ok-c:#30D158; --ok-f:rgba(48,209,88,.16); --ok-v:#30D158;   --pr-c:#FF9F0A; --pr-f:rgba(255,159,10,.16); --pr-v:#FF9F0A;
    --fu-c:#FF6961; --fu-f:rgba(255,69,58,.18); --fu-v:#FF453A;   --in-c:#A1A1A6; --in-f:rgba(142,142,147,.18); --in-v:#8E8E93;
    --sd-c:#A1A1A6; --sd-f:rgba(142,142,147,.14); --sd-v:#636366;
    --p-ph:#BF5AF2; --p-temperatura:#FF9F0A; --p-turbidez:#40C8E0; --p-conductividad:#5E5CE6;
    --pt-ph:#DA8FFF; --pt-temperatura:#FFB340; --pt-turbidez:#5DE6FF; --pt-conductividad:#A5A3FF;
    --sombra:0 0 0 .5px rgba(255,255,255,.07); --sombra-hover:0 0 0 .5px rgba(255,255,255,.14), 0 12px 30px rgba(0,0,0,.5);
  }}
}}
html, body, [data-testid="stApp"] {{ -webkit-font-smoothing:antialiased; -moz-osx-font-smoothing:grayscale; }}
[data-testid="stHeader"] {{ background:transparent; }}
[data-testid="stMainBlockContainer"], .block-container {{ padding-top:2.6rem; padding-bottom:5rem; max-width:1240px; }}
.num {{ font-variant-numeric:tabular-nums; }}
.ic {{ display:inline-block; flex:none; background:currentColor; -webkit-mask-repeat:no-repeat; mask-repeat:no-repeat;
      -webkit-mask-size:contain; mask-size:contain; -webkit-mask-position:center; mask-position:center; vertical-align:-.15em; }}
.mosaico {{ display:inline-grid; place-items:center; flex:none; border-radius:28%; color:#fff;
           box-shadow:inset 0 0 0 .5px rgba(0,0,0,.08); }}
.nowrap {{ white-space:nowrap; }}

/* ---- Encabezado (título grande, como "Resumen" en Salud) ---- */
.hero {{ display:flex; justify-content:space-between; align-items:flex-end; gap:1.25rem; flex-wrap:wrap; margin-bottom:1.5rem; }}
.hero-fecha {{ font-size:.82rem; font-weight:600; letter-spacing:.02em; text-transform:uppercase; color:var(--tinta-2); }}
.hero h1 {{ font-size:2.6rem; line-height:1.08; font-weight:700; letter-spacing:-.028em; margin:.2rem 0 .35rem; padding:0; color:var(--tinta); }}
.hero-sub {{ color:var(--tinta-2); font-size:1.02rem; letter-spacing:-.01em; }}
.hero-sub b {{ color:var(--tinta); font-weight:600; }}
.hero-meta {{ display:flex; flex-direction:column; align-items:flex-end; gap:.45rem; }}
.chip {{ display:inline-flex; align-items:center; gap:.5rem; padding:.48rem .85rem; border-radius:999px; font-size:.84rem; font-weight:600;
        background:var(--chip-bg); -webkit-backdrop-filter:saturate(180%) blur(20px); backdrop-filter:saturate(180%) blur(20px);
        box-shadow:0 0 0 .5px rgba(0,0,0,.08), 0 2px 10px rgba(0,0,0,.05); color:var(--tinta); white-space:nowrap; }}
.chip-sutil {{ background:transparent; box-shadow:none; backdrop-filter:none; -webkit-backdrop-filter:none; color:var(--tinta-2); font-weight:500; padding:0 .25rem; }}
.punto {{ width:.55rem; height:.55rem; border-radius:50%; background:#34C759; animation:latido 2s infinite; }}
.punto.apagado {{ background:#AEAEB2; animation:none; }}
.punto.demo {{ background:#AF52DE; animation:none; }}
@keyframes latido {{ 0% {{ box-shadow:0 0 0 0 rgba(52,199,89,.5); }} 70% {{ box-shadow:0 0 0 7px rgba(52,199,89,0); }} 100% {{ box-shadow:0 0 0 0 rgba(52,199,89,0); }} }}

/* ---- Tarjeta resumen con anillo (como Actividad) ---- */
.resumen {{ display:flex; align-items:center; gap:1.6rem; padding:1.5rem 1.75rem; border-radius:var(--r-lg); background:var(--sup);
           box-shadow:var(--sombra); margin-bottom:1.1rem; }}
.anillo-caja {{ position:relative; width:92px; height:92px; flex:none; }}
.anillo {{ position:absolute; inset:0; border-radius:50%;
          background:conic-gradient(var(--v) calc(var(--p) * 1%), var(--relleno) 0);
          -webkit-mask:radial-gradient(farthest-side, transparent calc(100% - 11px), #000 calc(100% - 10px));
          mask:radial-gradient(farthest-side, transparent calc(100% - 11px), #000 calc(100% - 10px)); }}
.anillo-centro {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; line-height:1; }}
.anillo-centro b {{ font-size:1.45rem; font-weight:700; letter-spacing:-.02em; color:var(--tinta); }}
.anillo-centro span {{ font-size:.66rem; font-weight:600; color:var(--tinta-2); margin-top:.2rem; text-transform:uppercase; letter-spacing:.04em; }}
.resumen-texto {{ flex:1; min-width:0; }}
.resumen-estado {{ display:inline-flex; align-items:center; gap:.35rem; font-size:.84rem; font-weight:600; color:var(--c); }}
.resumen-titulo {{ font-size:1.5rem; font-weight:700; letter-spacing:-.022em; line-height:1.2; color:var(--tinta); margin:.15rem 0 .2rem; }}
.resumen-detalle {{ color:var(--tinta-2); font-size:.98rem; }}
.resumen-nota {{ display:inline-block; margin-top:.6rem; padding:.4rem .7rem; border-radius:10px; background:var(--nota-bg); color:var(--nota-tx); font-size:.84rem; }}
.resumen-nota .ic {{ margin-right:.3rem; }}
.cifras {{ display:flex; gap:1.6rem; padding-left:1.6rem; border-left:1px solid var(--linea); }}
.cifra {{ display:flex; flex-direction:column; gap:.2rem; min-width:64px; }}
.cifra span {{ display:flex; align-items:center; gap:.35rem; font-size:.78rem; font-weight:600; color:var(--tinta-2); }}
.cifra span i.p {{ width:.5rem; height:.5rem; border-radius:50%; background:var(--v); display:inline-block; }}
.cifra b {{ font-size:1.9rem; font-weight:700; letter-spacing:-.03em; color:var(--tinta); line-height:1; }}

/* ---- Tarjetas de parámetros (como las de Salud) ---- */
.kpis {{ display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:1rem; margin-bottom:.8rem; }}
@media (max-width:1150px) {{ .kpis {{ grid-template-columns:repeat(2, minmax(0,1fr)); }} }}
@media (max-width:640px) {{
  .kpis {{ grid-template-columns:1fr; }}
  .resumen {{ flex-wrap:wrap; gap:1rem; padding:1.25rem; }}
  .resumen-texto {{ flex:1 1 240px; }}
  .cifras {{ border-left:0; padding-left:0; width:100%; justify-content:space-between; border-top:1px solid var(--linea); padding-top:1rem; }}
  .hero-meta {{ align-items:flex-start; }} .hero h1 {{ font-size:2.1rem; }}
}}
.kpi {{ background:var(--sup); border-radius:var(--r-lg); padding:1.05rem 1.15rem 1rem; box-shadow:var(--sombra);
       display:flex; flex-direction:column; gap:.5rem; transition:transform .25s var(--suave), box-shadow .25s var(--suave); }}
.kpi:hover {{ transform:translateY(-2px); box-shadow:var(--sombra-hover); }}
.kpi-top {{ display:flex; align-items:center; gap:.5rem; }}
.kpi-nombre {{ font-size:.95rem; font-weight:600; letter-spacing:-.01em; }}
.kpi-hora {{ margin-left:auto; font-size:.8rem; color:var(--tinta-2); display:flex; align-items:center; gap:.15rem; }}
.kpi-valor {{ font-size:2.25rem; font-weight:700; letter-spacing:-.035em; line-height:1.05; color:var(--tinta); margin-top:.35rem; }}
.kpi-unidad {{ font-size:1rem; font-weight:600; color:var(--tinta-2); margin-left:.3rem; letter-spacing:-.01em; }}
.kpi-estado {{ display:flex; align-items:center; gap:.35rem; font-size:.86rem; font-weight:600; color:var(--c); }}
.kpi-pie {{ display:flex; justify-content:space-between; gap:.5rem; font-size:.8rem; color:var(--tinta-2); margin-top:auto; padding-top:.55rem;
           border-top:.5px solid var(--linea); }}
.kpi-pie span:last-child {{ white-space:nowrap; }}
.kpi-extra {{ font-size:.8rem; color:var(--tinta-2); margin-top:-.15rem; }}

/* Barra de rango con degradado (como el índice UV de Clima) */
.rango {{ position:relative; height:6px; border-radius:999px; margin-top:.55rem; }}
.rango-marca {{ position:absolute; top:50%; width:13px; height:13px; margin-left:-6.5px; transform:translateY(-50%); border-radius:50%;
               background:#fff; box-shadow:0 0 0 2.5px var(--sup), 0 0 0 3.5px rgba(0,0,0,.18), 0 2px 6px rgba(0,0,0,.25); }}
.rango-marca.fuera {{ background:#FF3B30; }}
.rango-escala {{ display:flex; justify-content:space-between; font-size:.72rem; color:var(--tinta-2); margin-top:.35rem; }}
.spark {{ width:100%; height:40px; display:block; margin-top:.35rem; }}

.pie-lectura {{ display:flex; align-items:center; gap:.4rem; color:var(--tinta-2); font-size:.84rem; margin:.3rem 0 1.8rem; }}

/* ---- Control segmentado (pestañas) ---- */
[data-testid="stTabs"] [role="tablist"] {{ gap:2px; background:var(--seg); padding:2px; border-radius:10px; width:fit-content; max-width:100%; border:0; }}
[data-testid="stTabs"] [role="tablist"]::after, [data-testid="stTabs"] [role="tablist"]::before, [data-testid="stTab"] .react-aria-SelectionIndicator {{ display:none !important; }}
[data-testid="stTab"] {{ padding:.38rem 1.15rem; border-radius:8px; border:0 !important; transition:background .2s var(--suave); }}
[data-testid="stTab"][aria-selected="true"] {{ background:var(--seg-sel); box-shadow:0 3px 8px rgba(0,0,0,.12), 0 3px 1px rgba(0,0,0,.04); }}
[data-testid="stTab"] p {{ font-weight:600; font-size:.88rem; letter-spacing:-.01em; }}
[data-testid="stTab"][aria-selected="true"] p {{ color:var(--tinta); }}
[data-testid="stTabPanel"] {{ padding-top:1rem; }}

/* ---- Selector de periodo (control segmentado, como en Salud) ---- */
[data-testid="stButtonGroup"] [role="radiogroup"] {{ background:var(--seg); padding:2px; border-radius:9px; gap:2px !important;
   width:fit-content; flex-wrap:nowrap; }}
.st-key-periodo, .st-key-periodo [data-testid="stButtonGroup"] {{ width:100%; display:flex; justify-content:flex-end; }}
button[data-variant="segmented_control"] {{ border:0 !important; background:transparent !important; border-radius:7px !important;
   min-height:30px; padding:.2rem 1rem !important; box-shadow:none !important; transition:background .2s var(--suave); }}
button[data-variant="segmented_control"][aria-checked="true"] {{ background:var(--seg-sel) !important;
   box-shadow:0 3px 8px rgba(0,0,0,.12), 0 3px 1px rgba(0,0,0,.04) !important; }}
button[data-variant="segmented_control"] p {{ font-weight:600; font-size:.84rem; color:var(--tinta) !important; }}
button[data-variant="segmented_control"]:focus-visible {{ outline:2px solid var(--azul); outline-offset:1px; }}

/* ---- Secciones y tarjetas de gráfica ---- */
.seccion {{ display:flex; align-items:baseline; gap:.6rem; flex-wrap:wrap; margin:1.4rem 0 .75rem; }}
.seccion b {{ font-size:1.38rem; font-weight:700; letter-spacing:-.022em; color:var(--tinta); }}
.seccion span {{ font-size:.92rem; color:var(--tinta-2); }}
[class*="st-key-graf_"] {{ background:var(--sup); border-radius:var(--r-lg) !important; border:0 !important; box-shadow:var(--sombra);
                         padding:1.05rem 1.15rem .5rem !important; transition:box-shadow .25s var(--suave); }}
[class*="st-key-graf_"]:hover {{ box-shadow:var(--sombra-hover); }}
.titulo-graf {{ display:flex; align-items:center; gap:.55rem; }}
.titulo-graf b {{ font-size:1rem; font-weight:600; letter-spacing:-.01em; color:var(--tinta); }}
.titulo-graf .lim {{ margin-left:auto; font-size:.8rem; color:var(--tinta-2); }}

/* ---- Lista agrupada (como Ajustes) ---- */
.lista {{ background:var(--sup); border-radius:var(--r-lg); box-shadow:var(--sombra); overflow:hidden; margin-bottom:.5rem; }}
.fila {{ display:grid; grid-template-columns:minmax(170px,1.4fr) repeat(3, minmax(64px,.6fr)) minmax(180px,1.5fr) minmax(70px,.5fr);
        align-items:center; gap:1rem; padding:.85rem 1.25rem; position:relative; }}
.fila + .fila::before {{ content:""; position:absolute; top:0; left:3.4rem; right:0; border-top:.5px solid var(--linea); }}
.fila.cab {{ padding:.7rem 1.25rem .55rem; background:transparent; }}
.fila.cab span {{ font-size:.74rem; font-weight:600; color:var(--tinta-2); text-transform:uppercase; letter-spacing:.03em; }}
.fila .nom {{ display:flex; align-items:center; gap:.7rem; font-weight:600; color:var(--tinta); font-size:.95rem; }}
.fila .nom small {{ font-weight:500; color:var(--tinta-2); font-size:.82rem; }}
.fila .n {{ text-align:right; font-variant-numeric:tabular-nums; color:var(--tinta); font-size:.92rem; }}
.barra {{ display:flex; align-items:center; gap:.65rem; }}
.barra-pista {{ flex:1; height:6px; border-radius:999px; background:var(--relleno); overflow:hidden; }}
.barra-pista i {{ display:block; height:100%; border-radius:999px; }}
.barra b {{ font-variant-numeric:tabular-nums; width:2.8rem; text-align:right; font-size:.9rem; color:var(--tinta); font-weight:600; }}
.tenue {{ color:var(--tinta-2); font-size:.86rem; }}
@media (max-width:900px) {{
  .fila {{ grid-template-columns:1fr auto; }} .fila .n, .fila.cab {{ display:none; }}
  .fila .barra {{ grid-column:1 / -1; }} .fila .fuera-c {{ display:block; grid-row:1; grid-column:2; }}
}}

/* ---- Eventos (Alertas) ---- */
.dia {{ font-size:.82rem; font-weight:600; color:var(--tinta-2); text-transform:uppercase; letter-spacing:.03em; margin:1.1rem .3rem .45rem; }}
.evento {{ display:flex; align-items:center; gap:.85rem; padding:.85rem 1.2rem; position:relative; }}
.evento + .evento::before {{ content:""; position:absolute; top:0; left:3.9rem; right:0; border-top:.5px solid var(--linea); }}
.evento-texto {{ flex:1; min-width:0; display:flex; flex-direction:column; gap:.1rem; }}
.evento-texto b {{ font-size:.97rem; font-weight:600; color:var(--tinta); letter-spacing:-.01em; }}
.evento-texto span {{ font-size:.84rem; color:var(--tinta-2); }}
.evento-pico {{ text-align:right; display:flex; flex-direction:column; gap:.1rem; }}
.evento-pico b {{ font-size:1.02rem; font-weight:700; color:var(--fu-c); }}
.evento-pico span {{ font-size:.76rem; color:var(--tinta-2); white-space:nowrap; }}

/* ---- Estado vacío ---- */
.vacio {{ background:var(--sup); border-radius:var(--r-lg); box-shadow:var(--sombra); padding:2.4rem 1.5rem 1.2rem; text-align:center; }}
.vacio .ic {{ color:var(--gris-icono); }}
.vacio b {{ display:block; font-size:1.15rem; font-weight:700; letter-spacing:-.015em; color:var(--tinta); margin-top:.7rem; }}
.vacio p {{ color:var(--tinta-2); margin:.3rem 0 0; font-size:.95rem; }}

/* ---- Guía ---- */
.guia-fila {{ display:flex; gap:.9rem; padding:1rem 1.25rem; position:relative; }}
.guia-fila + .guia-fila::before {{ content:""; position:absolute; top:0; left:3.9rem; right:0; border-top:.5px solid var(--linea); }}
.guia-fila h4 {{ margin:0 0 .25rem; padding:0; font-size:1rem; font-weight:600; letter-spacing:-.01em; color:var(--tinta); }}
.guia-fila h4 span {{ color:var(--tinta-2); font-weight:500; }}
.guia-fila p {{ margin:0 0 .45rem; color:var(--cuerpo); font-size:.92rem; line-height:1.5; }}
.guia-fila small {{ color:var(--tinta-2); font-size:.8rem; }}
.estados {{ display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:.8rem; }}
@media (max-width:1000px) {{ .estados {{ grid-template-columns:repeat(2, minmax(0,1fr)); }} }}
.estado {{ background:var(--sup); border-radius:var(--r-md); padding:.95rem 1.05rem; box-shadow:var(--sombra); }}
.estado .kpi-estado {{ font-size:.92rem; }}
.estado p {{ margin:.4rem 0 0; font-size:.86rem; color:var(--tinta-2); line-height:1.45; }}

/* ---- Componentes nativos de Streamlit ---- */
[data-testid="stAlert"] {{ border-radius:var(--r-md); border:0; }}
[data-testid="stDataFrame"] {{ border-radius:var(--r-md); overflow:hidden; box-shadow:var(--sombra); background:var(--sup); }}
[data-testid="stExpander"] details {{ border-radius:var(--r-md); background:var(--sup); border-color:var(--linea); }}
.stButton button, .stDownloadButton button {{ border-radius:999px; font-weight:600; transition:transform .15s var(--suave); }}
.stButton button:active, .stDownloadButton button:active {{ transform:scale(.97); }}

/* ---- Barra lateral translúcida (como macOS) ---- */
[data-testid="stSidebar"] {{ background:var(--barra-lat) !important; -webkit-backdrop-filter:saturate(180%) blur(24px);
                            backdrop-filter:saturate(180%) blur(24px); border-right:.5px solid rgba(0,0,0,.1); }}
[data-testid="stSidebar"] .marca {{ display:flex; align-items:center; gap:.7rem; margin:-.5rem 0 1.5rem; }}
[data-testid="stSidebar"] .marca-logo {{ width:40px; height:40px; border-radius:10px; display:grid; place-items:center; color:#fff;
   background:linear-gradient(180deg, #5AC8FA 0%, #007AFF 100%); box-shadow:0 4px 12px rgba(0,122,255,.3), inset 0 0 0 .5px rgba(0,0,0,.08); }}
[data-testid="stSidebar"] .marca b {{ display:block; font-size:1rem; font-weight:700; letter-spacing:-.015em; color:var(--tinta); }}
[data-testid="stSidebar"] .marca span {{ font-size:.78rem; color:var(--tinta-2); }}
[data-testid="stSidebar"] .etiqueta {{ font-size:.72rem; font-weight:600; letter-spacing:.04em; text-transform:uppercase; color:var(--tinta-2); margin:1.5rem 0 .1rem .5rem; }}
[data-testid="stSidebar"] [class*="st-key-sb_"] {{ background:var(--sb-tarjeta); border-radius:16px; padding:.85rem .95rem !important; gap:.7rem;
   box-shadow:0 0 0 .5px rgba(0,0,0,.06), 0 2px 10px rgba(0,0,0,.04); }}
.sb-robot {{ background:var(--sb-tarjeta); border-radius:16px; padding:.95rem; box-shadow:0 0 0 .5px rgba(0,0,0,.06), 0 2px 10px rgba(0,0,0,.04); }}
.sb-robot-top {{ display:flex; align-items:center; gap:.75rem; }}
.sb-robot-ic {{ width:46px; height:46px; border-radius:13px; display:grid; place-items:center; color:#fff; flex:none;
   background:linear-gradient(180deg,#636366,#1C1C1E); box-shadow:inset 0 0 0 .5px rgba(255,255,255,.12); }}
.sb-robot-tx {{ min-width:0; }}
.sb-robot-tx b {{ display:block; font-size:.98rem; font-weight:700; letter-spacing:-.01em; color:var(--tinta); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.sb-estado {{ display:inline-flex; align-items:center; gap:.4rem; margin-top:.2rem; padding:.12rem .5rem .12rem .4rem; border-radius:999px;
   font-size:.74rem; font-weight:600; background:var(--f); color:var(--c); }}
.sb-estado .punto {{ width:.45rem; height:.45rem; }}
.sb-robot-datos {{ display:grid; grid-template-columns:1fr 1fr; gap:.6rem; margin-top:.85rem; padding-top:.8rem; border-top:.5px solid var(--linea); }}
.sb-robot-datos small {{ display:block; font-size:.66rem; font-weight:600; letter-spacing:.04em; text-transform:uppercase; color:var(--tinta-2); }}
.sb-robot-datos b {{ display:block; margin-top:.15rem; font-size:.9rem; font-weight:600; color:var(--tinta); }}
.sb-norma .sb-nom {{ display:inline-block; font-size:.76rem; font-weight:700; color:var(--azul); background:var(--azul-f); padding:.2rem .55rem; border-radius:7px; }}
.sb-norma p {{ margin:.5rem 0 .65rem; font-size:.82rem; color:var(--tinta-2); line-height:1.45; }}
.sb-chips {{ display:flex; flex-wrap:wrap; gap:.35rem; }}
.sb-chips span {{ display:inline-flex; align-items:center; gap:.35rem; font-size:.74rem; font-weight:600; padding:.22rem .55rem .22rem .4rem;
   border-radius:999px; background:var(--relleno); color:var(--tinta); }}
.sb-chips span i {{ width:.5rem; height:.5rem; border-radius:50%; display:inline-block; }}
.sb-chips em {{ font-style:normal; font-size:.74rem; color:var(--tinta-2); }}
.sb-pie {{ display:flex; flex-direction:column; gap:.3rem; font-size:.75rem; color:var(--tinta-2); margin:1.4rem .5rem 0; line-height:1.45; }}
.sb-pie span {{ display:flex; align-items:center; gap:.35rem; }}
[data-testid="stSidebar"] [class*="st-key-sb_"] [data-testid="stCheckbox"] label p {{ font-weight:500; }}
[data-testid="stSidebar"] [class*="st-key-sb_"] hr {{ margin:.1rem 0; border-color:var(--linea); }}

/* ---- Análisis con IA ---- */
.st-key-ia_caja {{ background:var(--sup); border-radius:var(--r-lg); box-shadow:var(--sombra); padding:1.1rem 1.35rem !important; margin-bottom:1.4rem; }}
.ia-inv {{ display:flex; align-items:center; gap:.85rem; }}
.ia-logo {{ width:40px; height:40px; border-radius:11px; display:grid; place-items:center; color:#fff; flex:none;
   background:linear-gradient(180deg,#5856D6 0%,#AF52DE 100%); box-shadow:0 4px 12px rgba(88,86,214,.28); }}
.ia-inv b {{ display:block; font-size:1.05rem; font-weight:700; letter-spacing:-.015em; color:var(--tinta); }}
.ia-inv span {{ font-size:.88rem; color:var(--tinta-2); }}
.ia-cab {{ display:flex; gap:1.3rem; align-items:flex-start; }}
.semaforo {{ display:flex; flex-direction:column; gap:6px; padding:8px; border-radius:16px; background:#1C1C1E; flex:none; }}
.semaforo i {{ width:22px; height:22px; border-radius:50%; background:#3A3A3C; display:block; }}
.semaforo i.on.verde {{ background:#34C759; box-shadow:0 0 12px rgba(52,199,89,.8); }}
.semaforo i.on.amarillo {{ background:#FFCC00; box-shadow:0 0 12px rgba(255,204,0,.8); }}
.semaforo i.on.rojo {{ background:#FF3B30; box-shadow:0 0 12px rgba(255,59,48,.8); }}
.ia-txt {{ flex:1; min-width:0; }}
.ia-txt p {{ margin:.35rem 0 0; color:var(--cuerpo); font-size:.97rem; line-height:1.5; }}
.ia-just {{ margin-top:.7rem; padding:.65rem .8rem; border-radius:12px; background:var(--f); color:var(--tinta); font-size:.88rem; line-height:1.45; }}
.ia-just b {{ color:var(--c); }}
.ia-sub {{ font-size:.78rem; font-weight:600; letter-spacing:.03em; text-transform:uppercase; color:var(--tinta-2); margin:1.25rem 0 .5rem; }}
.ia-lista {{ border-radius:var(--r-md); background:var(--fondo); overflow:hidden; }}
.ia-fila {{ display:flex; gap:.8rem; align-items:flex-start; padding:.75rem 1rem; position:relative; }}
.ia-fila + .ia-fila::before {{ content:""; position:absolute; top:0; left:3.3rem; right:0; border-top:.5px solid var(--linea); }}
.ia-fila .mosaico {{ margin-top:.1rem; }}
.ia-fila div {{ flex:1; min-width:0; }}
.ia-fila b {{ display:block; font-size:.94rem; font-weight:600; color:var(--tinta); }}
.ia-fila p {{ margin:.15rem 0 0; font-size:.88rem; color:var(--tinta-2); line-height:1.45; }}
.ia-fila .kpi-estado {{ font-size:.8rem; margin-top:.2rem; }}
.prio {{ flex:none; font-size:.72rem; font-weight:700; padding:.18rem .55rem; border-radius:999px; margin-top:.1rem; background:var(--f); color:var(--c); }}
.ia-chips {{ display:flex; flex-wrap:wrap; gap:.4rem; }}
.ia-chips span {{ font-size:.8rem; font-weight:600; padding:.25rem .65rem; border-radius:999px; background:var(--relleno); color:var(--tinta); }}
.ia-pie {{ margin-top:1rem; padding-top:.75rem; border-top:.5px solid var(--linea); font-size:.8rem; color:var(--tinta-2); line-height:1.5; }}
@media (max-width:640px) {{ .ia-cab {{ gap:.9rem; }} .semaforo i {{ width:16px; height:16px; }} }}

@media (prefers-reduced-motion: reduce) {{
  .punto {{ animation:none; }} .kpi, .kpi:hover {{ transition:none; transform:none; }}
}}
</style>
"""


def aplicar():
    """Inyecta el CSS y registra el tema de Plotly. Llamar una vez al inicio."""
    st.html(CSS)
    if "apple" not in pio.templates:
        pio.templates["apple"] = go.layout.Template(
            layout=dict(
                font=dict(family=FUENTE, size=12, color="#8E8E93"),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                colorway=[N.COLOR_SERIE],
                xaxis=dict(showgrid=False, showline=False, ticks="", zeroline=False, automargin=True, tickfont=dict(size=11, color="#8E8E93")),
                yaxis=dict(gridcolor="rgba(142,142,147,.2)", gridwidth=1, zeroline=False, ticks="", side="right", automargin=True,
                           tickfont=dict(size=11, color="#8E8E93")),
                hoverlabel=dict(bgcolor="rgba(255,255,255,.96)", bordercolor="rgba(0,0,0,.08)",
                                font=dict(family=FUENTE, color=TINTA, size=12)),
                legend=dict(font=dict(size=11, color="#8E8E93")),
            )
        )
    pio.templates.default = "apple"


_PREFIJO = {"ok": "ok", "precaucion": "pr", "fuera": "fu", "info": "in", "sin_dato": "sd"}


def _vars(estado: str) -> str:
    k = _PREFIJO[estado]
    return f"--c:var(--{k}-c);--f:var(--{k}-f);--v:var(--{k}-v)"


def estado_texto(estado: str, tam: int = 15) -> str:
    return (f'<span class="kpi-estado" style="{_vars(estado)}">{icono(estado, tam)}'
            f'{N.ESTADOS[estado]["texto"]}</span>')


def pill(estado: str) -> str:  # compatibilidad con la versión anterior
    return estado_texto(estado)


def unidad(p: dict) -> str:
    return f" <span>({escape(p['unidad'])})</span>" if p["unidad"] else ""


def _fmt_num(v: float, dec: int) -> str:
    return f"{v:,.{dec}f}"


def fecha_larga(ts) -> str:
    return f"{DIAS[ts.weekday()]}, {ts.day} de {MESES[ts.month - 1]}"


# ---------- Barra lateral ----------
def marca_sidebar():
    st.html(
        f'<div class="marca"><div class="marca-logo">{icono("gota", 22)}</div>'
        '<div><b>Calidad del agua</b><span>Robot de monitoreo de agua</span></div></div>'
    )


def etiqueta_sidebar(texto: str):
    st.html(f'<div class="etiqueta">{escape(texto)}</div>')


def tarjeta_robot(dispositivo: str | None, ultima, texto_hace: str | None, en_linea: bool, demo: bool):
    """Estado del robot: nombre, si está en línea y su última lectura."""
    if demo:
        clave, texto, punto = "info", "Datos simulados", '<span class="punto demo"></span>'
    elif ultima is None:
        clave, texto, punto = "sd", "Sin lecturas", '<span class="punto apagado"></span>'
    elif en_linea:
        clave, texto, punto = "ok", "En línea", '<span class="punto"></span>'
    else:
        clave, texto, punto = "info", "Sin conexión", '<span class="punto apagado"></span>'
    estilo_estado = {"ok": "--c:var(--ok-c);--f:var(--ok-f)", "info": "--c:var(--in-c);--f:var(--in-f)",
                     "sd": "--c:var(--sd-c);--f:var(--sd-f)"}[clave]
    if demo:
        estilo_estado = "--c:var(--pt-ph);--f:rgba(175,82,222,.12)"
    nombre = escape(dispositivo or "Robot")
    lectura = f"{ultima:%d/%m · %H:%M}" if ultima is not None else "—"
    hace = escape(texto_hace.replace("hace ", "")) if texto_hace else "—"
    st.html(
        f'<div class="sb-robot"><div class="sb-robot-top"><div class="sb-robot-ic">{icono("robot", 26)}</div>'
        f'<div class="sb-robot-tx"><b>{nombre}</b><span class="sb-estado" style="{estilo_estado}">{punto}{texto}</span></div></div>'
        f'<div class="sb-robot-datos"><div><small>Última lectura</small><b class="num">{lectura}</b></div>'
        f'<div><small>Hace</small><b>{hace}</b></div></div></div>'
    )


def detalle_norma(perfil: dict):
    reguladas = [c for c, l in perfil["limites"].items() if l.get("min") is not None or l.get("max") is not None]
    chips = "".join(
        f'<span><i style="background:var(--p-{c})"></i>{escape(N.PARAMETROS[c]["nombre"])}</span>' for c in reguladas
    ) or "<em>Sin parámetros regulados</em>"
    norma = perfil["norma"].replace(" y clasificación de salinidad usada por CONAGUA", "")
    st.html(
        f'<div class="sb-norma"><span class="sb-nom">{escape(norma)}</span>'
        f'<p>{escape(perfil["descripcion"])}</p><div class="sb-chips">{chips}</div></div>'
    )


def pie_sidebar(segundos: int):
    st.html(
        f'<div class="sb-pie"><span>{icono("reloj", 13)} Se actualiza solo cada {segundos} s</span>'
        f'<span>{icono("gota", 13)} Proyecto final · Datos en Supabase</span></div>'
    )


# ---------- Encabezado ----------
def encabezado(perfil: dict, dispositivo: str | None, texto_hace: str | None, en_linea: bool, demo: bool):
    if demo:
        estado = '<span class="chip"><span class="punto demo"></span>Datos simulados</span>'
    elif texto_hace is None:
        estado = '<span class="chip"><span class="punto apagado"></span>Sin lecturas</span>'
    elif en_linea:
        estado = f'<span class="chip"><span class="punto"></span>En línea · {escape(texto_hace)}</span>'
    else:
        estado = f'<span class="chip"><span class="punto apagado"></span>Sin conexión · {escape(texto_hace)}</span>'
    disp = f'<span class="chip chip-sutil">{icono("chip", 14)} {escape(dispositivo)}</span>' if dispositivo else ""
    hoy = fecha_larga(datetime.now())
    st.html(
        f'<div class="hero"><div>'
        f'<div class="hero-fecha">{escape(hoy)}</div>'
        f'<h1>Calidad del agua</h1>'
        f'<div class="hero-sub"><b>{escape(perfil["nombre"])}</b> · {escape(perfil["descripcion"])}</div>'
        f'</div><div class="hero-meta">{estado}{disp}</div></div>'
    )


# ---------- Resumen con anillo ----------
def veredicto(perfil: dict, estados: dict, nota: str | None = None):
    nombres = lambda clave: [N.PARAMETROS[c]["nombre"] for c, e in estados.items() if e == clave]
    fuera, cerca, ok = nombres("fuera"), nombres("precaucion"), nombres("ok")
    evaluables = len(fuera) + len(cerca) + len(ok)
    if not evaluables:
        clave, etiqueta, titulo = "info", "Sin límites aplicables", "No hay parámetros que evaluar"
        detalle = "La norma seleccionada no regula lo que mide el equipo."
    elif fuera:
        clave, etiqueta, titulo = "fuera", "Fuera de norma", "El agua no cumple la norma"
        detalle = f"{', '.join(fuera)} {'está' if len(fuera) == 1 else 'están'} fuera del rango permitido."
    elif cerca:
        clave, etiqueta, titulo = "precaucion", "Precaución", "Cumple, pero cerca del límite"
        detalle = f"Conviene vigilar: {', '.join(cerca)}."
    else:
        clave, etiqueta, titulo = "ok", "Dentro de norma", "El agua cumple la norma"
        detalle = "Todos los parámetros medidos están dentro del rango permitido."

    norma = escape(perfil["norma"])
    detalle_html = f'{escape(detalle)} Referencia: <span class="nowrap">{norma}</span>.'
    cumplen = len(ok) + len(cerca)
    pct = cumplen / evaluables * 100 if evaluables else 0
    color_anillo = f"var(--{_PREFIJO[clave]}-v)"

    cuenta = lambda k: sum(1 for e in estados.values() if e == k)
    cifras = "".join(
        f'<div class="cifra" style="{_vars(k)}"><span><i class="p"></i>{t}</span><b class="num">{cuenta(k)}</b></div>'
        for k, t in (("ok", "Cumplen"), ("precaucion", "Precaución"), ("fuera", "Fuera"), ("info", "Sin límite"))
        if cuenta(k) or k in ("ok", "fuera")
    )
    nota_html = f'<div class="resumen-nota">{icono("precaucion", 14)}{escape(nota)}</div>' if nota else ""
    st.html(
        f'<div class="resumen" style="{_vars(clave)}">'
        f'<div class="anillo-caja" role="img" aria-label="{cumplen} de {evaluables} parámetros regulados cumplen">'
        f'<div class="anillo" style="--p:{pct:.0f};--v:{color_anillo}"></div>'
        f'<div class="anillo-centro"><b class="num">{cumplen}/{evaluables}</b><span>cumplen</span></div></div>'
        f'<div class="resumen-texto"><div class="resumen-estado">{icono(clave, 15)}{etiqueta}</div>'
        f'<div class="resumen-titulo">{escape(titulo)}</div>'
        f'<div class="resumen-detalle">{detalle_html}</div>{nota_html}</div>'
        f'<div class="cifras">{cifras}</div></div>'
    )


# ---------- Tarjetas ----------
def _dominio(param: str, limite: dict) -> tuple:
    if "escala" in N.PARAMETROS[param]:
        return N.PARAMETROS[param]["escala"]
    lo, hi = limite.get("min"), limite.get("max")
    if lo is not None and hi is not None:
        extra = (hi - lo) * 0.5
        return max(lo - extra, 0), hi + extra
    if hi is not None:
        return 0.0, hi * 1.5
    return 0.0, lo * 2


def barra_rango(param: str, limite: dict, valor: float) -> str:
    """Barra con degradado rojo → naranja → verde → naranja → rojo y un punto en el valor actual."""
    lo, a_lo, a_hi, hi = N.zonas(limite)
    d0, d1 = _dominio(param, limite)
    pct = lambda v: max(0.0, min(100.0, (v - d0) / (d1 - d0) * 100))
    rojo, naranja, verde = N.ESTADOS["fuera"]["vivo"], N.ESTADOS["precaucion"]["vivo"], N.ESTADOS["ok"]["vivo"]
    p_lo = pct(lo) if lo is not None else 0.0
    p_alo = pct(a_lo) if a_lo is not None else 0.0
    p_ahi = pct(a_hi) if a_hi is not None else 100.0
    p_hi = pct(hi) if hi is not None else 100.0
    cortes = [(0.0, p_lo, rojo), (p_lo, p_alo, naranja), (p_alo, p_ahi, verde), (p_ahi, p_hi, naranja), (p_hi, 100.0, rojo)]
    paradas = []
    for ini, fin, color in cortes:
        if fin - ini <= 0:
            continue
        mezcla = min(2.5, (fin - ini) / 3)
        paradas.append(f"{color} {ini + mezcla:.1f}%, {color} {fin - mezcla:.1f}%")
    degradado = f"linear-gradient(90deg, {', '.join(paradas)})"
    fuera = (lo is not None and valor < lo) or (hi is not None and valor > hi)
    desborda_der, desborda_izq = valor > d1, valor < d0
    dec = N.PARAMETROS[param]["decimales"]
    z_lo = lo if lo is not None else d0
    z_hi = hi if hi is not None else d1
    return (
        f'<div class="rango" style="background:{degradado}" role="img" '
        f'aria-label="Valor {valor:.{dec}f}; permitido de {z_lo:g} a {z_hi:g}">'
        f'<div class="rango-marca{" fuera" if fuera else ""}" style="left:{pct(valor):.1f}%"></div></div>'
        f'<div class="rango-escala num"><span>{"&lt; " if desborda_izq else ""}{d0:g}</span>'
        f'<span>{"&gt; " if desborda_der else ""}{d1:g}</span></div>'
    )


def sparkline(serie: pd.Series, dec: int, color: str) -> str:
    s = serie.dropna()
    if len(s) < 2:
        return ""
    if len(s) > 160:
        s = s.iloc[:: max(len(s) // 160, 1)]
    y0, y1 = float(s.min()), float(s.max())
    rango = (y1 - y0) or 1
    n = len(s) - 1
    pts = " ".join(f"{i / n * 120:.2f},{29 - (v - y0) / rango * 25:.2f}" for i, v in enumerate(s))
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 32" preserveAspectRatio="none">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{color}" stop-opacity=".22"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
        f'<polygon points="0,32 {pts} 120,32" fill="url(#g)"/>'
        f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" vector-effect="non-scaling-stroke" '
        f'stroke-linejoin="round" stroke-linecap="round"/></svg>'
    )
    src = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    return (f'<img class="spark" src="{src}" alt="">'
            f'<div class="rango-escala num"><span>mín {_fmt_num(y0, dec)}</span><span>máx {_fmt_num(y1, dec)}</span></div>')


def tarjetas(perfil: dict, ultimo: pd.Series, previo, estados: dict, df_periodo):
    hora = f"{ultimo['recorded_at']:%H:%M}"
    bloques = []
    for c, p in N.PARAMETROS.items():
        lim, est, v = perfil["limites"][c], estados[c], ultimo[c]
        dec = p["decimales"]
        valor = "—" if pd.isna(v) else _fmt_num(v, dec)
        unidad_html = f'<span class="kpi-unidad">{escape(p["unidad"])}</span>' if p["unidad"] else ""
        delta = ""
        if previo is not None and pd.notna(v) and pd.notna(previo[c]):
            d = v - previo[c]
            flecha = "↑" if d > 0 else "↓" if d < 0 else "→"
            delta = f'<span class="num" title="Cambio respecto a la lectura anterior">{flecha} {abs(d):.{dec}f}</span>'
        if est in ("ok", "precaucion", "fuera") and pd.notna(v):
            visual = barra_rango(c, lim, float(v))
        elif df_periodo is not None and not df_periodo.empty:
            visual = sparkline(df_periodo[c], dec, COLOR_PARAM[c])
        else:
            visual = ""
        extra = ""
        if c == "conductividad" and pd.notna(ultimo["sdt"]):
            extra = f'<div class="kpi-extra">≈ <span class="num">{ultimo["sdt"]:,.0f}</span> mg/L de sólidos disueltos</div>'
        limite = limite_corto(lim, p["unidad"])
        bloques.append(
            f'<div class="kpi" title="{escape(p["que_es"])}">'
            f'<div class="kpi-top">{mosaico(c, 24)}<span class="kpi-nombre" style="color:var(--pt-{c})">{escape(p["nombre"])}</span>'
            f'<span class="kpi-hora num">{hora}{icono("flecha", 12)}</span></div>'
            f'<div class="kpi-valor num">{valor}{unidad_html}</div>'
            f'{estado_texto(est)}{visual}{extra}'
            f'<div class="kpi-pie"><span>{escape(limite)}</span>{delta}</div></div>'
        )
    st.html(f'<div class="kpis">{"".join(bloques)}</div>')


def limite_corto(limite: dict, unidad: str) -> str:
    lo, hi = limite.get("min"), limite.get("max")
    u = f" {unidad}" if unidad else ""
    if lo is not None and hi is not None:
        return f"Rango {lo:g}–{hi:g}{u}"
    if hi is not None:
        return f"Máx. {hi:g}{u}"
    if lo is not None:
        return f"Mín. {lo:g}{u}"
    return "Sin límite"


def pie_lectura(texto: str):
    st.html(f'<div class="pie-lectura">{icono("reloj", 14)} {escape(texto)}</div>')


def seccion(titulo: str, sub: str = ""):
    extra = f"<span>{escape(sub)}</span>" if sub else ""
    st.html(f'<div class="seccion"><b>{escape(titulo)}</b>{extra}</div>')


def titulo_grafica(param: str, nombre: str, detalle: str):
    st.html(f'<div class="titulo-graf">{mosaico(param, 22)}<b>{escape(nombre)}</b><span class="lim">{escape(detalle)}</span></div>')


def vacio(titulo: str, texto: str, icono_nombre: str = "reloj", color: str | None = None):
    estilo_color = f' style="color:{color}"' if color else ""
    st.html(f'<div class="vacio"><span{estilo_color}>{icono(icono_nombre, 34)}</span>'
            f'<b>{escape(titulo)}</b><p>{escape(texto)}</p></div>')


def _dia(ts, ahora) -> str:
    d = (ahora.normalize() - ts.normalize()).days
    if d == 0:
        return "Hoy"
    if d == 1:
        return "Ayer"
    return f"{DIAS[ts.weekday()].capitalize()} {ts.day} de {MESES[ts.month - 1]}"


def _duracion(inicio, fin) -> str:
    minutos = int((fin - inicio).total_seconds() // 60)
    if minutos < 1:
        return "una lectura"
    if minutos < 60:
        return f"{minutos} min"
    return f"{minutos // 60} h {minutos % 60:02d} min"


def lista_eventos(eventos: list, ahora, maximo: int = 60):
    """Eventos fuera de norma agrupados por día, como el centro de notificaciones."""
    bloques, dia_actual, abierto = [], None, False
    for e in eventos[:maximo]:
        dia = _dia(e["fin"], ahora)
        if dia != dia_actual:
            if abierto:
                bloques.append("</div>")
            bloques.append(f'<div class="dia">{escape(dia)}</div><div class="lista">')
            dia_actual, abierto = dia, True
        p = N.PARAMETROS[e["clave"]]
        rango = (f'{e["inicio"]:%H:%M}' if e["inicio"] == e["fin"]
                 else f'{e["inicio"]:%H:%M} – {e["fin"]:%H:%M}')
        lecturas = f'{e["lecturas"]} {"lectura" if e["lecturas"] == 1 else "lecturas"}'
        flecha = "↑" if e["sentido"] == "alto" else "↓"
        bloques.append(
            f'<div class="evento">{mosaico(e["clave"], 30)}'
            f'<div class="evento-texto"><b>{escape(p["nombre"])} {"alto" if e["sentido"] == "alto" else "bajo"}</b>'
            f'<span class="num">{rango} · {lecturas} · {_duracion(e["inicio"], e["fin"])}</span></div>'
            f'<div class="evento-pico"><b class="num">{flecha} {escape(e["pico_txt"])}</b><span>{escape(e["limite"])}</span></div></div>'
        )
    if abierto:
        bloques.append("</div>")
    resto = len(eventos) - maximo
    if resto > 0:
        bloques.append(f'<p class="tenue" style="margin:.6rem .3rem">Y {resto} eventos más en el periodo.</p>')
    st.html("".join(bloques))


def tabla_cumplimiento(filas: list):
    """filas: clave, nombre, unidad, decimales, minimo, promedio, maximo, pct (o None), fuera."""
    cuerpo = ['<div class="fila cab"><span>Parámetro</span><span class="n">Mín.</span><span class="n">Prom.</span>'
              '<span class="n">Máx.</span><span>Dentro de norma</span><span class="n">Fuera</span></div>']
    for f in filas:
        d = f["decimales"]
        if f["pct"] is None:
            barra = '<span class="tenue">Sin límite en esta norma</span>'
        else:
            clave = "ok" if f["pct"] >= 95 else "precaucion" if f["pct"] >= 70 else "fuera"
            barra = (f'<div class="barra"><div class="barra-pista"><i style="width:{max(f["pct"], 1.5):.1f}%;'
                     f'background:var(--{_PREFIJO[clave]}-v)"></i></div><b>{f["pct"]:.0f}%</b></div>')
        fuera = ('<span class="tenue">0</span>' if f["fuera"] == 0
                 else f'<b style="color:var(--fu-c)">{f["fuera"]:,}</b>')
        u = f' <small>{escape(f["unidad"])}</small>' if f["unidad"] else ""
        cuerpo.append(
            f'<div class="fila"><span class="nom">{mosaico(f["clave"], 26)}<span>{escape(f["nombre"])}{u}</span></span>'
            f'<span class="n">{_fmt_num(f["minimo"], d)}</span><span class="n">{_fmt_num(f["promedio"], d)}</span>'
            f'<span class="n">{_fmt_num(f["maximo"], d)}</span>{barra}<span class="n fuera-c">{fuera}</span></div>'
        )
    st.html(f'<div class="lista">{"".join(cuerpo)}</div>')


# ---------- Guía ----------
def guia_parametros(items: list):
    """items: (clave, parametro, texto_limite, fuente)."""
    filas = "".join(
        f'<div class="guia-fila">{mosaico(c, 30)}<div><h4>{escape(p["nombre"])}{unidad(p)}</h4>'
        f'<p>{escape(p["que_es"])}</p><small><b>{escape(lim)}</b> · Fuente: {escape(fuente)}</small></div></div>'
        for c, p, lim, fuente in items
    )
    st.html(f'<div class="lista">{filas}</div>')


def guia_estados(explicaciones: dict):
    bloques = "".join(
        f'<div class="estado">{estado_texto(k)}<p>{escape(t)}</p></div>' for k, t in explicaciones.items()
    )
    st.html(f'<div class="estados">{bloques}</div>')


# ---------- Análisis con IA ----------
_SEMAFORO = {"verde": ("ok", "Verde"), "amarillo": ("precaucion", "Amarillo"), "rojo": ("fuera", "Rojo")}
_PRIORIDAD = {"alta": ("fuera", "Alta"), "media": ("precaucion", "Media"), "baja": ("info", "Baja")}
_ESTADO_IA = {"ok": "ok", "precaucion": "precaucion", "fuera": "fuera", "sin_limite": "info"}


def invitacion_ia(periodo_txt: str):
    st.html(
        f'<div class="ia-inv"><div class="ia-logo">{icono("gota", 22)}</div><div>'
        f'<b>Análisis con IA</b><span>Claude revisa las lecturas de {escape(periodo_txt)}, '
        'te da recomendaciones y un semáforo según los criterios de la CONAGUA.</span></div></div>'
    )


def tarjeta_ia(a, meta: dict):
    """a: analisis_ia.Analisis. meta: periodo, hora, modelo, costo (o None), demo."""
    clave, nombre = _SEMAFORO[a.semaforo]
    luces = "".join(f'<i class="{c}{" on" if c == a.semaforo else ""}"></i>' for c in ("rojo", "amarillo", "verde"))

    hallazgos = []
    for h in a.hallazgos:
        if h.parametro in N.PARAMETROS:
            ic, titulo = mosaico(h.parametro, 26), N.PARAMETROS[h.parametro]["nombre"]
        else:
            ic, titulo = f'<span class="mosaico" style="background:var(--azul);width:26px;height:26px">{icono("gota", 16)}</span>', "General"
        hallazgos.append(
            f'<div class="ia-fila">{ic}<div><b>{escape(titulo)}</b>{estado_texto(_ESTADO_IA[h.estado], 13)}'
            f'<p>{escape(h.texto)}</p></div></div>'
        )

    orden = {"alta": 0, "media": 1, "baja": 2}
    recs = []
    for r in sorted(a.recomendaciones, key=lambda r: orden[r.prioridad]):
        k, t = _PRIORIDAD[r.prioridad]
        recs.append(
            f'<div class="ia-fila"><span class="prio" style="{_vars(k)}">{t}</span>'
            f'<div><b>{escape(r.accion)}</b><p>{escape(r.motivo)}</p></div></div>'
        )

    pruebas = "".join(f"<span>{escape(p)}</span>" for p in a.pruebas_laboratorio)
    costo = f" · Costo aprox. {meta['costo']:.3f} USD" if meta.get("costo") is not None else ""
    demo = " · Con datos de demostración" if meta.get("demo") else ""

    st.html(
        f'<div class="ia-cab">'
        f'<div class="semaforo" role="img" aria-label="Semáforo en {nombre.lower()}">{luces}</div>'
        f'<div class="ia-txt" style="{_vars(clave)}">'
        f'<div class="resumen-estado">{icono(clave, 15)}Semáforo CONAGUA: {nombre}</div>'
        f'<div class="resumen-titulo">{escape(a.titulo)}</div>'
        f'<p>{escape(a.resumen)}</p>'
        f'<div class="ia-just"><b>Por qué {nombre.lower()}:</b> {escape(a.justificacion_semaforo)}</div>'
        f'</div></div>'
        f'<div class="ia-sub">Hallazgos</div><div class="ia-lista">{"".join(hallazgos)}</div>'
        f'<div class="ia-sub">Recomendaciones</div><div class="ia-lista">{"".join(recs)}</div>'
        + (f'<div class="ia-sub">Pruebas de laboratorio para confirmar</div><div class="ia-chips">{pruebas}</div>' if pruebas else "")
        + f'<div class="ia-pie"><b>Limitaciones:</b> {escape(a.limitaciones)}<br>'
        f'Análisis generado por IA ({escape(meta["modelo"])}) con {escape(meta["periodo"])}, a las {escape(meta["hora"])}'
        f'{costo}{demo}. Puede equivocarse: no sustituye un análisis de laboratorio.</div>'
    )
