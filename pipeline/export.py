import json, csv, os, sys, re
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import SPEC
from mapping import EXTRA, final_map
from build import ORDER, YEARS

OUT = "./out"
DEST = "./deliver"
os.makedirs(DEST, exist_ok=True)
V = json.load(open(f"{OUT}/values.json"))
_pp = json.load(open(f"{OUT}/projpop.json"))
V["projected_population"] = {f"{y}|{d}": v for y, r in _pp.items() for d, v in r["vals"].items()}
M = final_map(SPEC)

def val(iid, y, d):
    v = V.get(iid, {}).get(f"{y}|{d}")
    return v

DESC = {
 "net_sown_area_ha": ("hectares", "Net area sown", "Land Utilization"),
 "area_sown_more_than_once_ha": ("hectares", "Area sown more than once", "Land Utilization"),
 "total_cropped_area_ha": ("hectares", "Total (gross) cropped area", "Land Utilization"),
 "fallow_land_total_ha": ("hectares", "Fallow land (current + other)", "Land Utilization"),
 "gross_irrigated_area_ha": ("hectares", "Gross area irrigated, all sources", "Gross and Net Area Irrigated"),
 "net_irrigated_area_ha": ("hectares", "Net area irrigated, all sources", "Gross and Net Area Irrigated"),
 "rice_production_t": ("tonnes", "Rice production", "Production of Important Crops"),
 "maize_production_t": ("tonnes", "Maize production", "Production of Important Crops"),
 "ragi_production_t": ("tonnes", "Ragi production", "Production of Important Crops"),
 "cereals_production_t": ("tonnes", "Total cereals production", "Production of Important Crops"),
 "pulses_production_t": ("tonnes", "Total pulses production", "Production of Important Crops"),
 "foodgrains_production_t": ("tonnes", "Total food grains production", "Production of Important Crops"),
 "oilseeds_production_t": ("tonnes", "Total oilseeds production", "Production of Important Oil Seeds"),
 "cotton_production": ("as printed (bales/tonnes)", "Cotton production", "Production of Commercial Crops"),
 "sugarcane_production_t": ("tonnes", "Sugarcane production", "Production of Commercial Crops"),
 "artificial_inseminations": ("number", "Artificial inseminations done", "Artificial Insemination and Dairy Production"),
 "milk_production": ("'000 tonnes (as printed)", "Milk production", "Artificial Insemination and Dairy Production"),
 "egg_production": ("lakh (as printed)", "Egg production", "Artificial Insemination and Dairy Production"),
 "fish_catch_t": ("tonnes", "Fish catch", "Fisheries"),
 "veterinary_institutions_total": ("number", "Veterinary institutions (hospitals, dispensaries, etc.), total", "Veterinary Hospitals"),
 "lower_primary_schools": ("number", "Lower primary schools (classes 1-5)", "Lower Primary Schools and Students"),
 "lower_primary_enrolment": ("students", "Lower primary enrolment, total", "Lower Primary Schools and Students"),
 "higher_primary_schools": ("number", "Higher primary schools (classes 6-8)", "Higher Primary Schools and Students"),
 "higher_primary_enrolment": ("students", "Higher primary enrolment, total", "Higher Primary Schools and Students"),
 "high_schools": ("number", "High schools", "High Schools and Students"),
 "high_school_enrolment": ("students", "High school enrolment, total", "High Schools and Students"),
 "primary_school_teachers": ("number", "Primary school teachers, total", "Primary School Teachers and Student Teacher Ratio"),
 "primary_pupil_teacher_ratio": ("ratio", "Primary student-teacher ratio", "Primary School Teachers and Student Teacher Ratio"),
 "high_school_teachers": ("number", "High school teachers, total", "High School Teachers and Student Teacher Ratio"),
 "high_school_pupil_teacher_ratio": ("ratio", "High school student-teacher ratio", "High School Teachers and Student Teacher Ratio"),
 "pu_colleges": ("number", "Pre-university colleges", "Pre-University Colleges, Students and Lecturers"),
 "engineering_colleges_govt": ("number", "Government engineering colleges", "Engineering Colleges and Students"),
 "engineering_students_govt": ("students", "Students in government engineering colleges", "Engineering Colleges and Students"),
 "engineering_colleges_private": ("number", "Private (aided+unaided) engineering colleges", "Engineering Colleges and Students"),
 "engineering_students_private": ("students", "Students in private engineering colleges", "Engineering Colleges and Students"),
 "literacy_rate_male_2011": ("percent", "Male literacy rate, Census 2011 (same every year)", "Literacy Rate"),
 "literacy_rate_female_2011": ("percent", "Female literacy rate, Census 2011 (same every year)", "Literacy Rate"),
 "literacy_rate_total_2011": ("percent", "Total literacy rate, Census 2011 (same every year)", "Literacy Rate"),
 "immunisation_col1_pentavalent_dpt": ("children", "Children immunised: DPT/Pentavalent", "Immunisation given to Children"),
 "immunisation_col2_polio": ("children", "Children immunised: Polio", "Immunisation given to Children"),
 "immunisation_col3_bcg": ("children", "Children immunised: BCG", "Immunisation given to Children"),
 "immunisation_col4_measles": ("children", "Children immunised: Measles / MR", "Immunisation given to Children"),
 "sterilisation_vasectomy": ("number", "Vasectomies", "Family Welfare Services"),
 "sterilisation_tubectomy": ("number", "Tubectomies", "Family Welfare Services"),
 "iud_users": ("number", "IUD users", "Family Welfare Services"),
 "tb_patients_identified": ("number", "TB patients identified / notified (definition changed from 2021-22)", "AIDS, Leprosy and TB / Tuberculosis cases"),
 "gddp_current_rs_lakh": ("Rs lakh", "Gross District Domestic Product, current prices", "District Income and Per Capita Income"),
 "nddp_current_rs_lakh": ("Rs lakh", "Net District Domestic Product, current prices", "District Income and Per Capita Income"),
 "gddp_constant_2011_12_rs_lakh": ("Rs lakh", "GDDP, constant 2011-12 prices", "District Income and Per Capita Income"),
 "nddp_constant_2011_12_rs_lakh": ("Rs lakh", "NDDP, constant 2011-12 prices", "District Income and Per Capita Income"),
 "per_capita_income_current_rs": ("Rs", "Per capita income, current prices", "District Income and Per Capita Income"),
 "per_capita_income_constant_rs": ("Rs", "Per capita income, constant 2011-12 prices", "District Income and Per Capita Income"),
 "factories_total": ("number", "Registered factories, total (cumulative)", "Number of Factories and Employees"),
 "factory_employees_male": ("persons", "Factory employees, male", "Number of Factories and Employees"),
 "factory_employees_female": ("persons", "Factory employees, female", "Number of Factories and Employees"),
 "ssi_units_cumulative": ("number", "Small-scale units registered at District Industries Centre, total (cumulative)", "Small Scale Units Registered in DIC"),
 "ssi_workers_cumulative": ("persons", "Workers in registered small-scale units, total (cumulative)", "Small Scale Units Registered in DIC"),
 "industrial_estates": ("number", "Industrial estates", "Industrial Estates, Sheds and Plots"),
 "industrial_sheds": ("number", "Industrial sheds", "Industrial Estates, Sheds and Plots"),
 "industrial_plots": ("number", "Industrial plots", "Industrial Estates, Sheds and Plots"),
 "cane_crushed_mt": ("tonnes", "Sugarcane crushed by working sugar factories", "Sugar Factories and Enterprises"),
 "bank_branches_public": ("number", "Public sector bank branches", "Bankwise Deposits and Credits"),
 "bank_deposits_public_rs_lakh": ("Rs lakh", "Public sector bank deposits", "Bankwise Deposits and Credits"),
 "bank_credit_public_rs_lakh": ("Rs lakh", "Public sector bank credit / total loans", "Bankwise Deposits and Credits"),
 "bank_branches_rrb": ("number", "Regional Rural Bank branches", "Bankwise Deposits and Credits"),
 "bank_deposits_rrb_rs_lakh": ("Rs lakh", "RRB deposits", "Bankwise Deposits and Credits"),
 "bank_credit_rrb_rs_lakh": ("Rs lakh", "RRB credit / total loans", "Bankwise Deposits and Credits"),
 "bank_branches_private": ("number", "Private sector bank branches", "Bankwise Deposits and Credits"),
 "bank_deposits_private_rs_lakh": ("Rs lakh", "Private sector bank deposits", "Bankwise Deposits and Credits"),
 "bank_credit_private_rs_lakh": ("Rs lakh", "Private sector bank credit / total loans", "Bankwise Deposits and Credits"),
 "credit_coop_societies": ("number", "Credit co-operative societies, total", "Credit Co-operative Societies"),
 "credit_coop_members": ("persons", "Members of credit co-operative societies", "Credit Co-operative Societies"),
 "national_highway_km": ("km", "National highway length", "P.W.D Road Length"),
 "state_highway_km": ("km", "State highway length", "P.W.D Road Length"),
 "major_district_roads_km": ("km", "Major district roads length", "P.W.D Road Length"),
 "major_bridges": ("number", "Major bridges", "P.W.D Road Length"),
 "railway_line_km": ("km", "Railway line length", "P.W.D Road Length"),
 "rural_roads_pucca_km": ("km", "Rural (panchayat) roads: pucca", "Length of Rural Roads"),
 "rural_roads_wbm_km": ("km", "Rural roads: water-bound macadam", "Length of Rural Roads"),
 "rural_roads_kaccha_km": ("km", "Rural roads: kaccha", "Length of Rural Roads"),
 "rural_roads_total_km": ("km", "Rural roads: total", "Length of Rural Roads"),
 "habitations_total": ("number", "Total habitations", "Habitations with All Weather Roads"),
 "habitations_with_all_weather_road": ("number", "Habitations with all-weather road access", "Habitations with All Weather Roads"),
 "pct_habitations_all_weather_road": ("percent", "Share of habitations with all-weather road access", "Habitations with All Weather Roads"),
 "post_offices": ("number", "Post offices", "Post Offices, Telephone Exchanges and Telephones"),
 "telephone_exchanges": ("number", "Telephone exchanges", "Post Offices, Telephone Exchanges and Telephones"),
 "landline_telephones": ("number", "Landline telephones", "Post Offices, Telephone Exchanges and Telephones"),
 "mobile_phones": ("number", "Mobile phone connections", "Post Offices, Telephone Exchanges and Telephones"),
 "internet_connections": ("number", "Internet connections", "Post Offices, Telephone Exchanges and Telephones"),
 "grama_panchayats_total": ("number", "Grama panchayats", "Taluks, Hoblies, Grama Panchayaths (table 1.1)"),
 "grama_panchayats_with_internet": ("number", "Grama panchayats with internet connection (from 2021-22 only)", "Taluks, Hoblies, Grama Panchayaths (table 1.1)"),
 "grama_panchayats_with_common_service_centre": ("number", "Grama panchayats with Common Service Centre (from 2021-22 only)", "Taluks, Hoblies, Grama Panchayaths (table 1.1)"),
 "literates_total_2011": ("persons", "Literates, Census 2011 (same every year)", "Literates"),
 "main_workers_total_2011": ("persons", "Main workers, Census 2011", "Main Workers"),
 "marginal_workers_total_2011": ("persons", "Marginal workers, Census 2011", "Marginal Workers"),
 "total_workers_2011": ("persons", "Total workers, Census 2011", "Total Workers"),
 "cultivators_2011": ("persons", "Cultivators, Census 2011", "Agricultural Cultivators"),
 "agricultural_labourers_2011": ("persons", "Agricultural labourers, Census 2011", "Agricultural Labourers"),
 "household_industry_workers_2011": ("persons", "Household industry workers, Census 2011", "Workers in Household Industries"),
 "other_workers_2011": ("persons", "Other workers, Census 2011", "Other Workers"),
 "non_agricultural_workers_2011": ("persons", "Non-agricultural workers, Census 2011", "Non-Agricultural Workers"),
 "mgnrega_persondays_lakh": ("lakh person-days", "MGNREGA person-days generated", "MGNREGA physical progress"),
 "electricity_consumers_domestic": ("number", "Electricity consumers: domestic (HT+LT)", "Sectorwise Electricity Consumers"),
 "electricity_consumers_industrial": ("number", "Electricity consumers: industrial (HT+LT)", "Sectorwise Electricity Consumers"),
 "electricity_consumers_commercial": ("number", "Electricity consumers: commercial (HT+LT)", "Sectorwise Electricity Consumers"),
 "electricity_consumers_ip_sets": ("number", "Electricity consumers: irrigation pump sets", "Sectorwise Electricity Consumers"),
 "electricity_consumers_total": ("number", "Electricity consumers: total", "Sectorwise Electricity Consumers"),
 "electricity_consumption_domestic_mu": ("million units", "Electricity consumption: domestic", "Sectorwise Electricity Consumption"),
 "electricity_consumption_industry_mu": ("million units", "Electricity consumption: industry", "Sectorwise Electricity Consumption"),
 "electricity_consumption_commercial_mu": ("million units", "Electricity consumption: commercial", "Sectorwise Electricity Consumption"),
 "electricity_consumption_ip_sets_mu": ("million units", "Electricity consumption: irrigation pump sets", "Sectorwise Electricity Consumption"),
 "electricity_consumption_total_mu": ("million units", "Electricity consumption: total", "Sectorwise Electricity Consumption"),
 "geographical_area_ha": ("hectares", "Geographical area", "Land Utilization"),
 "forest_area_ha": ("hectares", "Forest area", "Land Utilization"),
 "normal_annual_rainfall_mm": ("mm", "Normal (long-term average) annual rainfall", "Raingauge Stations, Annual Normal Rainfall"),
 "actual_rainfall_latest_year_mm": ("mm", "Actual annual rainfall, latest calendar year in the report", "Actual Annual Rainfall"),
 "police_stations": ("number", "Police stations", "Police Stations, Prisons and Prisoners"),
 "fire_stations": ("number", "Fire stations", "Fire Stations"),
 "ration_shops_total": ("number", "Ration (fair price) shops, total", "Ration Shops and Card Holders"),
 "anganwadi_centres_own_building": ("number", "Anganwadi centres in own building", "Anganawadi Centres"),
 "anganwadi_centres_total": ("number", "Anganwadi centres, total", "Anganawadi Centres"),
 "habitations_total_dw": ("number", "Habitations (drinking-water survey)", "Habitations having drinking water facility"),
 "pct_habitations_above_50_lpcd": ("percent", "Share of habitations getting more than 50 litres per capita per day", "Habitations having drinking water facility"),
 "borewells_cumulative": ("number", "Drinking-water borewells (cumulative)", "Drinking Water Supply Facilities"),
 "piped_water_schemes_cumulative": ("number", "Piped water supply schemes (cumulative)", "Drinking Water Supply Facilities"),
 "mini_water_schemes_cumulative": ("number", "Mini water supply schemes (cumulative)", "Drinking Water Supply Facilities"),
 "urban_local_bodies_total": ("number", "Urban local bodies, total", "Urban Local Bodies"),
 "projected_population": ("persons", "Projected population for the calendar year the report year ends in (e.g. 2024-25 report -> 2025)", "Projected Population (table 2.12)"),
}

DERIVED = {
 "agriculture": [("cropping_intensity_pct", "percent", "total_cropped_area_ha / net_sown_area_ha * 100", lambda g: pct(g("total_cropped_area_ha"), g("net_sown_area_ha"))),
                 ("net_irrigated_share_of_net_sown_pct", "percent", "net_irrigated_area_ha / net_sown_area_ha * 100", lambda g: pct(g("net_irrigated_area_ha"), g("net_sown_area_ha")))],
 "education": [("engineering_colleges_total", "number", "govt + private", lambda g: add(g("engineering_colleges_govt"), g("engineering_colleges_private"))),
               ("engineering_students_total", "students", "govt + private", lambda g: add(g("engineering_students_govt"), g("engineering_students_private")))],
 "industry_economy": [("bank_branches_total", "number", "public + RRB + private (foreign excluded)", lambda g: add(g("bank_branches_public"), g("bank_branches_rrb"), g("bank_branches_private"))),
                      ("bank_deposits_total_rs_lakh", "Rs lakh", "public + RRB + private", lambda g: add(g("bank_deposits_public_rs_lakh"), g("bank_deposits_rrb_rs_lakh"), g("bank_deposits_private_rs_lakh"))),
                      ("bank_credit_total_rs_lakh", "Rs lakh", "public + RRB + private", lambda g: add(g("bank_credit_public_rs_lakh"), g("bank_credit_rrb_rs_lakh"), g("bank_credit_private_rs_lakh"))),
                      ("credit_deposit_ratio_pct", "percent", "bank_credit_total / bank_deposits_total * 100", None)],
 "digital_connectivity": [("pct_grama_panchayats_with_internet", "percent", "grama_panchayats_with_internet / grama_panchayats_total * 100", lambda g: pct(g("grama_panchayats_with_internet"), g("grama_panchayats_total")))],
 "energy_environment": [("forest_cover_pct", "percent", "forest_area_ha / geographical_area_ha * 100", lambda g: pct(g("forest_area_ha"), g("geographical_area_ha")))],
 "public_amenities": [("pct_anganwadis_own_building", "percent", "anganwadi_centres_own_building / anganwadi_centres_total * 100", lambda g: pct(g("anganwadi_centres_own_building"), g("anganwadi_centres_total")))],
}

def pct(a, b):
    return round(100 * a / b, 2) if a is not None and b not in (None, 0) else None
def add(*xs):
    return round(sum(xs), 2) if all(x is not None for x in xs) else None

PARAMS = ["agriculture", "education", "healthcare", "industry_economy", "road_transport",
          "digital_connectivity", "human_capital", "energy_environment", "public_amenities"]
ALLIND = [(p, i) for p, i, _, _ in SPEC] + [(p, i) for p, i, _, _ in EXTRA] + [("human_capital", "projected_population")]

def fmt(v):
    if v is None: return ""
    return str(int(v)) if float(v).is_integer() else str(round(v, 4))

combined = defaultdict(dict)
dictionary = []
for param in PARAMS:
    inds = [i for p, i in ALLIND if p == param]
    der = DERIVED.get(param, [])
    header = ["year", "year_start", "district", "district_id"] + inds + [d[0] for d in der]
    rows = []
    for y in YEARS:
        ds = ORDER if y not in ("2018-19", "2019-20") else ORDER[:30]
        for di, d in enumerate(ds):
            g = lambda i: val(i, y, d)
            r = {i: g(i) for i in inds}
            for name, unit, formula, fn in der:
                if fn: r[name] = fn(lambda i: r.get(i) if i in r else g(i))
                elif name == "credit_deposit_ratio_pct":
                    r[name] = pct(r.get("bank_credit_total_rs_lakh"), r.get("bank_deposits_total_rs_lakh"))
            rows.append([y, int(y[:4]), d, ORDER.index(d) + 1] + [fmt(r.get(c)) for c in header[4:]])
            for c in header[4:]:
                combined[(y, d)][c] = r.get(c)
    fn = f"{DEST}/{param}.csv"
    with open(fn, "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    for i in inds:
        unit, desc, table = DESC.get(i, ("", i, ""))
        m = M.get(i, {"2018-19": "2.12", "2019-20": "2.12", "2021-22": "2.12", "2021+": "2.12"})
        srcs = "; ".join(f"{k}: {('+'.join(v) if isinstance(v, list) else v) or 'n/a'}" for k, v in [("2018-19", m["2018-19"]), ("2019-20", m["2019-20"]), ("2021-22", m["2021-22"]), ("2022-23..2024-25", m["2021+"])])
        filled = sum(1 for y in YEARS for d in (ORDER if y not in ("2018-19", "2019-20") else ORDER[:30]) if val(i, y, d) is not None)
        total = sum(30 if y in ("2018-19", "2019-20") else 31 for y in YEARS)
        dictionary.append([param, i, unit, desc, table, srcs, f"{filled}/{total}"])
    for name, unit, formula, _ in der:
        dictionary.append([param, name, unit, "Derived: " + formula, "", "computed", ""])

with open(f"{DEST}/data_dictionary.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["parameter", "column", "unit", "description", "source_table_in_report", "source_column_code_by_edition", "non_missing_cells"])
    w.writerows(dictionary)

cols = []
for param in PARAMS:
    for p, i in ALLIND:
        if p == param: cols.append(i)
    cols += [d[0] for d in DERIVED.get(param, [])]
with open(f"{DEST}/all_parameters_combined.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["year", "year_start", "district", "district_id"] + cols)
    for y in YEARS:
        for d in (ORDER if y not in ("2018-19", "2019-20") else ORDER[:30]):
            w.writerow([y, int(y[:4]), d, ORDER.index(d) + 1] + [fmt(combined[(y, d)].get(c)) for c in cols])
print("exported", len(dictionary))
