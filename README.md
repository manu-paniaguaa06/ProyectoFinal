# HYDRA AI

Monitoreo de calidad del agua en tiempo real, comparado contra la norma mexicana.

Proyecto final · Tecnológico de Monterrey · Diciembre de 2026

## Equipo

| Integrante | Matrícula |
|---|---|
| Jose Manuel Paniagua Amate | A01715208 |
| Sebastian Villegas Olaya | A01714719 |
| Valeria Rodríguez Jiménez | A01714375 |
| Edwin Arturo Salgado Santana | A00842140 |

## Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Booklet del proyecto | [`docs/booklet/HYDRA_AI_Booklet.pdf`](docs/booklet/HYDRA_AI_Booklet.pdf) |
| Presentación final (la última filmina identifica al equipo) | [`presentacion/HYDRA AI · Propuesta de piloto.pdf`](<presentacion/HYDRA AI · Propuesta de piloto.pdf>) |
| Video del prototipo funcionando | [`videos/`](videos/) |
| Programa del robot (ESP32) | [`robot_4_sensores_supabase.ino`](robot_4_sensores_supabase.ino) |
| Diagrama de conexiones del protoboard | [`docs/diagrama_conexiones.pdf`](docs/diagrama_conexiones.pdf) y [`.png`](docs/diagrama_conexiones.png) |
| Panel web: página principal | [`Dashboard.py`](Dashboard.py) |
| Panel web: conexión a Supabase, conversión de lecturas y datos de demostración | [`datos.py`](datos.py) |
| Panel web: límites de cada norma y calibración de los sensores | [`normas.py`](normas.py) |
| Panel web: análisis con IA (Claude) | [`analisis_ia.py`](analisis_ia.py) |
| Panel web: colores y estilos | [`estilo.py`](estilo.py) |
| Capturas del panel | [`imagenes/`](imagenes/) |
| Dependencias y configuración | [`requirements.txt`](requirements.txt), [`.env.example`](.env.example), [`.streamlit/config.toml`](.streamlit/config.toml) |
| Script que genera el Booklet, el diagrama y la filmina del equipo | [`docs/fuentes/generar_documentos.py`](docs/fuentes/generar_documentos.py) |

Pendiente: las hojas de datos del ESP32 y de los sensores van en `docs/hojas_de_datos/`.

## Qué hace

Un ESP32 con cuatro sensores mide pH, temperatura, turbidez y conductividad cada 60 segundos y manda la lectura por WiFi a una función en Supabase, que valida la clave del dispositivo y la guarda en PostgreSQL. El panel, hecho en Streamlit, compara cada lectura con los límites de la norma mexicana según el uso que se le vaya a dar al agua (consumo humano, descarga de aguas residuales o riego agrícola) y la marca como dentro de norma, precaución o fuera de norma.

También tiene un botón de "Analizar con IA" que usa Claude para dar un resumen del periodo y algunas recomendaciones.

Es una alerta temprana: no sustituye el análisis de un laboratorio acreditado.

## Conexiones del robot

El prototipo está armado en protoboard. Detalle en el [diagrama de conexiones](docs/diagrama_conexiones.pdf).

| Sensor | Pin del ESP32 |
|---|---|
| Temperatura DS18B20 (OneWire, pull-up de 4.7 kΩ a 3V3) | GPIO 4 |
| Módulo de pH (salida analógica) | GPIO 34 |
| Turbidez (salida analógica) | GPIO 35 |
| Conductividad, Gravity TDS (salida analógica) | GPIO 33 |

## Cómo cargar el programa del robot

1. Instalar Arduino IDE con el soporte para tarjetas ESP32 y las librerías OneWire y DallasTemperature.
2. Abrir `robot_4_sensores_supabase.ino` y poner los datos propios: red WiFi, `API_URL` de la función de Supabase, `DEVICE_API_KEY` y `DEVICE_ID`.
3. Cargarlo al ESP32 y abrir el monitor serie a 115200 baudios: cada 60 segundos imprime las mediciones y si se mandaron a Supabase.

## Cómo correr el panel

Se necesita Python 3.10 o más reciente.

1. Crear el entorno e instalar dependencias:

   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Copiar `.env.example` como `.env` y llenar los datos de Supabase y la clave de Anthropic.

3. Correr el tablero:

   ```
   streamlit run Dashboard.py
   ```

   Se abre en http://localhost:8501

Si el robot no está conectado se puede activar "Datos de demostración" en la barra lateral para ver el tablero con lecturas simuladas.

El `.env` de este repositorio solo trae la URL y la llave publicable de Supabase, que está hecha para ser pública. La clave de Anthropic se pone solo en la copia local y nunca se sube.

## Cómo regenerar los documentos

El Booklet, el diagrama y la filmina del equipo salen de un script. Para corregir un texto, se edita `docs/fuentes/generar_documentos.py` y se corre desde la raíz del repositorio (en Windows, por las fuentes):

```
pip install reportlab pymupdf pillow
python docs/fuentes/generar_documentos.py
```
