


# International Education Costs Analysis
Descripción:
Proyecto de análisis exploratorio, segmentación y modelado predictivo sobre costos internacionales de educación superior utilizando Python, Scikit-Learn, TensorFlow y Keras.


---

Este proyecto tiene como objetivo analizar los factores que influyen en el costo total de estudiar en instituciones internacionales y construir modelos capaces de predecir dicho costo a partir de variables académicas, económicas y geográficas.

El flujo de trabajo implementa:

    Limpieza y validación de datos
    Ingeniería de variables
    Análisis exploratorio (EDA)
    Visualización estadística
    Segmentación mediante K-Means
    Modelos de Machine Learning
    Redes Neuronales con TensorFlow/Keras
    Generación automática de reportes
    Exportación de resultados para Power BI y Excel

---

# Dataset

El proyecto utiliza el archivo:

data/International_Education_Costs.csv extraido de https://www.kaggle.com/datasets/shujahbutt/international-education-costs/data

Adjunta la siguiente diapositiva

https://docs.google.com/presentation/d/1rDj-HHfbBn_G0qhgDtu3JN1oVWXEBvVj/edit?usp=drive_link&ouid=111850436001204755166&rtpof=true&sd=true


---

# Dashboard interactivo (Dash + Plotly Mapbox)

La app `app.py` integra los resultados del pipeline en un dashboard web:

- **Mapa** (Plotly Mapbox): ciudades o países coloreados y dimensionados por costo total, matrícula, arriendo o número de programas; clic en un punto para ver sus universidades.
- **Análisis**: top de países y programas, distribución por nivel, matrícula vs. costo total y matriz de correlación.
- **Modelos y predicción**: comparación de modelos, silhouette de K-Means y calculadora de costo total con el mejor modelo guardado.
- **Datos**: tabla filtrable y exportable.

Todos los filtros (país, nivel, programa, rango de costo) actualizan KPIs, mapa, gráficos y tabla.

## Ejecución

```bash
pip install -r requirements.txt
python main.py        # opcional: regenera outputs/ (tablas, modelos, reportes)
python app.py         # http://127.0.0.1:8050
```

Producción: `gunicorn app:server`.

Variables de entorno opcionales: `MAPBOX_TOKEN` (habilita estilos propios de Mapbox; sin token se usan OpenStreetMap y Carto), `HOST`, `PORT`, `DASH_DEBUG=1`.

## Coordenadas

El dataset no trae latitud/longitud. `data/city_coordinates.csv` se genera con `python scripts/build_city_coordinates.py` (offline, usando `geonamescache`; 19 "ciudades" que son campus o regiones, como Sussex o Belval, están fijadas a mano en el script).

## Nota sobre Plotly

Se fija `plotly<7` porque Plotly 7 eliminó las trazas Mapbox (`scatter_mapbox`) en favor de MapLibre (`scatter_map`). Migrar implica cambiar `go.Scattermapbox` por `go.Scattermap` y `mapbox=` por `map=` en `src/dashboard_figures.py`.

## Despliegue en Render

1. En [Render](https://render.com) crea un *Blueprint* desde este repositorio (usa `render.yaml`) o un *Web Service* manual con:
   - **Branch:** `main`
   - **Build Command:** `pip install -r requirements-deploy.txt`
   - **Start Command:** `gunicorn app:server --bind 0.0.0.0:$PORT --workers 1 --timeout 120`
   - **Variable:** `PYTHON_VERSION=3.12.7` (y, opcional, `MAPBOX_TOKEN`).
2. `requirements-deploy.txt` instala solo lo que necesita el dashboard; `requirements.txt` incluye además las dependencias del pipeline completo.
3. El plan gratuito se duerme tras unos minutos sin uso; la primera visita tarda ~1 minuto en despertar.
