"""Final code map: indicator -> {"2018-19": code(s), "2019-20": code(s), "2021+": code(s)}
A value may be a list of codes to be summed (HT + LT connections etc.).
Starts from auto-matched codes, then manual overrides verified against table headers/state totals.
"""
import json
AUTO = json.load(open("./auto_codes.json"))

OVR = {
 # Agriculture
 "gross_irrigated_area_ha": {"2019-20": "370", "2021+": "419"},
 "net_irrigated_area_ha": {"2019-20": "371", "2021+": "420"},
 "fallow_land_total_ha": {"2021+": "397"},
 "area_sown_more_than_once_ha": {"2021+": "399"},
 "milk_production": {"2018-19": "379", "2019-20": "819", "2021+": "896"},
 "egg_production": {"2018-19": "380", "2019-20": "820", "2021+": "897"},
 "veterinary_institutions_total": {"2021+": "892"},
 # Education
 "primary_school_teachers": {"2021+": "1261"},
 "primary_pupil_teacher_ratio": {"2021+": "1262"},
 "high_school_teachers": {"2021+": "1266"},
 "high_school_pupil_teacher_ratio": {"2021+": "1267"},
 "engineering_colleges_govt": {"2021+": "1459"},
 "engineering_students_govt": {"2019-20": "1146", "2021+": "1462"},
 "engineering_colleges_private": {"2021+": "1463"},
 "engineering_students_private": {"2019-20": "1150", "2021+": "1466"},
 # Healthcare
 "immunisation_col1_pentavalent_dpt": {"2021+": "1500"},
 "immunisation_col2_polio": {"2019-20": "1182", "2021+": "1501"},
 "immunisation_col3_bcg": {"2021+": "1502"},
 "immunisation_col4_measles": {"2019-20": "1184", "2021+": "1503"},
 "sterilisation_vasectomy": {"2021+": "1507"},
 "sterilisation_tubectomy": {"2021+": "1508"},
 "iud_users": {"2021+": "1509"},
 "tb_patients_identified": {"2021+": "1531"},
 # Industry & economy
 "gddp_current_rs_lakh": {"2019-20": "63", "2021+": "66"},
 "nddp_current_rs_lakh": {"2019-20": "64", "2021+": "67"},
 "gddp_constant_2011_12_rs_lakh": {"2019-20": "65", "2021+": "68"},
 "nddp_constant_2011_12_rs_lakh": {"2019-20": "66", "2021+": "69"},
 "per_capita_income_current_rs": {"2019-20": "67", "2021+": "70"},
 "per_capita_income_constant_rs": {"2019-20": "68", "2021+": "71"},
 "factories_total": {"2021+": "926"},
 "factory_employees_male": {"2021+": "927"},
 "factory_employees_female": {"2021+": "928"},
 "ssi_units_cumulative": {"2018-19": "417", "2019-20": "900", "2021+": "977"},
 "ssi_workers_cumulative": {"2018-19": "418", "2021+": "981"},
 "industrial_estates": {"2021+": "990"},
 "industrial_sheds": {"2021+": "991"},
 "industrial_plots": {"2021+": "992"},
 "cane_crushed_mt": {"2021+": "988"},
 "bank_branches_public": {"2019-20": "925", "2021+": "1002"},
 "bank_credit_public_rs_lakh": {"2019-20": "931", "2021+": "1008"},
 "bank_deposits_public_rs_lakh": {"2019-20": "932", "2021+": "1009"},
 "bank_branches_rrb": {"2019-20": "917", "2021+": "994"},
 "bank_credit_rrb_rs_lakh": {"2019-20": "923", "2021+": "1000"},
 "bank_deposits_rrb_rs_lakh": {"2019-20": "924", "2021+": "1001"},
 "bank_branches_private": {"2019-20": "941", "2021+": "1018"},
 "bank_credit_private_rs_lakh": {"2019-20": "947", "2021+": "1024"},
 "bank_deposits_private_rs_lakh": {"2019-20": "948", "2021+": "1025"},
 # Road & transport
 "national_highway_km": {"2021+": "1104"}, "state_highway_km": {"2021+": "1105"},
 "major_district_roads_km": {"2021+": "1106"}, "major_bridges": {"2021+": "1107"},
 "railway_line_km": {"2021+": "1108"},
 "rural_roads_pucca_km": {"2021+": "1109"}, "rural_roads_wbm_km": {"2021+": "1110"},
 "rural_roads_kaccha_km": {"2021+": "1111"}, "rural_roads_total_km": {"2021+": "1112"},
 "habitations_total": {"2021+": "1113"}, "habitations_with_all_weather_road": {"2021+": "1114"},
 "pct_habitations_all_weather_road": {"2021+": "1115"},
 # Digital
 "post_offices": {"2019-20": "1018", "2021+": "1120"},
 "telephone_exchanges": {"2019-20": "1019", "2021+": "1121"},
 "landline_telephones": {"2019-20": "1020", "2021+": "1122"},
 "mobile_phones": {"2019-20": "1021", "2021+": "1123"},
 "internet_connections": {"2019-20": "1022", "2021+": "1124"},
 # Human capital
 "agricultural_labourers_2011": {"2021+": "325"},
 "mgnrega_persondays_lakh": {"2019-20": "1394", "2021+": "1820"},
 # Energy
 "electricity_consumers_domestic": {"2019-20": ["1485", "1486"], "2021+": ["1915", "1916"]},
 "electricity_consumers_industrial": {"2019-20": ["1487", "1488"], "2021+": ["1917", "1918"]},
 "electricity_consumers_commercial": {"2019-20": ["1489", "1490"], "2021+": ["1919", "1920"]},
 "electricity_consumers_ip_sets": {"2019-20": ["1491", "1492"], "2021+": ["1921", "1922"]},
 "electricity_consumers_total": {"2019-20": "1500", "2021+": "1930"},
 "electricity_consumption_domestic_mu": {"2019-20": ["1501", "1502"], "2021+": ["1931", "1932"]},
 "electricity_consumption_industry_mu": {"2019-20": ["1503", "1504"], "2021+": ["1933", "1934"]},
 "electricity_consumption_commercial_mu": {"2019-20": ["1505", "1506"], "2021+": ["1935", "1936"]},
 "electricity_consumption_ip_sets_mu": {"2019-20": ["1507", "1508"], "2021+": ["1937", "1938"]},
 "electricity_consumption_total_mu": {"2019-20": "1516", "2021+": "1946"},
 # Public amenities
 "anganwadi_centres_own_building": {"2021+": "1710"},
 "anganwadi_centres_total": {"2021+": "1713"},
 "pct_habitations_above_50_lpcd": {"2019-20": "1402", "2021+": "1829"},
 "borewells_cumulative": {"2019-20": "1404", "2021+": "1831"},
 "piped_water_schemes_cumulative": {"2019-20": "1406", "2021+": "1833"},
 "mini_water_schemes_cumulative": {"2019-20": "1408", "2021+": "1835"},
}

# Indicators only available from 2021-22 onward
EXTRA = [
 ("digital_connectivity", "grama_panchayats_total", r"Village Accountant|Grama Panchayat", {"2021+": "6"}),
 ("digital_connectivity", "grama_panchayats_with_internet", r"Village Accountant|Grama Panchayat", {"2021+": "7"}),
 ("digital_connectivity", "grama_panchayats_with_common_service_centre", r"Village Accountant|Grama Panchayat", {"2021+": "8"}),
 ("energy_environment", "actual_rainfall_latest_year_mm", r"Rainfall", {"2018-19": "155", "2021+": "382"}),
]

# 2021-22 edition numbers some tables differently from 2022-23..2024-25 (verified against its headers/totals)
Y21 = {
 "gross_irrigated_area_ha": "49", "net_irrigated_area_ha": "50",
 "literacy_rate_male_2011": "58", "literacy_rate_female_2011": "59", "literacy_rate_total_2011": "60",
 "industrial_estates": "971", "industrial_sheds": "972", "industrial_plots": "973",
 "mgnrega_persondays_lakh": "1816",
 "electricity_consumers_domestic": ["19", "20"], "electricity_consumers_industrial": ["21", "22"],
 "electricity_consumers_commercial": ["23", "1916"], "electricity_consumers_ip_sets": ["1917", "1918"],
 "electricity_consumers_total": "1926",
 "electricity_consumption_domestic_mu": ["1927", "1928"], "electricity_consumption_industry_mu": ["1929", "1930"],
 "electricity_consumption_commercial_mu": ["1931", "1932"], "electricity_consumption_ip_sets_mu": ["1933", "1934"],
 "electricity_consumption_total_mu": "1942",
 "habitations_total_dw": "1819", "pct_habitations_above_50_lpcd": "1825",
 "borewells_cumulative": "1827", "piped_water_schemes_cumulative": "1829", "mini_water_schemes_cumulative": "1831",
 "police_stations": "9", "urban_local_bodies_total": "8",
 "grama_panchayats_total": "5", "grama_panchayats_with_internet": "7", "grama_panchayats_with_common_service_centre": "8",
}

# 2022-23 numbers this table one column later than the editions after it
Y22 = {"industrial_estates": "991", "industrial_sheds": "992", "industrial_plots": "993"}

def final_map(spec):
    m = {}
    for param, iid, rx, ref in spec:
        a = AUTO.get(iid, {})
        m[iid] = {"2018-19": a.get("2018-19"), "2019-20": a.get("2019-20"), "2021+": a.get("2023-24")}
        for k, v in OVR.get(iid, {}).items():
            m[iid][k] = v
    for param, iid, rx, codes in EXTRA:
        m[iid] = {"2018-19": None, "2019-20": None, "2021+": None}
        m[iid].update(codes)
    for iid in m:
        m[iid]["2021-22"] = Y21[iid] if iid in Y21 else m[iid]["2021+"]
        if iid in Y22:
            m[iid]["2022-23"] = Y22[iid]
    return m
