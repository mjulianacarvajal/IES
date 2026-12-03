"""Dashboard Dash + Plotly Mapbox para el análisis de costos educativos internacionales.

Ejecutar:  python app.py   ->  http://127.0.0.1:8050
Opcional:  MAPBOX_TOKEN=pk.xxx python app.py   (habilita estilos propios de Mapbox)
"""
import os

import pandas as pd
from dash import Dash, Input, Output, State, dash_table, dcc, html

from src import dashboard_figures as figs
from src.clustering import K_SEGMENTS, cluster_profile
from src.dashboard_data import (
    CAT_COLS, NUM_COLS, aggregate_map, get_clusters, get_dataset, get_model, get_quality, read_table,
)

df_all = get_dataset()
countries = sorted(df_all["Country"].unique())
levels = sorted(df_all["Level"].unique())
programs = sorted(df_all["Program"].unique())
cmin, cmax = int(df_all["Costo_Total"].min()), int(df_all["Costo_Total"].max())
cluster_metrics, _, best_k = get_clusters()
quality_checks, quality_details = get_quality()

app = Dash(__name__, title="IES · Costos de educación internacional")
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

STATUS_STYLE = [
    {"if": {"filter_query": '{Estado} = "OK"'}, "backgroundColor": "#e6f4ea", "color": "#1e6b34"},
    {"if": {"filter_query": '{Estado} = "INFO"'}, "backgroundColor": "#e8f0fe", "color": "#1a4fa0"},
    {"if": {"filter_query": '{Estado} = "ATENCIÓN"'}, "backgroundColor": "#fff4e0", "color": "#8a5200"},
    {"if": {"filter_query": '{Estado} = "ERROR"'}, "backgroundColor": "#fde7e9", "color": "#a4262c"},
]

LIMITATIONS = [
    "Representatividad: el dataset concentra cerca del 40 % de las filas en 5 países; los promedios "
    "de países con pocas filas son poco fiables y los resultados no deben generalizarse.",
    "Costo_Total es una variable derivada de matrícula, duración, arriendo, seguro y visa. Un modelo que "
    "usa esos mismos insumos reproduce la fórmula: su R² (≈0,99 con Random Forest) no demuestra un patrón "
    "descubierto. Un objetivo informativo sería, por ejemplo, predecir la matrícula sin usar el costo total.",
    "Los valores atípicos se marcan pero no se eliminan. Hay atípicos de pregrado y de PhD; conviene "
    "reportar los resultados con y sin ellos.",
    "Las combinaciones repetidas de universidad-programa-nivel difieren en costos: se conservan, pero "
    "conviene promediarlas antes de comparar universidades.",
    "La silueta de la presentación original (0,69 con k = 3) se calculó sin estandarizar y con otra "
    "definición de 'Total_Cost' (matrícula + arriendo). Aquí las variables se estandarizan y el costo total "
    "tiene una sola definición, por eso las conclusiones de clustering difieren.",
]

tab_quality = html.Div([
    html.Div([
        html.H4("Revisiones sobre los datos crudos", style={"marginTop": 0}),
        html.Div("Se ejecutan antes de imputar o transformar. Cada hallazgo indica la decisión tomada; "
                 "nada se elimina en silencio.", style={"color": "#666", "marginBottom": "8px"}),
        dash_table.DataTable(
            data=quality_checks.to_dict("records"),
            columns=[{"name": c, "id": c} for c in quality_checks.columns],
            style_cell={"textAlign": "left", "whiteSpace": "normal", "height": "auto",
                        "fontSize": "13px", "padding": "6px 8px"},
            style_cell_conditional=[{"if": {"column_id": "Revisión"}, "width": "16%", "fontWeight": 600},
                                    {"if": {"column_id": "Estado"}, "width": "8%"}],
            style_data_conditional=STATUS_STYLE, style_header={"fontWeight": 600}),
    ], style=CARD),
    html.Div([
        dcc.Graph(figure=figs.outlier_strip(df_all, quality_details["outlier_threshold"])),
        html.Div([dcc.Graph(figure=figs.zero_tuition_bar(quality_details)),
                  dcc.Graph(figure=figs.country_share_bar(quality_details))],
                 style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"}),
    ], style={"marginTop": "12px"}),
    html.Div([html.H4("Limitaciones", style={"marginTop": 0}),
              html.Ul([html.Li(t, style={"marginBottom": "6px"}) for t in LIMITATIONS])],
             style={**CARD, "marginTop": "12px"}),
])

sil = cluster_metrics.set_index("Clusters")["Silhouette"]
tab_segments = html.Div([
    html.Div([
        html.H4("Segmentación K-Means (variables estandarizadas)", style={"marginTop": 0}),
        html.P(f"Variables: matrícula, arriendo, duración y costo total, estandarizadas. Entre k = 3, 5 y 7 "
               f"la mayor silueta es k = {best_k} ({sil[best_k]:.2f}); el máximo de toda la curva es "
               f"k = {int(sil.idxmax())} ({sil.max():.2f}). Una silueta por debajo de 0,5 indica una estructura "
               f"de grupos débil a moderada: los segmentos describen perfiles de costo, no grupos naturales nítidos."),
        dcc.Graph(figure=figs.cluster_metrics(cluster_metrics, K_SEGMENTS)),
    ], style=CARD),
    html.Div([
        field("Segmentación a explorar (k)", dcc.RadioItems(
            [{"label": f" k = {k}", "value": k} for k in K_SEGMENTS], best_k, id="s-k", inline=True)),
    ], style={"margin": "12px 0 4px"}),
    html.Div([dcc.Graph(id="s-scatter"), dcc.Graph(id="s-pca")],
             style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"}),
    html.Div([
        html.Div([html.H4("Perfil de cada segmento", style={"marginTop": 0}),
                  dash_table.DataTable(id="s-profile", style_cell={"fontSize": "13px", "padding": "4px 8px"},
                                       style_header={"fontWeight": 600})], style={**CARD, "flex": 1}),
        html.Div(dcc.Graph(id="s-levels"), style={**CARD, "flex": 1, "padding": 0}),
    ], style={"display": "flex", "gap": "12px", "marginTop": "12px"}),
])

app.layout = html.Div([
    html.H2("Costos de educación internacional", style={"marginBottom": 0}),
    html.Div("Análisis exploratorio, segmentación y modelado predictivo · Dash + Plotly Mapbox",
             style={"color": "#666"}),
    filters,
    html.Div([kpi("k-n", "Programas"), kpi("k-uni", "Universidades"),
              kpi("k-cost", "Costo total medio"), kpi("k-tuition", "Matrícula media"),
              kpi("k-rent", "Arriendo medio / mes")],
             style={"display": "flex", "gap": "12px", "marginBottom": "12px"}),
    dcc.Tabs([
        dcc.Tab(tab_map, label="Mapa", style={"padding": "8px"}, selected_style={"padding": "8px"}),
        dcc.Tab(tab_analysis, label="Análisis"),
        dcc.Tab(tab_segments, label="Segmentación"),
        dcc.Tab(tab_models, label="Modelos y predicción"),
        dcc.Tab(tab_quality, label="Calidad de datos"),
        dcc.Tab(tab_data, label="Datos"),
    ]),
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
    agg = aggregate_map(filtered(c, l, p, cost), level)
    return figs.cost_map(agg, metric, style, level)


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


@app.callback(
    Output("s-scatter", "figure"), Output("s-pca", "figure"), Output("s-levels", "figure"),
    Output("s-profile", "data"), Output("s-profile", "columns"),
    Input("s-k", "value"), *FILTER_INPUTS)
def update_segments(k, c, l, p, cost):
    d = filtered(c, l, p, cost)
    if d.empty:
        e = figs._empty()
        return e, e, e, [], []
    prof = cluster_profile(d, d, k)
    names = {"Cluster": "Segmento", "Programas": "Programas", "Matricula_Media": "Matrícula media",
             "Arriendo_Medio": "Arriendo medio", "Duracion_Media": "Duración (años)",
             "Costo_Total_Medio": "Costo total medio"}
    return (figs.cluster_scatter(d, k), figs.cluster_pca(d, k, df_all.attrs.get("pca_variance", (None, None))),
            figs.cluster_level_bars(d, k), prof.to_dict("records"),
            [{"name": names[c_], "id": c_} for c_ in prof.columns])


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
