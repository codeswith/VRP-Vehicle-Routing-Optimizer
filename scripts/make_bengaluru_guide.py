from docx import Document
from docx.shared import Pt, Inches
from pathlib import Path
R = Path(__file__).resolve().parent.parent; IMG = R / "docs" / "images"
d = Document(); d.styles["Normal"].font.name = "Calibri"; d.styles["Normal"].font.size = Pt(11)
for s in d.sections: s.left_margin = s.right_margin = Inches(0.9); s.top_margin = s.bottom_margin = Inches(0.8)
h = lambda t, l=1: d.add_heading(t, level=l)
def p(t, b=False, i=False):
    x = d.add_paragraph(); r = x.add_run(t); r.bold = b; r.italic = i
def bl(items, style="List Bullet"):
    for t in items: d.add_paragraph(t, style=style)
def tb(rows):
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Light Grid Accent 1"
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = str(v)
            for para in c.paragraphs:
                for r in para.runs: r.font.size = Pt(9.5); r.bold = (i == 0)
    d.add_paragraph()
def im(name, cap):
    d.add_picture(str(IMG / name), width=Inches(6.4)); c = d.add_paragraph(cap); c.runs[0].italic = True; c.runs[0].font.size = Pt(9)

d.add_heading("VRP - Second City Demo: Bengaluru", 0)
p("Upload one more CSV (Bengaluru, India) and read the detailed charts: route maps before / after, supply-chain graph, and sensitivity analysis.", i=True)

h("1. The file")
p("File: sample-data/bengaluru_fmcg_55_stores.csv   (full path: C:\\Users\\rosha\\OneDrive\\Desktop\\vrp-optimizer\\sample-data\\bengaluru_fmcg_55_stores.csv)", b=True)
tb([["Item", "Value"],
    ["Scenario", "FMCG distribution in Bengaluru: plant -> depots -> kirana stores, mini marts, supermarkets, modern trade and wholesale outlets"],
    ["Suppliers (2)", "S1 Nelamangala Manufacturing Plant (Tumakuru Rd), S2 Electronic City Packaging Supplier"],
    ["Depots (3)", "D1 Peenya DC (North-West), D2 Whitefield DC (East), D3 Bommasandra DC (South)"],
    ["Customers (55)", "Real Bengaluru localities, e.g. Indiranagar, Koramangala, Jayanagar, HSR Layout, Hebbal, Whitefield, Yelahanka, Kengeri, plus outskirts like Devanahalli, Hoskote, Anekal and Bidadi"],
    ["Rows / demand", "60 rows (2 + 3 + 55), total demand 1,260 cartons"],
    ["Time windows", "Stores open between 07:00 and 17:00 (windows of 4-9 hours); depots 05:00-21:00"],
    ["Honesty note", "Place names and coordinates are real (neighbourhood level). Demand, store type and time windows are SIMULATED for the demo - not a real company's records."]])

h("2. Upload steps")
bl(["Open http://localhost:3000 and sign in (admin@vrp.local / ChangeMe123!).",
    "Left menu -> Data & network.",
    "Drop bengaluru_fmcg_55_stores.csv into the dashed upload box (or click it and pick the file). Optional: type a dataset name.",
    "The dataset 'bengaluru_fmcg_55_stores' appears under 'Your datasets' (2 suppliers / 3 depots / 55 customers, demand 1,260) and the map jumps to Bengaluru.",
    "Check the map: purple squares = suppliers, black/white squares = depots, blue dots = customers; dashed purple lines = supplier -> depot links stored in Neo4j."], "List Number")
im("blr_0_data.png", "Figure 1 - Data & network page after the upload (screenshot from the actual run).")

h("3. Settings to use on the Optimise page")
p("Bengaluru traffic is slow, so use these two changes before pressing Run (everything else can stay at its default):")
tb([["Setting", "Value", "Why"],
    ["Fleet", "Truck x 4 per depot, capacity 200, fixed cost 150, cost 1.2 per km", "Pre-filled automatically from your data (12 trucks, 2,400 capacity vs 1,260 demand)"],
    ["Average speed", "25 km/h", "Realistic city traffic. The default 40 km/h is too optimistic for Bengaluru."],
    ["Earliest departure", "08:00", "Stores open from 07:00-12:00; leaving at 06:00 only creates waiting time."],
    ["Time windows", "On", "Shows the 'late deliveries' benefit."],
    ["Baseline for comparison", "Legacy dispatch order (file order)", "The 'before' plan. Choose 'Nearest neighbour' for a more conservative comparison (smaller saving)."],
    ["Search time", "20-30 s", "More time = slightly better routes."]])
p("Press 'Run optimisation'. When the green result card appears, click 'View dashboard'.")

h("4. Results you should see (our own run)")
tb([["Measure", "Before (legacy)", "After (optimised)", "Change"],
    ["Total cost", "$3,651", "$2,604", "-28.7% ($1,046 saved)"],
    ["Distance", "835 km", "448 km", "-46.3%"],
    ["Vehicles used", "8", "7", "1 fewer"],
    ["Late deliveries", "13", "0", "-100%"],
    ["Total route time", "58.0 h", "40.7 h", "-29.9%"],
    ["Average load factor", "79%", "90%", "+11 points"]])
p("Numbers can differ by a percent or two on your machine because the solver runs for a fixed time (it is a heuristic search). The pattern - lower cost and distance, no late deliveries - should repeat.", i=True)

h("5. Dashboard - how to read it")
im("blr_1_dashboard_top.png", "Figure 2 - Route dashboard: KPI cards and before / after maps.")
bl(["KPI cards (top): the blue card is the headline - cost saved versus the legacy plan. The other four show distance, vehicles, late deliveries and total route time, each with the improvement in green.",
    "Maps (middle): left = BEFORE, right = AFTER; they zoom together. Each colour is one vehicle route. In 'Before' routes criss-cross the city and red rings mark stops delivered after the customer's window closed. In 'After' the routes are compact clusters with no red rings.",
    "Toggle Before / After / Side by side above the map. Hover a stop for its arrival time and window; click a row in the route table to isolate that route.",
    "Notice in 'After' the far outskirts (Devanahalli and Hoskote in the north / east, Anekal in the south, Bidadi in the south-west) are served on a few long routes, while the dense city centre is covered by short compact routes."])
im("blr_2_dashboard_compare.png", "Figure 3 - Before vs after bars and the route table.")
bl(["Before vs after bars: grey = legacy, blue = optimised; the percentage on the right is the improvement.",
    "Route table: for every optimised route - depot, number of stops, kilometres, duration, load factor (how full the truck is, e.g. 196/200) and cost. Load factors near 100% mean trucks are used efficiently."])

h("6. Supply chain graph (Neo4j) - how to read it")
im("blr_3_supplychain_lanes.png", "Figure 4 - Supplier -> depot -> routes -> stops, before and after.")
bl(["Left to right: suppliers (purple diamonds) -> depots (black houses) -> one lane per vehicle route -> its stops in delivery order. Km figures on the curves are supplier -> depot distances.",
    "Red rings in the Before diagram are late arrivals; the After diagram has none.",
    "Use Before / After / Compare at the top right and the 'Geographic map' tab for the same graph on a map.",
    "The 'Read from Neo4j' badge confirms the data was fetched from the graph database."])
im("blr_4_supplychain_depots_cypher.png", "Figure 5 - Depot workload table and ready-to-run Cypher queries.")
bl(["Depot workload: how the optimiser rebalanced the network - for example the southern depot D3 goes from 10 to 7 customers while D1 and D2 take more, and total distance per depot falls (392 -> 186 km for D1).",
    "Cypher boxes: copy a query into the Neo4j Browser (http://localhost:7474, user neo4j, password vrp-neo4j-pass) to see the live graph, e.g. 'Customers whose depot changed between before and after'."])

h("7. Sensitivity analysis - how to run and read it")
bl(["Open Sensitivity in the left menu. The nine inputs and the change levels (-20, -10, +10, +20 %) are pre-selected; set 'Solver time per scenario' to 5 s and press 'Run analysis'. It re-solves the whole problem for every scenario (about 2 minutes).",
    "When it finishes you get the cards, the written insights, the tornado chart and small response curves."], "List Number")
im("blr_5_sensitivity_insights.png", "Figure 6 - Summary cards and written insights.")
im("blr_6_sensitivity_charts.png", "Figure 7 - Impact ranking (tornado) and response curves.")
bl(["Tornado chart: each row is one input. Blue bars = the change makes total cost LOWER than today's plan, red = HIGHER. The longer the bar, the more that input matters. Here customer demand, vehicle capacity and fixed cost per vehicle matter most; max route duration barely matters.",
    "Insights panel: plain-language findings, e.g. 'Customer demand at -10% changes vehicles needed from 7 to 6' and 'a 10% demand change moves cost about 5.8%' (elasticity).",
    "Response curves: one small chart per input on the same scale so they can be compared. A red ring would mark a scenario where customers could not be served (none in this run).",
    "Use the 'Measure' drop-down to switch the chart from cost to distance, vehicles, late stops, etc., and the Table button for exact numbers.",
    "Caution: the curves can wiggle a little (e.g. demand +20% looks slightly cheaper than +10%) because each point is a separate time-limited solve. Read the overall direction, not tiny differences."])

h("8. AI Studio - good questions for this city")
bl(["Summarise how this run improved over the baseline.",
    "Which depot carries the most workload before and after?",
    "Which routes are least efficient and why?",
    "What are the biggest risks to this plan? (uses the sensitivity results)",
    "Tell me about customer C001 before and after optimisation. (pulls the customer's graph neighbourhood from Neo4j)",
    "What is a time window and why does it matter?"])
p("Without a Claude API key the studio runs in retrieval-only mode: it shows the matching facts and their sources instead of a written paragraph.", i=True)

h("9. Limitations to mention")
bl(["Routes on the map are straight lines between stops, and distances are straight-line distance x 1.3 (road factor), not real road distances or live traffic.",
    "Savings depend on the 'before' baseline. File-order loading is a weak baseline; nearest-neighbour gives a more conservative figure.",
    "Costs are labelled with $ but are just numbers - treat them as rupees if you set the cost inputs in rupees.",
    "Demand, store types and time windows in this file are simulated."])
out = R / "docs" / "Bengaluru_Demo_Guide.docx"; d.save(out); print(out)
