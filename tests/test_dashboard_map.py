import pandas as pd

from src.dashboard_figures import cost_map


def test_cost_map_draws_matching_country_geojson_at_half_opacity():
    aggregated = pd.DataFrame({
        "Country": ["Canada", "Brazil"],
        "City": ["Toronto", "Sao Paulo"],
        "Costo_Medio": [10000, 20000],
        "Matricula_Media": [7000, 12000],
        "Arriendo_Medio": [1500, 1000],
        "Programas": [1, 1],
        "Universidades": [1, 1],
        "lat": [43.65, -23.55],
        "lon": [-79.38, -46.63],
    })
    country_costs = pd.DataFrame({
        "Country": ["Canada", "Brazil", "Mexico"],
        "Costo_Total": [135168.55, 20438.75, 200000.0],
    })

    figure = cost_map(
        aggregated, "Costo_Medio", "carto-positron", "city",
        ["Canada", "Brazil"], country_costs,
    )

    country_layer, city_markers = figure.data
    assert country_layer.type == "choroplethmapbox"
    assert set(country_layer.locations) == {"Canada", "Brazil"}
    assert dict(zip(country_layer.locations, country_layer.z)) == {
        "Canada": 135168.55,
        "Brazil": 20438.75,
    }
    assert country_layer.zmin == 20438.75
    assert country_layer.zmax == 200000.0
    assert country_layer.colorscale
    assert country_layer.marker.opacity == 0.5
    assert city_markers.type == "scattermapbox"
