"""Generates sample-data/delhi_ncr_fmcg_58_stores.csv - a realistic FMCG distribution network for Delhi NCR.
Locations are real localities (approximate centroid coordinates); demand and time windows are simulated."""
import csv, random
from pathlib import Path

random.seed(11)
suppliers = [("S1", "Manesar Manufacturing Plant", 28.3540, 76.9360),
             ("S2", "Greater Noida Packaging Supplier", 28.4744, 77.5040)]
depots = [("D1", "Gurugram DC (Udyog Vihar)", 28.5020, 77.0850, "S1"),
          ("D2", "Noida DC (Sector 63)", 28.6270, 77.3790, "S2"),
          ("D3", "Delhi North DC (Narela)", 28.8530, 77.0920, "S1")]
# (name, lat, lon, preferred depot)
stores = [
 ("Connaught Place", 28.6315, 77.2167, "D3"), ("Karol Bagh", 28.6519, 77.1909, "D3"), ("Lajpat Nagar", 28.5677, 77.2433, "D2"),
 ("Saket", 28.5245, 77.2066, "D1"), ("Dwarka Sector 10", 28.5810, 77.0575, "D1"), ("Rohini Sector 7", 28.7150, 77.1120, "D3"),
 ("Pitampura", 28.7000, 77.1315, "D3"), ("Janakpuri", 28.6219, 77.0878, "D1"), ("Rajouri Garden", 28.6492, 77.1219, "D3"),
 ("Vasant Kunj", 28.5200, 77.1580, "D1"), ("Nehru Place", 28.5491, 77.2518, "D2"), ("Mayur Vihar", 28.6086, 77.2950, "D2"),
 ("Laxmi Nagar", 28.6304, 77.2770, "D2"), ("Preet Vihar", 28.6410, 77.2950, "D2"), ("Shahdara", 28.6735, 77.2890, "D2"),
 ("Model Town", 28.7160, 77.1930, "D3"), ("Civil Lines", 28.6810, 77.2250, "D3"), ("Chandni Chowk", 28.6506, 77.2303, "D3"),
 ("Green Park", 28.5594, 77.2063, "D1"), ("Hauz Khas", 28.5494, 77.2001, "D1"), ("Greater Kailash", 28.5483, 77.2340, "D1"),
 ("Okhla Phase 1", 28.5355, 77.2750, "D2"), ("Vikaspuri", 28.6430, 77.0700, "D1"), ("Paschim Vihar", 28.6685, 77.1040, "D3"),
 ("Mukherjee Nagar", 28.7060, 77.2090, "D3"), ("Badarpur", 28.4930, 77.3040, "D2"), ("Najafgarh", 28.6090, 76.9790, "D1"),
 ("Bawana", 28.7980, 77.0450, "D3"), ("Burari", 28.7550, 77.2000, "D3"), ("Mangolpuri", 28.6950, 77.0820, "D3"),
 ("Gurugram Sohna Road", 28.4170, 77.0400, "D1"), ("Gurugram Golf Course Rd", 28.4400, 77.1000, "D1"), ("Gurugram MG Road", 28.4800, 77.0800, "D1"),
 ("Gurugram Sector 56", 28.4240, 77.1060, "D1"), ("Gurugram Sector 14", 28.4650, 77.0300, "D1"), ("Gurugram DLF Phase 3", 28.4930, 77.0980, "D1"),
 ("Manesar Town", 28.3600, 76.9400, "D1"), ("Palam Vihar", 28.5100, 77.0200, "D1"), ("Sushant Lok", 28.4620, 77.0710, "D1"),
 ("Badshahpur", 28.3980, 77.0560, "D1"), ("Gurugram Sector 82", 28.3890, 76.9970, "D1"),
 ("Noida Sector 18", 28.5700, 77.3210, "D2"), ("Noida Sector 62", 28.6270, 77.3650, "D2"), ("Noida Sector 137", 28.5120, 77.4060, "D2"),
 ("Greater Noida Alpha 1", 28.4730, 77.5090, "D2"), ("Indirapuram", 28.6450, 77.3680, "D2"), ("Vaishali", 28.6450, 77.3400, "D2"),
 ("Vasundhara", 28.6600, 77.3700, "D2"), ("Raj Nagar Extension", 28.6900, 77.4400, "D2"), ("Kaushambi", 28.6450, 77.3230, "D2"),
 ("Sahibabad", 28.6740, 77.3550, "D2"), ("Faridabad NIT", 28.3920, 77.3100, "D2"), ("Faridabad Sector 15", 28.4090, 77.3140, "D2"),
 ("Ballabgarh", 28.3400, 77.3190, "D2"), ("Faridabad Sector 16", 28.4140, 77.3200, "D2"), ("Dadri", 28.5560, 77.5540, "D2"),
 ("Noida Sector 50", 28.5700, 77.3600, "D2"), ("Noida Sector 76", 28.5640, 77.3870, "D2"),
]
windows = [("07:00", "11:00"), ("08:00", "12:00"), ("09:00", "13:00"), ("10:00", "15:00"), ("12:00", "17:00"), ("08:00", "17:00")]
kinds = ["Kirana Store", "Supermarket", "Mini Mart", "Wholesale Outlet", "Modern Trade Store"]
out = Path(__file__).resolve().parent.parent / "sample-data" / "delhi_ncr_fmcg_58_stores.csv"
rows = [["id", "name", "type", "lat", "lon", "demand", "tw_start", "tw_end", "service_min", "parent"]]
for i, n, la, lo in suppliers: rows.append([i, n, "supplier", la, lo, 0, "", "", "", ""])
for i, n, la, lo, p in depots: rows.append([i, n, "depot", la, lo, 0, "05:00", "21:00", "", p])
order = list(range(len(stores))); random.shuffle(order)   # shuffled = unplanned dispatch order (legacy baseline)
for k, idx in enumerate(order, 1):
    n, la, lo, d = stores[idx]
    kind = random.choices(kinds, [4, 3, 3, 1, 2])[0]
    big = kind in ("Wholesale Outlet", "Supermarket")
    dem = random.randint(28, 55) if big else random.randint(8, 30)
    w = random.choice(windows)
    rows.append([f"C{k:03d}", f"{kind} - {n}", "customer", la, lo, dem, w[0], w[1], random.choice([10, 12, 15, 20]), d])
out.parent.mkdir(exist_ok=True)
with out.open("w", newline="", encoding="utf-8") as f: csv.writer(f).writerows(rows)
print(out, len(rows) - 1, "rows;", "total demand", sum(int(r[5]) for r in rows[1:]))
