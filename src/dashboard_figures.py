"""Figuras Plotly para el dashboard. Los mapas usan Plotly Mapbox."""
import os

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

MAPBOX_TOKEN = os.getenv("MAPBOX_TOKEN", "")

# Estilos que funcionan sin token + estilos propios de Mapbox si hay token.
FREE_STYLES = {
    "OpenStreetMap": "open-street-map",
    "Carto claro": "carto-positron",
    "Carto oscuro": "carto-darkmatter",
}
MAPBOX_STYLES = {
    "Mapbox calles": "streets",
    "Mapbox satélite": "satellite-streets",
    "Mapbox oscuro": "dark",
}
MAP_STYLES = {**FREE_STYLES, **(MAPBOX_STYLES if MAPBOX_TOKEN else {})}

METRICS = {
    "Costo_Medio": "Costo total medio (USD)",
    "Matricula_Media": "Matrícula media (USD)",
    "Arriendo_Medio": "Arriendo medio (USD/mes)",
    "Programas": "Número de programas",
}

TEMPLATE = "plotly_white"


def _empty(msg="Sin datos para los filtros seleccionados"):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=16))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(template=TEMPLATE)
    return fig


def cost_map(agg, metric, style, level):
    if agg.empty:
        return _empty()
    size = agg[metric].astype(float)
    # Escala de burbuja: radio 6-30 px, proporcional al valor.
    span = size.max() - size.min()
    norm = (size - size.min()) / span if span else size * 0 + 0.5
    fig = go.Figure(go.Scattermapbox(
        lat=agg["lat"], lon=agg["lon"], mode="markers",
        marker=dict(
            size=6 + norm * 24,
            color=agg[metric], colorscale="Viridis", showscale=True,
            colorbar=dict(title=METRICS[metric], thickness=12), opacity=0.8,
        ),
        customdata=np.stack([
            agg["Country"], agg["City"], agg["Costo_Medio"], agg["Matricula_Media"],
            agg["Arriendo_Medio"], agg["Programas"], agg["Universidades"],
        ], axis=-1),
        hovertemplate=(
            "<b>%{customdata[1]}</b>, %{customdata[0]}<br>"
            "Costo total medio: $%{customdata[2]:,.0f}<br>"
            "Matrícula media: $%{customdata[3]:,.0f}<br>"
            "Arriendo medio: $%{customdata[4]:,.0f}/mes<br>"
            "Programas: %{customdata[5]} · Universidades: %{customdata[6]}"
            "<extra></extra>"
        ),
    ))
    zoom = 1.2 if level == "country" else 1.0
    fig.update_layout(
        mapbox=dict(
            style=style, zoom=zoom,
            center=dict(lat=float(agg["lat"].mean()), lon=float(agg["lon"].mean())),
            accesstoken=MAPBOX_TOKEN or None,
        ),
        margin=dict(l=0, r=0, t=0, b=0), height=620, clickmode="event+select",
    )
    return fig


def top_countries(df, n=15):
    d = df.groupby("Country", as_index=False)["Costo_Total"].mean()
    d = d.nlargest(n, "Costo_Total").sort_values("Costo_Total")
    fig = px.bar(d, x="Costo_Total", y="Country", orientation="h", template=TEMPLATE,
                 labels={"Costo_Total": "Costo total medio (USD)", "Country": ""},
                 title=f"Top {n} países por costo total medio")
    return fig


def cost_by_level(df):
    return px.box(df, x="Level", y="Costo_Total", color="Level", template=TEMPLATE,
                  labels={"Costo_Total": "Costo total (USD)", "Level": "Nivel"},
                  title="Distribución del costo total por nivel").update_layout(showlegend=False)


def tuition_scatter(df):
    return px.scatter(df, x="Tuition_USD", y="Costo_Total", color="Level",
                      hover_data=["University", "Country", "Program"], opacity=0.7,
                      template=TEMPLATE,
                      labels={"Tuition_USD": "Matrícula anual (USD)",
                              "Costo_Total": "Costo total (USD)"},
                      title="Matrícula vs. costo total")


def top_programs(df, n=12):
    d = df.groupby("Program", as_index=False)["Costo_Total"].mean()
    d = d.nlargest(n, "Costo_Total").sort_values("Costo_Total")
    return px.bar(d, x="Costo_Total", y="Program", orientation="h", template=TEMPLATE,
                  labels={"Costo_Total": "Costo total medio (USD)", "Program": ""},
                  title=f"Top {n} programas por costo medio")


def correlation_heatmap(df):
    cols = ["Duration_Years", "Tuition_USD", "Living_Cost_Index", "Rent_USD",
            "Visa_Fee_USD", "Insurance_USD", "Exchange_Rate", "Costo_Total"]
    corr = df[cols].corr()
    return px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                     zmin=-1, zmax=1, template=TEMPLATE, aspect="auto",
                     title="Matriz de correlación")


def model_bars(models):
    if models.empty:
        return _empty("Ejecuta main.py para generar outputs/tables/model_comparison.csv")
    return px.bar(models, x="Model", y="R2", text_auto=".3f", template=TEMPLATE,
                  title="R² por modelo (conjunto de prueba)", range_y=[0, 1.05])


def cluster_bars(clusters):
    if clusters.empty:
        return _empty("Sin cluster_summary.csv")
    clusters = clusters.assign(Clusters=clusters["Clusters"].astype(str))
    return px.bar(clusters, x="Clusters", y="Silhouette", text_auto=".3f",
                  template=TEMPLATE, title="Silhouette por número de clusters (K-Means)")


# ---- Calidad de datos ------------------------------------------------------
def outlier_strip(df, threshold):
    d = df.assign(Clasificación=df["Atipico"].map({True: "Atípico", False: "Normal"}))
    fig = px.strip(d, x="Level", y="Costo_Total", color="Clasificación", stripmode="overlay", template=TEMPLATE,
                   color_discrete_map={"Normal": "#9aa5b1", "Atípico": "#d1495b"},
                   hover_data=["University", "Country", "Program"],
                   labels={"Costo_Total": "Costo total (USD)", "Level": "Nivel"},
                   title="Valores atípicos del costo total (IQR × 1,5 sobre todo el conjunto)")
    fig.add_hline(y=threshold, line_dash="dash", line_color="#d1495b",
                  annotation_text=f"Límite {threshold:,.0f}", annotation_position="top left")
    return fig


def zero_tuition_bar(details):
    d = details.get("zero_tuition_by_country")
    if d is None or d.empty:
        return _empty("No hay filas con matrícula 0")
    return px.bar(d.sort_values("Programas"), x="Programas", y="Country", orientation="h",
                  template=TEMPLATE, labels={"Country": ""},
                  title="Programas con matrícula 0 por país (ceros válidos)")


def country_share_bar(details):
    d = details["country_share"].sort_values("Participación")
    return px.bar(d, x="Participación", y="País", orientation="h", template=TEMPLATE,
                  title="Concentración geográfica: 10 países con más filas").update_xaxes(tickformat=".0%")


# ---- Segmentación ----------------------------------------------------------
def cluster_metrics(metrics, segment_ks):
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Inercia (codo)", "Coeficiente de silueta"))
    for col, name, color in ((1, "Inertia", "#3d5a80"), (2, "Silhouette", "#2a9d8f")):
        fig.add_trace(go.Scatter(x=metrics["Clusters"], y=metrics[name], mode="lines+markers",
                                 line=dict(color=color), showlegend=False), row=1, col=col)
        sel = metrics[metrics["Clusters"].isin(segment_ks)]
        fig.add_trace(go.Scatter(x=sel["Clusters"], y=sel[name], mode="markers",
                                 marker=dict(size=12, color="#e9724c", symbol="diamond"),
                                 name="k comparados (3, 5, 7)", showlegend=(col == 1)), row=1, col=col)
    fig.update_xaxes(title_text="Número de clusters (k)", dtick=1)
    fig.update_layout(template=TEMPLATE, height=360, margin=dict(t=50, b=40))
    return fig


def _cat(df, k):
    return df.assign(Segmento=df[f"Cluster_k{k}"].astype(str))


def cluster_scatter(df, k):
    if df.empty:
        return _empty()
    return px.scatter(_cat(df, k).sort_values("Segmento"), x="Tuition_USD", y="Costo_Total", color="Segmento",
                      hover_data=["University", "Country", "Program", "Level"], opacity=0.75,
                      template=TEMPLATE,
                      labels={"Tuition_USD": "Matrícula anual (USD)", "Costo_Total": "Costo total (USD)"},
                      title=f"Segmentos (k={k}) en matrícula vs. costo total")


def cluster_pca(df, k, var=(None, None)):
    if df.empty:
        return _empty()
    lab = lambda i: f"PC{i + 1}" + (f" ({var[i]:.0%})" if var[i] else "")
    return px.scatter(_cat(df, k).sort_values("Segmento"), x="PC1", y="PC2", color="Segmento",
                      hover_data=["University", "Country", "Program"], opacity=0.75, template=TEMPLATE,
                      labels={"PC1": lab(0), "PC2": lab(1)},
                      title=f"Proyección PCA de las 4 variables estandarizadas (k={k})")


def cluster_level_bars(df, k):
    if df.empty:
        return _empty()
    d = _cat(df, k).groupby(["Segmento", "Level"]).size().reset_index(name="Programas")
    return px.bar(d, x="Segmento", y="Programas", color="Level", barmode="stack", template=TEMPLATE,
                  title=f"Composición por nivel de cada segmento (k={k})").update_layout(
        legend=dict(orientation="h", y=-0.2, title_text=""))
