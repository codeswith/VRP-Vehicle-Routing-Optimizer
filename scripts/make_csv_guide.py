from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pathlib import Path

d = Document()
st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
def h(t, l=1): d.add_heading(t, level=l)
def p(t, bold=False, italic=False):
    para = d.add_paragraph(); r = para.add_run(t); r.bold = bold; r.italic = italic; return para
def bullets(items):
    for i in items: d.add_paragraph(i, style="List Bullet")
def table(rows, widths=None, header=True):
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Light Grid Accent 1"
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = str(v)
            for para in c.paragraphs:
                for r in para.runs:
                    r.font.size = Pt(9.5); r.bold = (i == 0 and header)
    d.add_paragraph()

d.add_heading("VRP - CSV Upload Guide", 0)
p("How to prepare and upload your locations file (suppliers, depots, customers) so the system can build the supply chain, "
  "optimise vehicle routes and show before / after results.", italic=True)

h("1. What the CSV does")
p("One CSV file describes your whole network. Every row is one place with its latitude and longitude. "
  "After upload the system (a) validates every row, (b) draws the network on a map, (c) stores it in PostgreSQL and "
  "(d) builds the supply chain graph in Neo4j: Supplier -> Depot -> Customer.")

h("2. Columns")
table([
    ["Column", "Required?", "Meaning", "Example"],
    ["id", "Recommended", "Unique code of the place. Customers' codes appear on maps and in AI Studio.", "C001, D1, S1"],
    ["name", "Recommended", "Human-readable name.", "Kirana Store - Karol Bagh"],
    ["type", "Recommended", "supplier, depot or customer. (Synonyms accepted: warehouse/DC/hub = depot; vendor/factory = supplier; store/shop/retailer = customer.) "
     "If the column is missing, the FIRST row is treated as the depot and every other row as a customer.", "customer"],
    ["lat", "REQUIRED", "Latitude in decimal degrees, -90 to 90.", "28.6519"],
    ["lon", "REQUIRED", "Longitude in decimal degrees, -180 to 180. (lng / long / longitude also accepted.)", "77.1909"],
    ["demand", "For customers", "Quantity to deliver (cartons / units / kg - one consistent unit). Must be 0 or more. Suppliers and depots use 0.", "24"],
    ["tw_start", "Optional", "Earliest time the stop can be served (HH:MM, 24-hour). For a depot: opening time.", "09:00"],
    ["tw_end", "Optional", "Latest time the stop can be served. Must be after tw_start.", "13:00"],
    ["service_min", "Optional", "Minutes spent unloading at the stop. Blank = default from the Optimise page (10 min).", "15"],
    ["parent", "Optional", "Depot row: the supplier that feeds it (e.g. S1). Customer row: preferred depot (used by the legacy 'before' plan).", "D1"],
])
p("Other header names are understood automatically, e.g. Location, Latitude, Longitude, Qty, Quantity, Load, Ready, Due, Warehouse. "
  "Column order does not matter. Maximum 500 rows and 5 MB per file.", italic=True)

h("3. Example (first rows of the Delhi NCR demo file)")
table([
    ["id", "name", "type", "lat", "lon", "demand", "tw_start", "tw_end", "service_min", "parent"],
    ["S1", "Manesar Manufacturing Plant", "supplier", "28.354", "76.936", "0", "", "", "", ""],
    ["D1", "Gurugram DC (Udyog Vihar)", "depot", "28.502", "77.085", "0", "05:00", "21:00", "", "S1"],
    ["D2", "Noida DC (Sector 63)", "depot", "28.627", "77.379", "0", "05:00", "21:00", "", "S2"],
    ["C001", "Supermarket - Chandni Chowk", "customer", "28.6506", "77.2303", "28", "07:00", "11:00", "10", "D3"],
    ["C003", "Kirana Store - Sushant Lok", "customer", "28.462", "77.071", "8", "08:00", "17:00", "10", "D1"],
])

h("4. Step by step - uploading in the app")
for i, s in enumerate([
    "Open http://localhost:3000 and sign in (admin@vrp.local / ChangeMe123!).",
    "Click 'Data & network' in the left menu.",
    "Drag your CSV onto the dashed box, or click it and choose the file. Optionally type a dataset name first.",
    "If the file is valid, the dataset appears in 'Your datasets', the map shows suppliers (purple squares), depots (white squares) and customers (blue dots), "
    "and the dashed purple lines show supplier -> depot links read from Neo4j.",
    "If the file has problems, a red box lists the exact rows and reasons. Fix the CSV and upload again - nothing is saved from an invalid file.",
    "Go to 'Optimise', check the fleet and settings, and press 'Run optimisation'. Then open Dashboard, Supply chain graph, Sensitivity and AI Studio.",
    "No file yet? Use 'Download Template' (a button next to the name box) or click one of the sample chips under 'Or try a sample'.",
], 1):
    d.add_paragraph(s, style="List Number")

h("5. Validation rules and common errors")
table([
    ["Message you may see", "Cause", "Fix"],
    ["Missing required column(s): lat, lon", "Header row has no latitude / longitude column.", "Add columns named lat and lon."],
    ["lat/lon must be numbers", "Text such as 'abc', or a comma used as decimal separator (28,61).", "Use a dot: 28.61"],
    ["lat/lon out of range", "Latitude outside -90..90 or longitude outside -180..180 (often lat and lon swapped).", "Check the order; India is about lat 8-37, lon 68-97."],
    ["demand must be >= 0", "Negative quantity.", "Use 0 or a positive number."],
    ["time window end is before start", "tw_end earlier than tw_start.", "Swap / correct the times (HH:MM)."],
    ["Duplicate id", "Two rows share the same id.", "Make ids unique."],
    ["Too many rows (limit 500)", "File bigger than the limit.", "Split the file or raise MAX_LOCATIONS in .env."],
    ["Total demand exceeds total fleet capacity (when optimising)", "Not enough vehicles for the demand.", "Add vehicles / raise capacity on Optimise, or tick 'Allow unserved customers'."],
])
p("The file sample-data/invalid/demo_invalid_rows.csv contains deliberate mistakes - upload it in the demo to show how validation works.")

h("6. Demo files that come with the project")
table([
    ["File", "What it is"],
    ["sample-data/delhi_ncr_fmcg_58_stores.csv", "Main demo: FMCG distribution in Delhi NCR - 2 suppliers, 3 depots, 58 stores (kirana, supermarkets, modern trade, wholesale), time windows and demand. 63 rows."],
    ["sample-data/chicago_distribution_40.csv", "Smaller US example - 2 suppliers, 2 depots, 40 stores."],
    ["sample-data/chicago_distribution_90.csv", "Larger US example - 90 stores, good for showing heavier optimisation."],
    ["sample-data/invalid/demo_invalid_rows.csv", "Deliberately wrong file to show the validation messages."],
])
p("Important: the demo files use REAL place names and real approximate coordinates (neighbourhood level), but the demand quantities, store types "
  "and time windows are simulated - they are not records of an actual company. To show a real case, replace them with your own data (next section).", bold=True)

h("7. Using your own real data")
bullets([
    "Export your customer / store list from Excel or ERP and keep only the columns above (Excel: File > Save As > CSV UTF-8).",
    "Get latitude / longitude: in Google Maps right-click the place and click the numbers at the top of the menu to copy them; or use a geocoding add-in for many addresses at once.",
    "Mark each row as supplier, depot or customer; put the supplying plant in the depot's 'parent' column.",
    "Use one unit for demand everywhere and make sure the vehicle capacity on the Optimise page uses the same unit.",
    "Time windows are optional; leave blank for 'any time during the working day'.",
    "The 'before' (legacy) plan is built from the file order: customers are assigned to their 'parent' depot and loaded in the order they appear. "
    "Keep your current dispatch order in the file if you want an honest before / after comparison.",
])

h("8. Notes")
bullets([
    "Distances are straight-line (haversine) distance multiplied by a road-circuity factor (default 1.3) - not exact road distances. Map lines are straight segments between stops.",
    "Costs use the numbers on the Optimise page (fixed cost per vehicle, cost per km, driver cost per hour). They are shown with a $ sign as a label; treat them as any currency.",
    "Everything uploaded is private to your login.",
])
out = Path(__file__).resolve().parent.parent / "docs" / "CSV_Upload_Guide.docx"
d.save(out); print(out)
