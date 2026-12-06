# Dashboard de calidad del agua

Tablero hecho en Streamlit para ver las lecturas del robot que mide el agua: pH, temperatura, turbidez y conductividad. Los datos se guardan en Supabase y el tablero los compara con los límites de la norma mexicana según el uso que se le vaya a dar al agua (consumo humano, descarga de aguas residuales o riego agrícola). CONAGUA

También tiene un botón de "Analizar con IA" que usa Claude para dar un resumen del periodo y algunas recomendaciones.

## Archivos

- `Dashboard.py`: la página principal.
- `datos.py`: conexión a Supabase y conversión de las lecturas de los sensores.
- `normas.py`: límites de cada parámetro y calibración de los sensores.
- `analisis_ia.py`: el análisis con Claude.
- `estilo.py`: colores y estilos.

## Cómo correrlo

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

No subir el `.env` a ningún lado, ahí van las claves.
