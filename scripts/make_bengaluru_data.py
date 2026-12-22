"""Generates sample-data/bengaluru_fmcg_55_stores.csv - FMCG distribution network for Bengaluru (55 stores).
Locations are real localities (approximate centroids); demand, store type and time windows are simulated."""
import csv, random
from pathlib import Path
random.seed(23)
suppliers = [("S1", "Nelamangala Manufacturing Plant (Tumakuru Rd)", 13.0990, 77.3940), ("S2", "Electronic City Packaging Supplier", 12.8452, 77.6602)]
depots = [("D1", "Peenya DC (North-West)", 13.0330, 77.5200, "S1"), ("D2", "Whitefield DC (East)", 12.9910, 77.7300, "S1"), ("D3", "Bommasandra DC (South)", 12.8120, 77.6780, "S2")]
P = [("Indiranagar",12.9784,77.6408),("Koramangala",12.9352,77.6245),("Jayanagar",12.9250,77.5938),("JP Nagar",12.9063,77.5857),("BTM Layout",12.9166,77.6101),
("HSR Layout",12.9116,77.6389),("Marathahalli",12.9569,77.7011),("Whitefield",12.9698,77.7500),("KR Puram",13.0035,77.6960),("Hebbal",13.0358,77.5970),
("Yelahanka",13.1007,77.5963),("Malleshwaram",13.0035,77.5643),("Rajajinagar",12.9916,77.5520),("Basavanagudi",12.9422,77.5738),("Banashankari",12.9255,77.5468),
("Vijayanagar",12.9719,77.5350),("Yeshwanthpur",13.0285,77.5409),("Jalahalli",13.0480,77.5190),("Electronic City",12.8452,77.6602),("Bommanahalli",12.9081,77.6244),
("Sarjapur Road",12.9100,77.6870),("Bellandur",12.9258,77.6762),("Mahadevapura",12.9910,77.6970),("Hennur",13.0358,77.6400),("Banaswadi",13.0140,77.6480),
("RT Nagar",13.0210,77.5960),("Frazer Town",12.9980,77.6140),("MG Road",12.9756,77.6070),("Shivajinagar",12.9857,77.6057),("Richmond Town",12.9630,77.5970),
("Domlur",12.9610,77.6387),("Ulsoor",12.9810,77.6200),("CV Raman Nagar",12.9850,77.6640),("Kengeri",12.9170,77.4830),("Rajarajeshwari Nagar",12.9270,77.5190),
("Bannerghatta Road",12.8950,77.5990),("Kanakapura Road",12.8780,77.5670),("Nagarbhavi",12.9600,77.5110),("Peenya Industrial Area",13.0330,77.5200),("Dasarahalli",13.0420,77.5130),
("Sahakara Nagar",13.0620,77.5880),("Thanisandra",13.0580,77.6350),("Hoodi",12.9910,77.7160),("Brookefield",12.9650,77.7160),("Kadugodi",12.9980,77.7620),
("Varthur",12.9380,77.7420),("Harlur",12.9130,77.6500),("Devanahalli",13.2480,77.7130),("Hoskote",13.0707,77.7983),("Anekal",12.7090,77.6960),("Bidadi",12.7970,77.3880),
("Hosur Road Silk Board",12.9170,77.6230),("Kammanahalli",13.0140,77.6400),("Vidyaranyapura",13.0780,77.5550),("Yelahanka New Town",13.1000,77.5900)]
def pref(la, lo):
    best = min(depots, key=lambda d: (d[2]-la)**2 + (d[3]-lo)**2); return best[0]
windows = [("07:00","11:00"),("08:00","12:00"),("09:00","13:00"),("10:00","15:00"),("12:00","17:00"),("08:00","17:00")]
kinds = ["Kirana Store","Supermarket","Mini Mart","Wholesale Outlet","Modern Trade Store"]
rows = [["id","name","type","lat","lon","demand","tw_start","tw_end","service_min","parent"]]
for i,n,la,lo in suppliers: rows.append([i,n,"supplier",la,lo,0,"","","",""])
for i,n,la,lo,p in depots: rows.append([i,n,"depot",la,lo,0,"05:00","21:00","",p])
order = list(range(len(P))); random.shuffle(order)
for k, idx in enumerate(order, 1):
    n, la, lo = P[idx]; kind = random.choices(kinds,[4,3,3,1,2])[0]
    dem = random.randint(28,55) if kind in ("Wholesale Outlet","Supermarket") else random.randint(8,30)
    w = random.choice(windows)
    rows.append([f"C{k:03d}", f"{kind} - {n}", "customer", la, lo, dem, w[0], w[1], random.choice([10,12,15,20]), pref(la,lo)])
out = Path(__file__).resolve().parent.parent / "sample-data" / "bengaluru_fmcg_55_stores.csv"
with out.open("w", newline="", encoding="utf-8") as f: csv.writer(f).writerows(rows)
print(out, len(rows)-1, "rows; customers", len(P), "demand", sum(int(r[5]) for r in rows[1:]))
