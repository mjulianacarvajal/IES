"""Figuras Plotly para el dashboard. Los mapas usan Plotly Mapbox."""
import os

import numpy as np
import plotly.express as px
import plotly.graph_objects as go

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
