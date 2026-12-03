"""Dashboard Dash + Plotly Mapbox para el análisis de costos educativos internacionales.

Ejecutar:  python app.py   ->  http://127.0.0.1:8050
Opcional:  MAPBOX_TOKEN=pk.xxx python app.py   (habilita estilos propios de Mapbox)
"""
import os

import pandas as pd
from dash import Dash, Input, Output, State, dash_table, dcc, html

from src import dashboard_figures as figs
from src.dashboard_data import (
    CAT_COLS, NUM_COLS, aggregate_map, get_dataset, get_model, read_table,
)

df_all = get_dataset()
country_costs = read_table("country_costs.csv")
countries = sorted(df_all["Country"].unique())
levels = sorted(df_all["Level"].unique())
programs = sorted(df_all["Program"].unique())
cmin, cmax = int(df_all["Costo_Total"].min()), int(df_all["Costo_Total"].max())

app = Dash(
    __name__,
    title="IES · Costos de educación internacional",
    external_stylesheets=[
        "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css"
    ],
)
server = app.server  # para gunicorn: gunicorn app:server

CARD = {"background": "#fff", "borderRadius": "8px", "padding": "12px 16px",
        "boxShadow": "0 1px 3px rgba(0,0,0,.12)"}


def kpi(id_, label):
    return html.Div([html.Div(label, style={"fontSize": "12px", "color": "#666"}),
                     html.Div(id=id_, style={"fontSize": "24px", "fontWeight": 600})],
                    style={**CARD, "flex": 1})


def field(label, control):
    return html.Div([html.Label(label, style={"fontSize": "12px", "color": "#555"}), control],
                    style={"flex": 1, "minWidth": "180px"})


def methodology_card(title, items):
    return html.Div([
        html.H4(title, style={"marginTop": 0}),
        html.Ul([html.Li(item, style={"marginBottom": "8px"}) for item in items],
                style={"paddingLeft": "20px", "marginBottom": 0}),
    ], style={**CARD, "padding": "16px"})


filters = html.Div([
    field("País", dcc.Dropdown(countries, [], multi=True, id="f-country", placeholder="Todos")),
    field("Nivel", dcc.Dropdown(levels, [], multi=True, id="f-level", placeholder="Todos")),
    field("Programa", dcc.Dropdown(programs, [], multi=True, id="f-program", placeholder="Todos")),
    field("Costo total (USD)", dcc.RangeSlider(
        cmin, cmax, value=[cmin, cmax], id="f-cost", allowCross=False,
        marks={cmin: f"{cmin:,}", cmax: f"{cmax:,}"},
        tooltip={"placement": "bottom", "always_visible": False})),
], style={**CARD, "display": "flex", "gap": "16px", "flexWrap": "wrap", "margin": "12px 0"})

map_controls = html.Div([
    field("Agrupar por", dcc.RadioItems(
        [{"label": " Ciudad", "value": "city"}, {"label": " País", "value": "country"}],
        "city", id="m-level", inline=True)),
    field("Métrica (color y tamaño)", dcc.Dropdown(
        [{"label": v, "value": k} for k, v in figs.METRICS.items()],
        "Costo_Medio", id="m-metric", clearable=False)),
    field("Estilo de mapa", dcc.Dropdown(
        [{"label": k, "value": v} for k, v in figs.MAP_STYLES.items()],
        "carto-positron", id="m-style", clearable=False)),
], style={"display": "flex", "gap": "16px", "flexWrap": "wrap", "marginBottom": "8px"})

tab_map = html.Div([
    map_controls,
    html.Div([
        html.Div(dcc.Graph(id="map", config={"scrollZoom": True}), style={**CARD, "flex": 3, "padding": 0}),
        html.Div([html.H4("Detalle", style={"marginTop": 0}),
                  html.Div("Haz clic en un punto del mapa.", id="map-detail")],
                 style={**CARD, "flex": 1, "maxHeight": "620px", "overflowY": "auto"}),
    ], style={"display": "flex", "gap": "12px"}),
])

tab_analysis = html.Div([
    html.Div([dcc.Graph(id="g-countries"), dcc.Graph(id="g-level")],
             style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"}),
    html.Div([dcc.Graph(id="g-scatter"), dcc.Graph(id="g-programs")],
             style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"}),
    dcc.Graph(id="g-corr"),
])

tab_methodology = html.Div([
    html.P(
        "Resumen del proceso utilizado para analizar y estimar los costos de estudiar "
        "en el extranjero.",
        style={"color": "#555", "margin": "4px 0 0"},
    ),
    html.Div([
        methodology_card("1. Preparación de los datos", [
            "Se cargan y limpian los registros; los valores numéricos faltantes se "
            "completan con la mediana y los categóricos con “Desconocido”.",
            "El costo total se calcula en USD: matrícula y arriendo durante la duración "
            "del programa, seguro anual y tarifa de visa.",
        ]),
        methodology_card("2. Análisis exploratorio", [
            "Se calculan estadísticas descriptivas y correlaciones entre variables "
            "numéricas.",
            "Se comparan costos por país, programa y nivel, y se exploran con gráficos "
            "y el mapa interactivo.",
        ]),
        methodology_card("3. Predicción de costos", [
            "Las variables numéricas se escalan y las categóricas se codifican con "
            "OneHotEncoder; la evaluación usa una partición de entrenamiento y prueba "
            "de 80/20.",
            "Se comparan Ridge, Random Forest y Gradient Boosting con MAE, RMSE y R²; "
            "el modelo con mayor R² se utiliza en la predicción del dashboard.",
            "También se evalúa una red neuronal por separado, con capas densas y "
            "detención temprana.",
        ]),
        methodology_card("4. Segmentación", [
            "K-Means agrupa los registros según matrícula, arriendo, duración y costo "
            "total, después de escalar esas variables.",
            "Se prueban k=3, 5 y 7; el coeficiente Silhouette permite comparar la "
            "cohesión y separación de los grupos.",
        ]),
    ], style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(280px, 1fr))",
              "gap": "12px"}),
    html.Div([
        html.H4("Interpretación y alcance", style={"marginTop": 0}),
        html.P(
            "Un R² más alto indica que el modelo explica una mayor proporción de la "
            "variabilidad observada; MAE y RMSE expresan el tamaño del error en USD, "
            "por lo que valores menores son preferibles. Los costos extremos pueden "
            "influir en el ajuste y en las métricas: las predicciones deben leerse como "
            "estimaciones para los datos disponibles, no como garantías de costo.",
            style={"marginBottom": 0},
        ),
    ], style={**CARD, "padding": "16px"}),
], style={"display": "grid", "gap": "12px", "marginTop": "12px"})


def num_input(id_, label, value, step=1):
    return field(label, dcc.Input(id=id_, type="number", value=value, step=step, min=0,
                                  style={"width": "100%"}))


tab_models = html.Div([
    html.Div([dcc.Graph(figure=figs.model_bars(read_table("model_comparison.csv"))),
              dcc.Graph(figure=figs.cluster_bars(read_table("cluster_summary.csv")))],
             style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"}),
    html.Div([
        html.H4("Predicción del costo total", style={"marginTop": 0}),
        html.Div([
            field("País", dcc.Dropdown(countries, "USA", id="p-country", clearable=False)),
            field("Ciudad", dcc.Dropdown(id="p-city", clearable=False)),
            field("Universidad", dcc.Dropdown(id="p-uni", clearable=False)),
            field("Programa", dcc.Dropdown(programs, programs[0], id="p-program", clearable=False)),
            field("Nivel", dcc.Dropdown(levels, levels[0], id="p-level", clearable=False)),
        ], style={"display": "flex", "gap": "12px", "flexWrap": "wrap"}),
        html.Div([
            num_input("p-duration", "Duración (años)", 2),
            num_input("p-tuition", "Matrícula anual (USD)", 30000, 500),
            num_input("p-living", "Índice costo de vida", 70, 0.5),
            num_input("p-rent", "Arriendo mensual (USD)", 1500, 50),
            num_input("p-visa", "Visa (USD)", 250, 10),
            num_input("p-ins", "Seguro anual (USD)", 1000, 50),
            num_input("p-fx", "Tipo de cambio", 1.0, 0.01),
        ], style={"display": "flex", "gap": "12px", "flexWrap": "wrap", "marginTop": "8px"}),
        html.Button("Predecir", id="p-go", n_clicks=0,
                    style={"marginTop": "12px", "padding": "8px 18px"}),
        html.Div(id="p-result", style={"marginTop": "12px", "fontSize": "16px"}),
    ], style={**CARD, "marginTop": "12px"}),
])

tab_data = dash_table.DataTable(
    id="table", page_size=15, sort_action="native", filter_action="native",
    style_table={"overflowX": "auto"}, style_cell={"fontSize": "13px", "padding": "4px 8px"},
    style_header={"fontWeight": 600}, export_format="csv",
)

app.layout = html.Div([
    html.H2("Costos de educación internacional", style={"marginBottom": 0}),
    html.P("Análisis exploratorio, segmentación y modelado predictivo · Dash + Plotly Mapbox",
             style={"color": "#666"}),
    html.Details([
        html.Summary(
            "Acerca de la autoría de este Dashboard",
            style={"cursor": "pointer", "fontWeight": 600, "padding": "12px 16px"},
        ),
        html.Div([
            html.P(
                "Palabras Clave: · Investigación y visualización de datos · Modelado predictivo, Machine Learning · Análisis de costos educativos internacionales",
                 style={
                        "textAlign": "right",
                        "fontStyle": "italic",
                        "fontSize": "12px",
                        "color": "#6c757d"
                    }
                            ),
            html.P(
                "Explora los costos de estudiar en el extranjero mediante un mapa "
                "interactivo, análisis por país y programa, y modelos de predicción.",
                style={"margin": "0 0 8px"},
            ),
            html.P(
    "1. Explora los costos de estudiar en el extranjero: 907 programas, 71 países y 622 universidades. Incluye un mapa interactivo, análisis por país, nivel y programa, segmentación en 5 perfiles de costo, revisión de calidad de datos y predicción del costo total.",
    style={"margin": 0},
),

html.P(
    "Los filtros de país, nivel, programa y costo actualizan los indicadores, gráficos y la tabla de datos. La predicción (Random Forest) no depende de los filtros: se calcula con los datos que ingresas en la pestaña Modelos y predicción.",
    style={"margin": "8px 0 0 0"},
),

html.P(
    "Limitación: el costo total se calcula con matrícula, arriendo, seguro, visa y duración, que también son las variables del modelo; por eso su precisión es alta y no demuestra un patrón nuevo. Los modelos fallan más en los programas baratos y en PhD.",
    style={
        "margin": "8px 0 0 0",
        "fontStyle": "italic",
        "color": "#6c757d",
        "fontSize": "0.9rem",
    },
),
        ], style={"borderTop": "1px solid #dee2e6", "padding": "12px 16px"}),
    ], style={"background": "#fff", "border": "1px solid #dee2e6", "borderRadius": "6px",
              "boxShadow": "0 1px 3px rgba(0,0,0,.08)", "marginTop": "12px"}),
    filters,
    html.Div([kpi("k-n", "Programas"), kpi("k-uni", "Universidades"),
              kpi("k-cost", "Costo total medio"), kpi("k-tuition", "Matrícula media"),
              kpi("k-rent", "Arriendo medio / mes")],
             style={"display": "flex", "gap": "12px", "marginBottom": "12px"}),
    dcc.Tabs([
        dcc.Tab(tab_map, label="Mapa", style={"padding": "8px"}, selected_style={"padding": "8px"}),
        dcc.Tab(tab_analysis, label="Análisis"),
        dcc.Tab(tab_methodology, label="Metodología"),
        dcc.Tab(tab_models, label="Modelos y predicción"),
        dcc.Tab(tab_data, label="Datos"),
    ]),
    html.Footer([
        html.Div([
            "Autora: ",
            html.A([
                html.I(className="bi bi-github", **{"aria-hidden": "true"}),
                " María J. Carvajal",
            ], href="https://github.com/mjulianacarvajal", target="_blank",
               rel="noopener noreferrer"),
        ]),
        html.Div(
            html.A(
                "Presentación de Completamente Digital",
                href="https://docs.google.com/presentation/d/1rDj-HHfbBn_G0qhgDtu3JN1oVWXEBvVj/edit?slide=id.p1",
                target="_blank",
                rel="noopener noreferrer",
            ),
            style={"marginTop": "6px"},
        ),
    ], style={"color": "#666", "fontSize": "13px", "textAlign": "center",
              "padding": "16px 0 4px"}),
], style={"maxWidth": "1400px", "margin": "0 auto", "padding": "16px",
          "fontFamily": "system-ui, sans-serif", "background": "#f5f6f8"})


def filtered(countries_, levels_, programs_, cost):
    d = df_all
    if countries_:
        d = d[d["Country"].isin(countries_)]
    if levels_:
        d = d[d["Level"].isin(levels_)]
    if programs_:
        d = d[d["Program"].isin(programs_)]
    lo, hi = cost
    return d[d["Costo_Total"].between(lo, hi)]


FILTER_INPUTS = [Input("f-country", "value"), Input("f-level", "value"),
                 Input("f-program", "value"), Input("f-cost", "value")]


@app.callback(
    Output("k-n", "children"), Output("k-uni", "children"), Output("k-cost", "children"),
    Output("k-tuition", "children"), Output("k-rent", "children"), *FILTER_INPUTS)
def update_kpis(c, l, p, cost):
    d = filtered(c, l, p, cost)
    if d.empty:
        return ("0", "0", "–", "–", "–")
    return (f"{len(d):,}", f"{d['University'].nunique():,}", f"${d['Costo_Total'].mean():,.0f}",
            f"${d['Tuition_USD'].mean():,.0f}", f"${d['Rent_USD'].mean():,.0f}")


@app.callback(Output("map", "figure"), *FILTER_INPUTS,
              Input("m-level", "value"), Input("m-metric", "value"), Input("m-style", "value"))
def update_map(c, l, p, cost, level, metric, style):
    map_data = filtered(c, l, p, cost)
    agg = aggregate_map(map_data, level)
    countries_ = map_data["Country"].dropna().unique().tolist()
    return figs.cost_map(agg, metric, style, level, countries_, country_costs)


@app.callback(Output("map-detail", "children"), Input("map", "clickData"), *FILTER_INPUTS)
def map_detail(click, c, l, p, cost):
    if not click:
        return "Haz clic en un punto del mapa."
    country, city = click["points"][0]["customdata"][:2]
    d = filtered(c, l, p, cost)
    d = d[d["Country"] == country]
    if city != "Todo el país":
        d = d[d["City"] == city]
    if d.empty:
        return "Sin programas con los filtros actuales."
    rows = d.sort_values("Costo_Total", ascending=False)
    return [
        html.H5(f"{city}, {country}" if city != "Todo el país" else country, style={"margin": "0 0 4px"}),
        html.Div(f"{len(rows)} programas · costo medio ${rows['Costo_Total'].mean():,.0f}",
                 style={"color": "#666", "marginBottom": "8px"}),
        html.Ul([html.Li([html.B(r.University), f" — {r.Program} ({r.Level}): ${r.Costo_Total:,.0f}"])
                 for r in rows.head(25).itertuples()], style={"paddingLeft": "18px", "fontSize": "13px"}),
    ]


@app.callback(
    Output("g-countries", "figure"), Output("g-level", "figure"), Output("g-scatter", "figure"),
    Output("g-programs", "figure"), Output("g-corr", "figure"), *FILTER_INPUTS)
def update_analysis(c, l, p, cost):
    d = filtered(c, l, p, cost)
    if d.empty:
        e = figs._empty()
        return e, e, e, e, e
    return (figs.top_countries(d), figs.cost_by_level(d), figs.tuition_scatter(d),
            figs.top_programs(d), figs.correlation_heatmap(d))


@app.callback(Output("table", "data"), Output("table", "columns"), *FILTER_INPUTS)
def update_table(c, l, p, cost):
    d = filtered(c, l, p, cost).drop(columns=["lat", "lon"]).round(2)
    return d.to_dict("records"), [{"name": x, "id": x} for x in d.columns]


# ---- Predicción -----------------------------------------------------------
@app.callback(Output("p-city", "options"), Output("p-city", "value"), Input("p-country", "value"))
def pred_cities(country):
    cities = sorted(df_all.loc[df_all["Country"] == country, "City"].unique())
    return cities, cities[0] if cities else None


@app.callback(Output("p-uni", "options"), Output("p-uni", "value"),
              Input("p-country", "value"), Input("p-city", "value"))
def pred_unis(country, city):
    unis = sorted(df_all.loc[(df_all["Country"] == country) & (df_all["City"] == city),
                             "University"].unique())
    return unis, unis[0] if unis else None


@app.callback(Output("p-result", "children"), Input("p-go", "n_clicks"),
              State("p-country", "value"), State("p-city", "value"), State("p-uni", "value"),
              State("p-program", "value"), State("p-level", "value"), State("p-duration", "value"),
              State("p-tuition", "value"), State("p-living", "value"), State("p-rent", "value"),
              State("p-visa", "value"), State("p-ins", "value"), State("p-fx", "value"),
              prevent_initial_call=True)
def predict(_, country, city, uni, program, level, dur, tuition, living, rent, visa, ins, fx):
    vals = [dur, tuition, living, rent, visa, ins, fx]
    if any(v is None for v in vals) or None in (country, city, uni, program, level):
        return "Completa todos los campos."
    row = dict(zip(NUM_COLS, vals))
    row.update(dict(zip(CAT_COLS, [country, city, uni, program, level])))
    ml = float(get_model().predict(pd.DataFrame([row]))[0])
    formula = tuition * dur + rent * 12 * dur + ins * dur + visa  # misma fórmula que create_total_cost
    return [html.Div([html.B("Modelo ML: "), f"${ml:,.0f}"]),
            html.Div([html.B("Fórmula directa: "), f"${formula:,.0f}"],
                     style={"color": "#666", "fontSize": "14px"})]


if __name__ == "__main__":
    app.run(debug=os.getenv("DASH_DEBUG", "0") == "1",
            host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8050")))
