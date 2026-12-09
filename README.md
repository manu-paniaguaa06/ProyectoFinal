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
| Diagrama de conexiones del prototipo en protoboard | [`docs/diagrama_conexiones.pdf`](docs/diagrama_conexiones.pdf) y [`.png`](docs/diagrama_conexiones.png) |
| Diseño V1.0 para PCB: diagrama de cableado | [`docs/pcb/HYDRA_AI_diagrama_cableado_V1.0.pdf`](docs/pcb/HYDRA_AI_diagrama_cableado_V1.0.pdf) y [`.png`](docs/pcb/HYDRA_AI_diagrama_cableado_V1.0.png) |
| Diseño V1.0 para PCB: esquemático electrónico | [`docs/pcb/HYDRA_AI_esquematico_V1.0.pdf`](docs/pcb/HYDRA_AI_esquematico_V1.0.pdf) y [`.png`](docs/pcb/HYDRA_AI_esquematico_V1.0.png) |
| Diseño V1.0 para PCB: lista de conexiones y de materiales | [`docs/pcb/HYDRA_AI_netlist_V1.0.csv`](docs/pcb/HYDRA_AI_netlist_V1.0.csv), [`docs/pcb/HYDRA_AI_BOM_V1.0.csv`](docs/pcb/HYDRA_AI_BOM_V1.0.csv) |
| Panel web: página principal | [`Dashboard.py`](Dashboard.py) |
| Panel web: conexión a Supabase, conversión de lecturas y datos de demostración | [`datos.py`](datos.py) |
| Panel web: límites de cada norma y calibración de los sensores | [`normas.py`](normas.py) |
| Panel web: análisis con IA (Claude) | [`analisis_ia.py`](analisis_ia.py) |
| Panel web: colores y estilos | [`estilo.py`](estilo.py) |
| Capturas del panel | [`imagenes/`](imagenes/) |
| Dependencias y configuración | [`requirements.txt`](requirements.txt), [`.env.example`](.env.example), [`.streamlit/config.toml`](.streamlit/config.toml) |
| Script que genera el Booklet, el diagrama del protoboard y la filmina del equipo | [`docs/fuentes/generar_documentos.py`](docs/fuentes/generar_documentos.py) |
| Script que genera y verifica el diseño V1.0 | [`docs/fuentes/generar_diseno_v1.py`](docs/fuentes/generar_diseno_v1.py), con la lista única de conexiones en [`docs/fuentes/redes_v1.py`](docs/fuentes/redes_v1.py) |

Pendiente: las hojas de datos del ESP32 y de los sensores van en `docs/hojas_de_datos/`.

## Qué hace

Un ESP32 con cuatro sensores mide pH, temperatura, turbidez y conductividad cada 60 segundos y manda la lectura por WiFi a una función en Supabase, que valida la clave del dispositivo y la guarda en PostgreSQL. El panel, hecho en Streamlit, compara cada lectura con los límites de la norma mexicana según el uso que se le vaya a dar al agua (consumo humano, descarga de aguas residuales o riego agrícola) y la marca como dentro de norma, precaución o fuera de norma.

También tiene un botón de "Analizar con IA" que usa Claude para dar un resumen del periodo y algunas recomendaciones.

Es una alerta temprana: no sustituye el análisis de un laboratorio acreditado.

## Conexiones del robot

El prototipo que funciona hoy está armado en protoboard. Detalle en el [diagrama de conexiones](docs/diagrama_conexiones.pdf).

| Componente | Modelo | Pin del ESP32 |
|---|---|---|
| Tarjeta | ESP32 NodeMCU (ESP32-WROOM-32), WiFi y Bluetooth 4.2 | — |
| Temperatura (OneWire, pull-up de 4.7 kΩ a 3V3) | DS18B20 impermeable, cable de 1 m | GPIO 4 |
| pH (salida analógica) | PH014 genérico con electrodo | GPIO 34 |
| Turbidez (salida analógica; pines GND, OUT, VCC) | Módulo de 3.3 a 5 V, 40 mA | GPIO 35 |
| Conductividad (salida analógica) | TDS Solviora | GPIO 33 |

## Diseño V1.0 para PCB

Siguiente versión, todavía sin armar: el ESP32 al centro de dos placas perforadas, con el controlador TB6612FNG y dos motores, tres LEDs de estado, un pulsador, un DHT11 opcional y un divisor 10 kΩ / 15 kΩ con capacitor de 100 nF en cada entrada analógica. El diagrama de cableado y el esquemático salen de la misma lista de conexiones, y `generar_diseno_v1.py` se detiene si alguno de los dos dibujos no coincide con ella.

Diferencias con el prototipo actual que el firmware tiene que absorber al pasar a esta placa:

- La turbidez pasa de GPIO 35 a GPIO 32.
- Con los divisores, el ESP32 ve el 60 % del voltaje del sensor: hay que multiplicar las lecturas por 1.667 o volver a calibrar pH y turbidez.
- Los motores, los LEDs, el pulsador y el DHT11 todavía no tienen código.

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

Todo sale de dos scripts. Para corregir un texto o una conexión, se edita el script y se corre desde la raíz del repositorio (en Windows, por las fuentes). Primero el diseño V1.0, porque el Booklet usa sus imágenes:

```
pip install reportlab pymupdf pillow
python docs/fuentes/generar_diseno_v1.py
python docs/fuentes/generar_documentos.py
```
