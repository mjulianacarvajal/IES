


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
- **Segmentación**: inercia y silueta para k = 2–8, segmentos k = 3, 5, 7 sobre el plano matrícula–costo y una proyección PCA, con el perfil de cada segmento.
- **Calidad de datos**: revisiones sobre el CSV crudo con la decisión tomada en cada una, valores atípicos, ceros válidos, concentración geográfica y limitaciones.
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


## Calidad de datos

`src/data_quality.py` se ejecuta sobre el CSV **crudo** (antes de imputar) y escribe `outputs/tables/data_quality_checks.csv` y `outputs/reports/data_quality.md`. Revisa dimensiones, columnas, nulos, duplicados (idénticos y por clave), tipos, rangos, matrícula = 0, valores atípicos (IQR × 1,5 sobre `Costo_Total`), escala de `Exchange_Rate`, consistencia de categorías, representatividad y cobertura geográfica. Cada hallazgo registra su decisión: los atípicos se marcan (`Atipico` en el dashboard), no se eliminan, y la matrícula 0 se conserva por ser un cero válido (países con universidades públicas sin matrícula).

## Segmentación

`src/clustering.py` (`compute_clusters`) estandariza matrícula, arriendo, duración y costo total, y calcula inercia y silueta para k = 2–8. Guarda `cluster_summary.csv`, `cluster_assignments.csv` y `cluster_profiles.csv`. El pipeline y el dashboard usan la misma función, así que las métricas siempre coinciden. La silueta de la presentación original (0,69 con k = 3) viene del notebook `CDatos`, que la calculó sin estandarizar, con `Total_Cost` = matrícula + arriendo y con valores graficados escritos a mano; los notebooks de modelos sí estandarizaban, igual que esta versión. Con las variables estandarizadas, k = 5 tiene la mayor silueta entre 3, 5 y 7 (≈ 0,43, moderada).

## Polígonos de países

`data/countries.geojson` contiene los polígonos (Natural Earth 1:50m, dominio público) de los 71 países del dataset, con `id` igual al nombre usado en el CSV, `ISO3` y `NE_name`. Sirve para mapas coropléticos (`locations="Country"`).

### Despliegue en Render

1. En [Render](https://render.com) crea un *Blueprint* desde este repositorio (usa `render.yaml`) o un *Web Service* manual con:
   - **Build Command:** `pip install -r requirements-deploy.txt`
   - **Start Command:** `gunicorn app:server --bind 0.0.0.0:$PORT --workers 1 --timeout 120`
   - **Variable:** `PYTHON_VERSION=3.12.7` (y, opcional, `MAPBOX_TOKEN`).
2. El plan gratuito se duerme tras unos minutos sin uso; la primera visita tarda ~1 minuto en despertar.
