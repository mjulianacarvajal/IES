"""Genera data/city_coordinates.csv (Country, City, lat, lon) sin servicios externos.

Usa geonamescache (offline). Se ejecuta una sola vez; la app Dash solo lee el CSV.
Uso:  python scripts/build_city_coordinates.py
"""
import unicodedata
from pathlib import Path

import geonamescache
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "International_Education_Costs.csv"
OUT = BASE / "data" / "city_coordinates.csv"

COUNTRY_ALIASES = {
    "USA": "US", "UK": "GB", "UAE": "AE", "Russia": "RU",
    "South Korea": "KR", "Czech Republic": "CZ", "Hong Kong": "HK",
    "Taiwan": "TW", "Iran": "IR", "Vietnam": "VN", "Netherlands": "NL",
}

# "Ciudades" del dataset que en realidad son campus/regiones y no existen en geonames.
MANUAL = {
    ("Canada", "London ON"): (42.9849, -81.2453),
    ("USA", "Urbana-Champaign"): (40.1106, -88.2073),
    ("UK", "Sussex"): (50.8670, -0.0870),
    ("UK", "Essex"): (51.8774, 0.9470),
    ("UK", "Surrey"): (51.2433, -0.5895),
    ("UK", "Kent"): (51.2975, 1.0690),
    ("UK", "Strathclyde"): (55.8621, -4.2425),
    ("UK", "Heriot-Watt"): (55.9091, -3.3194),
    ("UK", "Brunel"): (51.5329, -0.4723),
    ("UK", "Queen Mary"): (51.5240, -0.0404),
    ("UK", "Royal Holloway"): (51.4259, -0.5600),
    ("UK", "Ulster"): (54.5973, -5.9301),
    ("UK", "Northumbria"): (54.9747, -1.6073),
    ("UK", "Oxford Brookes"): (51.7554, -1.2227),
    ("UK", "De Montfort"): (52.6296, -1.1389),
    ("Luxembourg", "Belval"): (49.5035, 5.9475),
    ("Dominican Republic", "San Pedro"): (18.4539, -69.3086),
    ("Bahrain", "Sakhir"): (26.0310, 50.5110),
    ("Saudi Arabia", "Al-Ahsa"): (25.3830, 49.5870),
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return s.lower().strip()


def main():
    df = pd.read_csv(DATA)
    df.columns = df.columns.str.strip()
    gc = geonamescache.GeonamesCache(min_city_population=500)
    countries = gc.get_countries()
    name_to_iso = {norm(v["name"]): k for k, v in countries.items()}
    name_to_iso.update({norm(k): v for k, v in COUNTRY_ALIASES.items()})

    index = {}
    for c in gc.get_cities().values():
        names = {norm(c["name"])} | {norm(a) for a in c.get("alternatenames", []) if a}
        for n in names:
            key = (c["countrycode"], n)
            if key not in index or c["population"] > index[key]["population"]:
                index[key] = c

    rows, missing = [], []
    for country, city in df[["Country", "City"]].drop_duplicates().itertuples(index=False):
        iso = name_to_iso.get(norm(country))
        hit = index.get((iso, norm(city)))
        if (country, city) in MANUAL:
            lat, lon = MANUAL[(country, city)]
            rows.append((country, city, lat, lon))
        elif hit:
            rows.append((country, city, hit["latitude"], hit["longitude"]))
        else:
            missing.append((country, city))

    pd.DataFrame(rows, columns=["Country", "City", "lat", "lon"]).to_csv(OUT, index=False)
    print(f"Ciudades ubicadas: {len(rows)} | sin coordenadas: {len(missing)}")
    for m in missing:
        print("  sin match:", m)


if __name__ == "__main__":
    main()
