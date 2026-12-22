"""Builds demo CSVs for Mumbai, Hyderabad, Chennai and Pune into demo-cities/.
Place names + coordinates are real (neighbourhood level); demand, outlet types and time windows are simulated
per industry scenario (pharma, electronics, beverages, auto parts)."""
import csv, random
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "demo-cities"; OUT.mkdir(exist_ok=True)

CITIES = {
"mumbai_pharma_48_outlets": dict(seed=3,
  suppliers=[("S1","Taloja MIDC Pharma Plant",19.0700,73.1200),("S2","Bhiwandi Packaging & Cold-chain Warehouse",19.2967,73.0630)],
  depots=[("D1","Andheri (MIDC) DC - Western Suburbs",19.1180,72.8800,"S1"),("D2","Vashi DC - Navi Mumbai",19.0770,72.9980,"S1"),("D3","Thane (Wagle) DC - Central/North",19.2050,72.9600,"S2")],
  kinds=[("Retail Pharmacy",(3,12),[("08:00","12:00"),("09:00","13:00"),("10:00","16:00")],[8,10],5),("Hospital Pharmacy",(15,38),[("07:00","10:00"),("08:00","11:00")],[20,25],2),
         ("Chemist Chain Outlet",(8,20),[("09:00","14:00"),("10:00","17:00")],[10,12],3),("Diagnostic Lab",(2,8),[("07:00","10:00"),("08:00","11:00")],[8],1),("Nursing Home",(5,15),[("08:00","12:00")],[12],1)],
  places=[("Colaba",18.9067,72.8147),("Fort",18.9322,72.8350),("Churchgate",18.9322,72.8264),("Marine Lines",18.9440,72.8230),("Girgaon",18.9550,72.8150),("Malabar Hill",18.9548,72.7985),
   ("Worli",19.0176,72.8180),("Dadar",19.0178,72.8478),("Parel",18.9930,72.8370),("Lower Parel",18.9980,72.8300),("Mahim",19.0400,72.8400),("Bandra West",19.0596,72.8295),("Khar",19.0700,72.8370),
   ("Santacruz",19.0810,72.8410),("Vile Parle",19.0990,72.8440),("Andheri West",19.1360,72.8270),("Jogeshwari",19.1360,72.8490),("Goregaon",19.1663,72.8526),("Malad",19.1860,72.8485),
   ("Kandivali",19.2043,72.8520),("Borivali",19.2307,72.8567),("Dahisar",19.2500,72.8590),("Mira Road",19.2813,72.8561),("Powai",19.1176,72.9060),("Ghatkopar",19.0860,72.9080),
   ("Vikhroli",19.1100,72.9270),("Mulund",19.1726,72.9560),("Chembur",19.0522,72.9005),("Kurla",19.0728,72.8826),("Sion",19.0390,72.8619),("Matunga",19.0270,72.8570),("Byculla",18.9780,72.8330),
   ("Thane West",19.2183,72.9781),("Kalyan",19.2437,73.1355),("Dombivli",19.2183,73.0867),("Nerul",19.0330,73.0190),("Belapur",19.0230,73.0390),("Kharghar",19.0470,73.0660),
   ("Panvel",18.9894,73.1175),("Airoli",19.1590,72.9990),("Juhu",19.1075,72.8263),("Versova",19.1310,72.8110),("Lokhandwala",19.1430,72.8290),("Wadala",19.0170,72.8590),("Dharavi",19.0430,72.8530),
   ("Bhayandar",19.3010,72.8520),("Vasai",19.3919,72.8397),("Ghansoli",19.1250,73.0000)]),
"hyderabad_electronics_52_outlets": dict(seed=5,
  suppliers=[("S1","Patancheru Electronics Assembly Plant",17.5330,78.2640),("S2","Shamshabad Air-Cargo Warehouse",17.2403,78.4294)],
  depots=[("D1","Kukatpally DC - North-West",17.4948,78.3996,"S1"),("D2","Uppal DC - East",17.4000,78.5600,"S2"),("D3","Gachibowli DC - IT Corridor",17.4401,78.3489,"S2")],
  kinds=[("Electronics Retail Store",(10,30),[("10:00","14:00"),("11:00","17:00"),("10:00","20:00")],[15,20],5),("Mall Kiosk",(3,10),[("10:00","13:00"),("11:00","15:00")],[10],3),
         ("Authorised Service Centre",(6,18),[("09:00","13:00"),("10:00","16:00")],[15],2),("Distributor Hub",(35,70),[("08:00","16:00")],[25,30],1)],
  places=[("Banjara Hills",17.4156,78.4347),("Jubilee Hills",17.4325,78.4070),("Madhapur",17.4483,78.3915),("HITEC City",17.4435,78.3772),("Financial District",17.4180,78.3420),("Kondapur",17.4600,78.3640),
   ("Miyapur",17.4967,78.3590),("Kukatpally",17.4849,78.4138),("Begumpet",17.4440,78.4670),("Secunderabad",17.4399,78.4983),("Ameerpet",17.4375,78.4483),("SR Nagar",17.4400,78.4400),
   ("Somajiguda",17.4250,78.4580),("Abids",17.3900,78.4750),("Koti",17.3850,78.4800),("Charminar",17.3616,78.4747),("Dilsukhnagar",17.3688,78.5247),("LB Nagar",17.3457,78.5522),
   ("Uppal",17.4058,78.5591),("Nagole",17.3900,78.5600),("Tarnaka",17.4290,78.5320),("Habsiguda",17.4100,78.5450),("Malkajgiri",17.4500,78.5280),("Alwal",17.5000,78.5100),
   ("Kompally",17.5360,78.4870),("Bowenpally",17.4700,78.4750),("Sanath Nagar",17.4560,78.4400),("Mehdipatnam",17.3950,78.4400),("Tolichowki",17.4000,78.4100),("Attapur",17.3680,78.4290),
   ("Rajendranagar",17.3200,78.4000),("Shamshabad",17.2600,78.3900),("Manikonda",17.4030,78.3870),("Narsingi",17.3900,78.3600),("Nizampet",17.5160,78.3820),("Bachupally",17.5440,78.3650),
   ("Pragathi Nagar",17.5190,78.3880),("Chandanagar",17.4930,78.3300),("Lingampally",17.4930,78.3180),("Mallapur",17.4800,78.5800),("Saroornagar",17.3500,78.5300),("Moosapet",17.4650,78.4250),
   ("Balanagar",17.4710,78.4400),("Yousufguda",17.4350,78.4250),("Film Nagar",17.4150,78.4100),("Kothapet",17.3680,78.5400),("Hayathnagar",17.3290,78.6040),("Medchal",17.6300,78.4810),
   ("Ghatkesar",17.4400,78.6850),("Gachibowli",17.4401,78.3489),("Secunderabad Paradise",17.4410,78.4870),("Boduppal",17.4140,78.5830)]),
"chennai_beverages_50_outlets": dict(seed=7,
  suppliers=[("S1","Sriperumbudur Beverage Plant",12.9600,79.9420),("S2","Ennore Port Warehouse",13.2300,80.3250)],
  depots=[("D1","Ambattur DC - North-West",13.1143,80.1548,"S1"),("D2","Guindy DC - Central",13.0067,80.2206,"S1"),("D3","Sholinganallur DC - OMR South",12.9010,80.2279,"S2")],
  kinds=[("Kirana Store",(8,25),[("06:00","11:00"),("07:00","12:00"),("08:00","17:00")],[10,12],5),("Supermarket",(30,60),[("07:00","12:00"),("08:00","14:00")],[20,25],2),
         ("Restaurant / Hotel (HoReCa)",(15,40),[("06:00","10:00"),("07:00","11:00")],[15,20],2),("College / Office Canteen",(12,30),[("07:00","10:00"),("08:00","11:00")],[10],1),("Wholesale Outlet",(45,80),[("06:00","16:00")],[25,30],1)],
  places=[("T Nagar",13.0418,80.2341),("Anna Nagar",13.0850,80.2101),("Adyar",13.0012,80.2565),("Velachery",12.9815,80.2180),("Mylapore",13.0368,80.2676),("Nungambakkam",13.0569,80.2425),
   ("Egmore",13.0732,80.2609),("Kilpauk",13.0836,80.2430),("Perambur",13.1186,80.2330),("Royapuram",13.1130,80.2950),("Washermanpet",13.1180,80.2890),("Tondiarpet",13.1260,80.2900),
   ("Kodambakkam",13.0520,80.2250),("Vadapalani",13.0500,80.2120),("Porur",13.0382,80.1565),("Koyambedu",13.0694,80.1948),("Padi",13.1000,80.1850),("Avadi",13.1067,80.1098),
   ("Poonamallee",13.0473,80.0945),("Tambaram",12.9249,80.1000),("Chromepet",12.9516,80.1462),("Pallavaram",12.9675,80.1491),("Medavakkam",12.9200,80.1920),("Perungudi",12.9650,80.2461),
   ("Thoraipakkam",12.9400,80.2360),("Navalur",12.8460,80.2260),("Siruseri",12.8250,80.2270),("Thiruvanmiyur",12.9830,80.2594),("Besant Nagar",13.0003,80.2668),("Alandur",13.0030,80.2010),
   ("Saidapet",13.0213,80.2231),("Ashok Nagar",13.0370,80.2120),("Triplicane",13.0500,80.2790),("Mandaveli",13.0270,80.2600),("Madhavaram",13.1480,80.2300),("Manali",13.1670,80.2600),
   ("Thiruvottiyur",13.1600,80.3000),("Villivakkam",13.1080,80.2100),("Mogappair",13.0850,80.1700),("Maraimalai Nagar",12.7950,80.0250),("Guduvanchery",12.8430,80.0600),("Kelambakkam",12.7900,80.2200),
   ("Pammal",12.9700,80.1350),("Selaiyur",12.9050,80.1400),("Kovilambakkam",12.9420,80.2000),("Sholinganallur",12.9010,80.2279),("Ambattur Estate",13.0980,80.1600),("Guindy Industrial Estate",13.0100,80.2150),
   ("Thirumangalam",13.0850,80.2020),("Kotturpuram",13.0180,80.2420)]),
"pune_autoparts_46_dealers": dict(seed=9,
  suppliers=[("S1","Chakan Auto-Components Plant",18.7600,73.8600),("S2","Ranjangaon MIDC Warehouse",18.7130,74.2400)],
  depots=[("D1","Pimpri-Chinchwad DC - North-West",18.6298,73.7997,"S1"),("D2","Hadapsar DC - East",18.5089,73.9259,"S2"),("D3","Katraj DC - South",18.4500,73.8600,"S1")],
  kinds=[("Dealer Workshop",(15,45),[("09:00","13:00"),("10:00","16:00"),("09:00","18:00")],[20,25],5),("Authorised Service Centre",(10,30),[("09:00","12:00"),("10:00","14:00")],[15,20],3),
         ("Spares Counter",(4,14),[("10:00","13:00"),("11:00","17:00")],[10],3),("OEM Assembly Line (JIT)",(60,110),[("06:00","09:00"),("14:00","16:00")],[30],1)],
  places=[("Shivajinagar",18.5308,73.8475),("Deccan",18.5167,73.8400),("Camp",18.5150,73.8800),("Koregaon Park",18.5362,73.8938),("Kalyani Nagar",18.5463,73.9025),("Viman Nagar",18.5679,73.9143),
   ("Yerwada",18.5530,73.8800),("Kharadi",18.5510,73.9400),("Magarpatta",18.5130,73.9290),("Wanowrie",18.4950,73.8960),("Kondhwa",18.4650,73.8870),("Sinhgad Road",18.4780,73.8200),
   ("Kothrud",18.5074,73.8077),("Warje",18.4800,73.7970),("Baner",18.5590,73.7868),("Aundh",18.5580,73.8070),("Pashan",18.5380,73.7900),("Wakad",18.5990,73.7600),
   ("Hinjewadi",18.5912,73.7380),("Pimple Saudagar",18.5970,73.7950),("Chinchwad",18.6450,73.7850),("Akurdi",18.6483,73.7710),("Nigdi",18.6600,73.7720),("Bhosari",18.6460,73.8450),
   ("Moshi",18.6840,73.8470),("Talegaon",18.7350,73.6750),("Wagholi",18.5800,73.9800),("Lohegaon",18.5890,73.9200),("Dhanori",18.5990,73.9100),("Swargate",18.5018,73.8636),
   ("Market Yard",18.4880,73.8650),("Bibwewadi",18.4750,73.8590),("Undri",18.4600,73.9200),("Phursungi",18.4750,73.9680),("Loni Kalbhor",18.4800,74.0200),("Balewadi",18.5740,73.7790),
   ("Bavdhan",18.5130,73.7790),("Ravet",18.6500,73.7350),("Tathawade",18.6150,73.7550),("Sangvi",18.5800,73.8100),("Pune Station",18.5290,73.8744),("Mundhwa",18.5300,73.9300),
   ("Hadapsar Industrial Estate",18.5000,73.9400),("Pimpri Colony",18.6190,73.8000),("Dehu Road",18.7160,73.7370),("Katraj",18.4575,73.8650)]),
}
for key, c in CITIES.items():
    random.seed(c["seed"]); rows = [["id","name","type","lat","lon","demand","tw_start","tw_end","service_min","parent"]]
    for i,n,la,lo in c["suppliers"]: rows.append([i,n,"supplier",la,lo,0,"","","",""])
    for i,n,la,lo,p in c["depots"]: rows.append([i,n,"depot",la,lo,0,"05:00","21:00","",p])
    ks = c["kinds"]; w = [k[4] for k in ks]; pl = list(c["places"]); random.shuffle(pl)
    for n,(pn,la,lo) in enumerate(pl, 1):
        k = random.choices(ks, w)[0]; dem = random.randint(*k[1]); tw = random.choice(k[2]); sv = random.choice(k[3])
        dep = min(c["depots"], key=lambda d: (d[2]-la)**2 + (d[3]-lo)**2)[0]
        rows.append([f"C{n:03d}", f"{k[0]} - {pn}", "customer", la, lo, dem, tw[0], tw[1], sv, dep])
    f = OUT / f"{key}.csv"
    with f.open("w", newline="", encoding="utf-8") as fh: csv.writer(fh).writerows(rows)
    print(f.name, len(rows)-1, "rows,", len(pl), "customers, demand", sum(int(r[5]) for r in rows[1:]))
