import json
from pathlib import Path
from PIL import Image
from docx import Document
from docx.shared import Pt, Inches
R = Path(__file__).resolve().parent.parent; S = Path("C:/Users/rosha/AppData/Local/Temp/claude/s/876945536449/scratchpad")
res = json.load(open(S / "cities.json")); (R / "docs/images").mkdir(exist_ok=True)
d = Document(); d.styles["Normal"].font.name = "Calibri"; d.styles["Normal"].font.size = Pt(11)
for s in d.sections: s.left_margin = s.right_margin = Inches(0.9); s.top_margin = s.bottom_margin = Inches(0.8)
def p(t, b=False, i=False):
    x = d.add_paragraph(); r = x.add_run(t); r.bold = b; r.italic = i
def bl(items, st="List Bullet"):
    for t in items: d.add_paragraph(t, style=st)
def tb(rows):
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Light Grid Accent 1"
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = str(v)
            for para in c.paragraphs:
                for r in para.runs: r.font.size = Pt(9.5); r.bold = (i == 0)
    d.add_paragraph()
FOLDER = "C:\\Users\\rosha\\OneDrive\\Desktop\\vrp-optimizer\\demo-cities\\"
CITY = {
 "mumbai_pharma_48_outlets": ("Mumbai", "Pharmaceutical distribution", "Pharmacies, hospital pharmacies, chemist chains, diagnostic labs and nursing homes. Medicines must arrive early, so hospitals and labs have tight 3-hour morning windows (07:00-10:00 / 08:00-11:00).",
    "Small vans (capacity 90 cartons) because pharma orders are small and frequent; very slow traffic (20 km/h); vehicles leave at 06:30.",
    ["The city is a long north-south strip, so the 'before' routes run up and down the coast several times; 'after' routes are compact clusters around the three depots.", "Vehicles stay at 8, but distance falls by more than half and all 14 late deliveries disappear - a good example that the gain is not only 'fewer trucks'.", "Open the 'Before' map and hover the red-ringed stops to see which customers were late and by how much; then find the same customers in the 'After' route table."]),
 "hyderabad_electronics_52_outlets": ("Hyderabad", "Consumer electronics retail & service", "Electronics stores, mall kiosks, authorised service centres and large distributor hubs (35-70 cartons). Stores open 10:00-11:00 so there is no point leaving early.",
    "Trucks of capacity 150; traffic 28 km/h; vehicles leave at 08:00. Depots are placed on the north-west (Kukatpally), east (Uppal) and IT corridor (Gachibowli).",
    ["Shows how big distributor hubs and small kiosks are mixed on the same route to fill trucks to 95% load.", "Fleet falls from 9 to 7 vehicles - the clearest 'fewer trucks' story of the four cities.", "Use the supply chain page: two suppliers feed three depots (S1 -> D1, S2 -> D2 and D3)."]),
 "chennai_beverages_50_outlets": ("Chennai", "Packaged beverages & food", "Kirana stores, supermarkets, hotels and restaurants (HoReCa), canteens and wholesale outlets. Restaurants and canteens must be served early (06:00-10:00), so vehicles leave at 05:30.",
    "Trucks of capacity 200 (heavy beverage cartons); traffic 28 km/h; the largest total demand of the set (1,398 cartons).",
    ["Heavy-demand example: loads are high, so vehicle count matters - 9 trucks become 8.", "Depots at Ambattur (north-west), Guindy (centre) and Sholinganallur (OMR south) - the optimiser moves some customers between depots; show it in 'Depot workload'.", "Good city for sensitivity analysis: change vehicle capacity and demand and watch how the number of trucks reacts."]),
 "pune_autoparts_46_dealers": ("Pune", "Automotive components (B2B)", "Dealer workshops, authorised service centres, spares counters and OEM assembly lines that need just-in-time deliveries in two short windows (06:00-09:00 and 14:00-16:00).",
    "Trucks of capacity 180; traffic 30 km/h; vehicles leave at 06:00. Plant at Chakan, depots at Pimpri-Chinchwad, Hadapsar and Katraj.",
    ["The strongest 'late deliveries' story: 15 late deliveries in the legacy plan, 0 after - JIT lines cannot be late.", "B2B example: fewer, larger orders and strict windows rather than many tiny drops.", "Cost saving is the smallest of the four cities, probably because the strict windows limit how far routes can be merged - treat this as a talking point, not a proven cause."]),
}
d.add_heading("VRP - City Demo Pack", 0)
p("Six ready-to-upload city files, four of them new, each with a different industry. Every file was uploaded and optimised through the real application before this document was written, so the results below are actual outputs.", i=True)
d.add_heading("1. Files and where to find them", 1)
p("Folder: " + FOLDER, b=True)
rows = [["File", "City", "Industry", "Customers", "Total demand"],
        ["delhi_ncr_fmcg_58_stores.csv", "Delhi NCR", "FMCG distribution", "58", "1,463"],
        ["bengaluru_fmcg_55_stores.csv", "Bengaluru", "FMCG distribution", "55", "1,260"]]
for k, (cn, ind, *_r) in CITY.items(): rows.append([k + ".csv", cn, ind, str(res[k]["counts"]["customer"]), f"{res[k]['demand']:,.0f}"])
tb(rows)
p("Every file has 2 suppliers and 3 depots. Place names and coordinates are real (neighbourhood level). Demand, outlet types, service times and time windows are simulated to match each industry - they are not records of a real company.", i=True)

d.add_heading("2. How each column of the file shows up in the system", 1)
tb([["CSV column", "What the system does with it", "Where you see it"],
    ["type = supplier", "Plant / warehouse that feeds depots. Becomes a (:Supplier) node in Neo4j.", "Purple squares on maps; left column of the supply-chain diagram"],
    ["type = depot + parent", "Distribution centre. 'parent' names the supplier that feeds it -> (:Supplier)-[:SUPPLIES]->(:Depot).", "Black house icons; dashed purple supplier -> depot lines on the Data page"],
    ["type = customer + parent", "Delivery point. 'parent' = its usual depot, used to build the legacy 'before' plan.", "Blue dots; coloured by route after optimisation"],
    ["lat, lon", "Position. Distances = straight-line x road factor 1.3.", "Every map; distance / time numbers"],
    ["demand", "Load that must fit in a vehicle (capacity constraint).", "Route table 'Load factor' e.g. 196/200"],
    ["tw_start, tw_end", "Time window the customer can be served. Arriving after tw_end = late delivery.", "Red rings (late) on 'before' maps; 'Late deliveries' card"],
    ["service_min", "Unloading time at the stop; adds to route duration.", "Route duration; waiting time"]], )
d.add_heading("3. Common upload sequence for every city (for the demo)", 1)
bl(["Data & network -> drop the CSV -> show the map, counts and supplier -> depot lines.",
    "Optimise -> set Average speed, Earliest departure and the vehicle type given for that city below -> Run optimisation -> View dashboard.",
    "Dashboard -> side-by-side maps, KPI cards, bars, route table.",
    "Supply chain graph -> Compare -> Depot workload -> copy one Cypher query into the Neo4j Browser.",
    "Sensitivity -> Run analysis -> tornado chart and insights.",
    "AI Studio -> 'Summarise how this run improved over the baseline.'"], "List Number")
p("Tip: upload one city at a time and delete the previous dataset (trash icon) when switching so the dataset drop-down stays short - or keep them all and switch between them in the Dataset selector at the top.", i=True)

for k, (cn, ind, scen, why, notes) in CITY.items():
    r = res[k]; b, a, cm, cf = r["before"], r["after"], r["cmp"], r["cfg"]
    d.add_page_break(); d.add_heading(f"{cn} - {ind}", 1)
    p("File: " + FOLDER + k + ".csv", b=True)
    p(scen)
    d.add_heading("Settings used on the Optimise page", 2)
    vt = cf["vt"]
    tb([["Setting", "Value"], ["Fleet (per depot)", f"{vt['count']} x {vt['name']}, capacity {vt['capacity']}, fixed cost {vt['fixed_cost']:.0f}, cost/km {vt['cost_per_km']}"],
        ["Average speed", f"{cf['speed_kmh']} km/h"], ["Earliest departure", f"{cf['depart_min']//60:02d}:{cf['depart_min']%60:02d}"], ["Everything else", "default (time windows on, baseline = legacy file order, 25 s search)"]])
    p("Why: " + why)
    d.add_heading("Results (actual run)", 2)
    tb([["Measure", "Before (legacy)", "After (optimised)", "Change"],
        ["Total cost", f"${b['cost']:,.0f}", f"${a['cost']:,.0f}", f"-{cm['cost_saved_pct']}%"],
        ["Distance", f"{b['distance_km']:,.0f} km", f"{a['distance_km']:,.0f} km", f"-{cm['distance_saved_pct']}%"],
        ["Vehicles used", b["vehicles_used"], a["vehicles_used"], "same" if a["vehicles_used"] == b["vehicles_used"] else f"-{b['vehicles_used']-a['vehicles_used']}"],
        ["Late deliveries", b["late_stops"], a["late_stops"], "all fixed" if a["late_stops"] == 0 else ""],
        ["Average load factor", f"{cm['utilization_before']*100:.0f}%", f"{cm['utilization_after']*100:.0f}%", ""]])
    img = Image.open(S / "shots" / f"city-{k.split('_')[0]}.png"); img.crop((0, 0, img.width, 960)).save(R / "docs/images" / f"city_{k.split('_')[0]}.png")
    d.add_picture(str(R / "docs/images" / f"city_{k.split('_')[0]}.png"), width=Inches(6.4))
    c = d.add_paragraph(f"Dashboard for {cn} (screenshot from the actual run): KPI cards and before / after route maps."); c.runs[0].italic = True; c.runs[0].font.size = Pt(9)
    d.add_heading("What to point out", 2); bl(notes)
d.add_page_break(); d.add_heading("4. Honest notes", 1)
bl(["Results vary by a percent or two between runs because the solver searches for a fixed time.",
    "'Before' is a legacy plan built from file order and each customer's usual depot. Choose 'Nearest neighbour' on the Optimise page for a stricter comparison (smaller saving).",
    "Routes are straight lines and distances are estimated (straight-line x 1.3); no live traffic.",
    "Costs show a $ sign but are only numbers; treat them as any currency.",
    "To use real company data, replace the file with your own export using the same columns (see CSV_Upload_Guide.docx)."])
out = R / "docs" / "City_Demo_Pack.docx"; d.save(out); print(out)
