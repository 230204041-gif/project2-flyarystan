"""
simulate_data.py - builds data_raw.csv for FlyArystan Project 2.

Simulated flight-leg log, summer 2026 (1 Jun - 31 Aug), anchored on public numbers:
  * Fleet: 28 Airbus A320-family aircraft (FlyArystan, May 2026, nur.kz / bizmedia.kz)
  * 188 seats per aircraft (FlyArystan A320 layout)
  * Target arrival on-time performance (OTP, arrival delay <= 15 min): ~84% in Jun-Aug 2026
    (FlyArystan / Eurocontrol, reported by Bizmedia, BES.media, DKNews, Sep 2026)
  * Route-level average delays of 12-37 min seen on FlightStats for FlyArystan domestic flights
  * Reactionary (knock-on) delay share of total departure delay ~45-50%
    (Eurocontrol CODA, July 2026: 8.7 of 18.0 min per flight)
Everything else (routes, block times, scheduled ground times, cause mix) is an assumption
written below. Random seed = 2026, so anyone who runs this gets the same file.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(2026)

MIN_TURN = 35          # minutes: minimum A320 ground time needed for a low-cost turnaround
SEATS = 188
START, END = pd.Timestamp("2026-06-01"), pd.Timestamp("2026-08-31")

# (hub, spoke): approximate block time in minutes (assumption, based on public schedules)
ROUTES = {
    ("ALA", "NQZ"): 100, ("ALA", "CIT"): 70, ("ALA", "SCO"): 175, ("ALA", "GUW"): 170,
    ("ALA", "AKX"): 150, ("ALA", "URA"): 180, ("ALA", "KGF"): 85,  ("ALA", "KZO"): 105,
    ("ALA", "UKK"): 85,  ("ALA", "PWQ"): 100, ("ALA", "KSN"): 140, ("ALA", "TAS"): 75,
    ("ALA", "KUT"): 260, ("NQZ", "CIT"): 115, ("NQZ", "SCO"): 160, ("NQZ", "GUW"): 140,
    ("NQZ", "AKX"): 115, ("NQZ", "KZO"): 110, ("NQZ", "UKK"): 85,  ("NQZ", "TAS"): 125,
    ("NQZ", "BUS"): 280, ("CIT", "SCO"): 160, ("CIT", "GUW"): 145, ("CIT", "KGF"): 105,
}
INTERNATIONAL = {"TAS", "KUT", "BUS"}
HUB_WEIGHTS = {"ALA": 0.55, "NQZ": 0.33, "CIT": 0.12}
# Scheduled ground time options (min) and summer weights: low-cost carriers schedule tight turns
GROUND_OPTIONS = np.array([35, 40, 45, 50, 55, 60, 75])
GROUND_WEIGHTS = np.array([0.20, 0.22, 0.20, 0.14, 0.10, 0.09, 0.05])
CAUSES = ["ground_handling", "technical", "atc_weather", "crew", "airport", "passenger"]
CAUSE_W = [0.30, 0.18, 0.25, 0.09, 0.10, 0.08]
CAUSE_SCALE = {"ground_handling": 18, "technical": 45, "atc_weather": 25,
               "crew": 22, "airport": 20, "passenger": 12}
P_PRIMARY = 0.165      # chance a leg gets its own (primary) delay; tuned to OTP ~84%

fleet = []
for i in range(28):
    neo = i < 13       # FlyArystan runs both A320ceo and A320neo
    fleet.append({"reg": f"AC{i+1:02d}", "type": "A320neo" if neo else "A320ceo",
                  "base": rng.choice(list(HUB_WEIGHTS), p=list(HUB_WEIGHTS.values()))})

def spokes_from(hub):
    return [(b, t) for (a, b), t in ROUTES.items() if a == hub]

rows = []
for day in pd.date_range(START, END):
    for ac in fleet:
        if rng.random() < 0.06:          # aircraft in maintenance / spare that day
            continue
        n_legs = rng.choice([4, 5, 6], p=[0.30, 0.45, 0.25])
        loc = ac["base"]
        sched_dep = day + pd.Timedelta(minutes=int(rng.integers(330, 480)))  # 05:30-08:00
        prev_arr_delay = 0.0
        prev_sched_arr = None
        out_spoke = None
        for leg in range(1, n_legs + 1):
            if loc == ac["base"] or out_spoke is None:
                opts = spokes_from(loc) if spokes_from(loc) else [(ac["base"], 100)]
                dest, block = opts[rng.integers(len(opts))]
                out_spoke = (loc, dest, block)
            else:
                dest, block = out_spoke[0], out_spoke[2]
            if leg == 1:
                ground = np.nan
                reactionary = 0.0
            else:
                ground = float(rng.choice(GROUND_OPTIONS, p=GROUND_WEIGHTS))
                sched_dep = prev_sched_arr + pd.Timedelta(minutes=ground)
                buffer = ground - MIN_TURN
                reactionary = max(0.0, prev_arr_delay - buffer)
            # primary delay of this leg
            if rng.random() < P_PRIMARY:
                cause = rng.choice(CAUSES, p=CAUSE_W)
                primary = float(rng.exponential(CAUSE_SCALE[cause])) + 3
                if rng.random() < 0.02:  # rare long disruption
                    primary += float(rng.uniform(120, 600))
            else:
                cause, primary = "none", 0.0
            dep_delay = max(-5.0, reactionary + primary + rng.normal(0, 3))
            dep_delay = round(dep_delay)
            arr_delay = round(dep_delay + rng.normal(-4, 6))   # schedules carry some block-time padding
            lf = float(np.clip(rng.normal(0.86, 0.07), 0.45, 1.0))
            rows.append({
                "flight_date": day.date().isoformat(),
                "aircraft_id": ac["reg"],
                "aircraft_type": ac["type"],
                "origin": loc, "destination": dest,
                "route_type": "international" if (dest in INTERNATIONAL or loc in INTERNATIONAL) else "domestic",
                "leg_of_day": leg,
                "sched_dep_time": sched_dep.strftime("%H:%M"),
                "sched_ground_min": ground,
                "block_time_min": block,
                "primary_cause": cause,
                "primary_delay_min": round(primary),
                "reactionary_delay_min": round(reactionary),
                "dep_delay_min": dep_delay,
                "arr_delay_min": arr_delay,
                "load_factor": round(lf, 3),
                "passengers": int(round(lf * SEATS)),
            })
            prev_arr_delay = arr_delay
            prev_sched_arr = sched_dep + pd.Timedelta(minutes=block)
            loc = dest

df = pd.DataFrame(rows)
df.insert(0, "flight_id", [f"F{i:06d}" for i in range(1, len(df) + 1)])
# (true values are kept only in memory; not saved)

# ---------- make the raw file messy on purpose (like a real export) ----------
raw = df.copy().astype(object)
n = len(raw)
CITY_RU = {"ALA": "Алматы", "NQZ": "Астана", "CIT": "Шымкент", "SCO": "Актау", "GUW": "Атырау",
           "AKX": "Актобе", "URA": "Уральск", "KGF": "Караганда", "KZO": "Кызылорда",
           "UKK": "Усть-Каменогорск", "PWQ": "Павлодар", "KSN": "Костанай", "TAS": "Ташкент",
           "KUT": "Кутаиси", "BUS": "Батуми"}
CITY_EN = {"ALA": "almaty", "NQZ": "astana", "CIT": "shymkent", "SCO": "aktau", "GUW": "atyrau",
           "AKX": "aktobe", "URA": "uralsk", "KGF": "karaganda", "KZO": "kyzylorda",
           "UKK": "oskemen", "PWQ": "pavlodar", "KSN": "kostanay", "TAS": "tashkent",
           "KUT": "kutaisi", "BUS": "batumi"}
for col in ["origin", "destination"]:
    r = rng.random(n)
    raw.loc[r < 0.15, col] = raw.loc[r < 0.15, col].map(CITY_RU)
    m = (r >= 0.15) & (r < 0.25)
    raw.loc[m, col] = raw.loc[m, col].map(CITY_EN)
r = rng.random(n)
d = pd.to_datetime(df["flight_date"])
raw.loc[r < 0.20, "flight_date"] = d[r < 0.20].dt.strftime("%d.%m.%Y")
m = (r >= 0.20) & (r < 0.28)
raw.loc[m, "flight_date"] = d[m].dt.strftime("%d %b %Y")
r = rng.random(n)
raw.loc[r < 0.10, "aircraft_type"] = raw.loc[r < 0.10, "aircraft_type"].str.replace("A320", "a320 ").str.upper()
r = rng.random(n)
raw.loc[r < 0.08, "dep_delay_min"] = raw.loc[r < 0.08, "dep_delay_min"].astype(str) + " мин"
raw.loc[rng.random(n) < 0.015, "dep_delay_min"] = np.nan          # missing
bad = rng.choice(n, 12, replace=False)
raw.loc[bad[:6], "dep_delay_min"] = 9999                            # impossible
raw.loc[bad[6:], "dep_delay_min"] = -999
r = rng.random(n)
raw.loc[r < 0.12, "load_factor"] = (df.loc[r < 0.12, "load_factor"] * 100).round(1).astype(str) + "%"
r = rng.random(n)
cause_map = {"ground_handling": "Наземное обслуживание", "technical": "TECHNICAL",
             "atc_weather": "ATC/Weather", "crew": "экипаж", "airport": "Airport", "passenger": "pax"}
m = r < 0.15
raw.loc[m, "primary_cause"] = raw.loc[m, "primary_cause"].map(lambda c: cause_map.get(c, c))
raw.loc[(raw["primary_cause"] == "none") & (rng.random(n) < 0.5), "primary_cause"] = np.nan
dups = raw.sample(frac=0.02, random_state=7)
raw = pd.concat([raw, dups]).sample(frac=1, random_state=11).reset_index(drop=True)
raw.to_csv("data_raw.csv", index=False)

# calibration check
otp = (df["arr_delay_min"] <= 15).mean()
pos = df["dep_delay_min"].clip(lower=0)
react_share = df["reactionary_delay_min"].sum() / df[["reactionary_delay_min", "primary_delay_min"]].sum().sum()
print(f"rows clean={len(df)}, raw={len(raw)}, OTP={otp:.3f}, avg dep delay={pos.mean():.1f}, reactionary share={react_share:.2f}")
