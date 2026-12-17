"""Feature engineering: turn raw district counts into comparable rates.

Raw counts (schools, factories, phones...) mostly measure district size, so every
indicator is normalised by population (Census 2011, ages 7+) or by area.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ANOMALIES = Path(__file__).resolve().parent.parent / "data" / "source_anomalies.csv"

PARAMETERS = ["agriculture", "education", "healthcare", "industry_economy", "road_transport",
              "digital_connectivity", "human_capital", "energy_environment", "public_amenities"]


def _div(a, b, scale=1.0):
    out = a / b.replace(0, np.nan) * scale
    return out.replace([np.inf, -np.inf], np.nan)


def load(path):
    return pd.read_csv(path)


def build_features(df, drop_anomalies=True):
    """Raw columns -> indicators. With drop_anomalies, values that the yearbook prints but that cannot be right
    (data/source_anomalies.csv, made by pipeline/find_anomalies.py) are left blank, so impute() estimates them."""
    d = df.copy()
    # Population proxy: Census-2011 population aged 7+ = literates / literacy rate
    # Population: the report's own projection for that year (table 2.12); 2011-Census proxy only as a fallback
    census7 = _div(d["literates_total_2011"], d["literacy_rate_total_2011"] / 100)
    pop = d["projected_population"].fillna(census7 * 1.25) if "projected_population" in d else census7
    area_100km2 = d["geographical_area_ha"] / 10000  # 1 sq km = 100 ha -> 100 sq km = 10,000 ha
    enrol = d[["lower_primary_enrolment", "higher_primary_enrolment", "high_school_enrolment"]].sum(axis=1, min_count=1)

    # (column, parameter, higher_is_better)
    f = {}
    def add(name, series, param, higher=True):
        f[name] = (series, param, higher)

    # Agriculture
    add("irrigated_share_pct", d["net_irrigated_share_of_net_sown_pct"], "agriculture")
    add("cropping_intensity_pct", d["cropping_intensity_pct"], "agriculture")
    add("foodgrain_yield_t_per_ha", _div(d["foodgrains_production_t"], d["net_sown_area_ha"]), "agriculture")
    add("milk_kg_per_person", _div(d["milk_production"], pop, 1e6), "agriculture")  # thousand tonnes -> kg
    # Education
    add("school_enrolment_per_1000", _div(enrol, pop, 1000), "education")
    add("schools_per_lakh", _div(d[["lower_primary_schools", "higher_primary_schools", "high_schools"]].sum(axis=1, min_count=1), pop, 1e5), "education")
    add("primary_pupil_teacher_ratio", d["primary_pupil_teacher_ratio"], "education", higher=False)
    add("literacy_rate_2011", d["literacy_rate_total_2011"], "education")
    add("engineering_students_per_lakh", _div(d["engineering_students_total"], pop, 1e5), "education")
    # Healthcare (the reports' district health tables are thin; these are what is consistently available)
    add("immunisation_per_1000", _div(d["immunisation_col1_pentavalent_dpt"], pop, 1000), "healthcare")
    mr = _div(d["immunisation_col4_measles"], d["immunisation_col1_pentavalent_dpt"])
    add("measles_coverage_ratio", mr.where(mr.between(0.5, 1.5)), "healthcare")  # outside 0.5-1.5 = misread count
    # Industry & economy (income itself is excluded: it is the prediction target)
    add("factories_per_lakh", _div(d["factories_total"], pop, 1e5), "industry_economy")
    add("factory_workers_per_1000", _div(d[["factory_employees_male", "factory_employees_female"]].sum(axis=1, min_count=1), pop, 1000), "industry_economy")
    add("ssi_units_per_lakh", _div(d["ssi_units_cumulative"], pop, 1e5), "industry_economy")
    add("bank_branches_per_lakh", _div(d["bank_branches_total"], pop, 1e5), "industry_economy")
    add("bank_deposits_per_capita_rs", _div(d["bank_deposits_total_rs_lakh"], pop, 1e5), "industry_economy")
    add("credit_deposit_ratio_pct", d["credit_deposit_ratio_pct"], "industry_economy")
    # Road & transport
    add("highway_km_per_100km2", _div(d[["national_highway_km", "state_highway_km", "major_district_roads_km"]].sum(axis=1, min_count=1), area_100km2), "road_transport")
    add("rural_road_km_per_100km2", _div(d["rural_roads_total_km"], area_100km2), "road_transport")
    add("pct_habitations_all_weather_road", d["pct_habitations_all_weather_road"], "road_transport")
    add("railway_km_per_100km2", _div(d["railway_line_km"], area_100km2), "road_transport")
    # Digital connectivity
    add("mobiles_per_1000", _div(d["mobile_phones"], pop, 1000), "digital_connectivity")
    add("internet_per_1000", _div(d["internet_connections"], pop, 1000), "digital_connectivity")
    add("landlines_per_1000", _div(d["landline_telephones"], pop, 1000), "digital_connectivity")
    add("post_offices_per_lakh", _div(d["post_offices"], pop, 1e5), "digital_connectivity")
    # Human capital
    add("non_agri_worker_share", _div(d["non_agricultural_workers_2011"], d["total_workers_2011"]), "human_capital")
    add("main_worker_share", _div(d["main_workers_total_2011"], d["total_workers_2011"]), "human_capital")
    add("female_literacy_2011", d["literacy_rate_female_2011"], "human_capital")
    # Energy & environment
    add("electricity_kwh_per_capita", _div(d["electricity_consumption_total_mu"] * 1e6, pop), "energy_environment")
    add("electricity_consumers_per_1000", _div(d["electricity_consumers_total"], pop, 1000), "energy_environment")
    add("forest_cover_pct", d["forest_cover_pct"], "energy_environment")
    # Public amenities
    add("anganwadis_per_lakh", _div(d["anganwadi_centres_total"], pop, 1e5), "public_amenities")
    add("pct_habitations_50lpcd_water", d["pct_habitations_above_50_lpcd"], "public_amenities")
    add("police_stations_per_lakh", _div(d["police_stations"], pop, 1e5), "public_amenities")
    add("ration_shops_per_lakh", _div(d["ration_shops_total"], pop, 1e5), "public_amenities")
    add("piped_water_schemes_per_lakh", _div(d["piped_water_schemes_cumulative"], pop, 1e5), "public_amenities")

    X = pd.DataFrame({k: v[0] for k, v in f.items()})
    meta = pd.DataFrame([(k, v[1], v[2]) for k, v in f.items()], columns=["feature", "parameter", "higher_is_better"])
    keys = d[["year", "year_start", "district", "district_id"]]
    if drop_anomalies and ANOMALIES.exists():
        for a in pd.read_csv(ANOMALIES).itertuples():
            X.loc[(keys["year"] == a.year) & (keys["district"] == a.district), a.feature] = np.nan
    return keys, X, meta


def impute(keys, X):
    """Fill gaps from the district's own other years, then the year median.

    The district's usual level is measured against each year's state median, so an estimate for 2018-19
    is not pulled up by later, higher years. Where that is undefined (a median of 0) the plain district median is used."""
    X = X.copy()
    for c in X.columns:
        year_med = X.groupby(keys["year"])[c].transform("median")
        rel = X[c] / year_med.where(year_med > 0)
        X[c] = X[c].fillna(rel.groupby(keys["district"]).transform("median") * year_med)
        X[c] = X[c].fillna(X.groupby(keys["district"])[c].transform("median"))
        X[c] = X[c].fillna(X.groupby(keys["year"])[c].transform("median"))
    return X
