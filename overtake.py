from itertools import combinations
import argparse
import pandas as pd
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("--track", action="store_true", help="vykreslit okruh, předjetí a startovní rošt")
args = parser.parse_args()

ISO_FORMAT = "ISO8601"
LINK = "raw/2024-monza/"
HOLD_POSITION = 3
MIN_GAP = 50
LAP_TOLERANCE = 0.03
MATCH_WINDOW = 15
PIT_BEFORE = 5
PIT_AFTER = 15

def load(link):
    return pd.read_csv(LINK + link)

loc = load("location.csv")
laps = load("laps.csv")
drivers = load("drivers.csv")
race_control = load("race_control.csv")
pit = load("pit.csv")
ot = load("overtakes.csv")
pneu = load("stints.csv")

loc["date"] = pd.to_datetime(loc["date"], format=ISO_FORMAT)
laps["date_start"] = pd.to_datetime(laps["date_start"], format=ISO_FORMAT)
race_control["date"] = pd.to_datetime(race_control["date"], format=ISO_FORMAT)
pit["date"] = pd.to_datetime(pit["date"], format=ISO_FORMAT)
ot["date"] = pd.to_datetime(ot["date"], format=ISO_FORMAT)

names = drivers.set_index("driver_number")["full_name"]

start = race_control.loc[race_control["message"] == "SESSION STARTED", "date"].iloc[0]
end = race_control.loc[race_control["message"] == "SESSION FINISHED", "date"].iloc[0]

# Nulové jsou pouze v garáži, mimo závod
nulove = (loc["x"] == 0) & (loc["y"] == 0)

v_zavode = (loc["date"] >= start) & (loc["date"] <= end)

loc = loc[v_zavode & ~nulove]

starts = laps[laps["lap_number"] >= 2].dropna(subset=["date_start"])
near = pd.merge_asof(
    starts.sort_values("date_start"),
    loc[["date", "driver_number", "x", "y"]].sort_values("date"),
    left_on="date_start",right_on="date",
    by="driver_number",
    direction="nearest"
)

Px = near["x"].median()
Py = near["y"].median()

near["r"] = np.sqrt((near["x"] - Px)**2 + (near["y"] - Py)**2)

# print(Px, Py)
# print(near["r"].describe())

loc = loc.sort_values(["driver_number", "date"])
loc["dt"] = loc.groupby("driver_number")["date"].diff().dt.total_seconds()
loc = loc.sort_values("date")

laps = laps.dropna(subset=["date_start"]).sort_values("date_start")
laps = laps[["driver_number", "lap_number", "date_start"]]

loc = pd.merge_asof(
    loc, laps,
    left_on="date", right_on="date_start",
    by="driver_number",
    direction="backward"
)

# Každý jezdec měl 2 kola bez lap_number
""" without_lap = loc["lap_number"].isna()
print(without_lap.sum())
print(loc[without_lap]["driver_number"].value_counts()) """
loc["lap_number"] = loc["lap_number"].fillna(1).astype(int)

loc = loc.sort_values(["driver_number", "date"])
# Vzdálenost mezi body *d*
loc["dx"] = loc.groupby("driver_number")["x"].diff()
loc["dy"] = loc.groupby("driver_number")["y"].diff()
loc["d"] = np.sqrt(loc["dx"]**2 + loc["dy"]**2)

# print(loc["d"].describe())

# Poznatek: pravděpodobné mezery v date ~ Max 3152 odkazuje na skok o 315m za 0,25s

# 76898               3 2024-09-01 13:20:08.688+00:00          12  0.340  2323.966007
# Absurdní v dt 0.3 ujel 315m ~ 3800km/h

# Původně 400 -> chytalo to šum v date 23k bodů
loc["speed"] = ((loc["d"]/10)/ loc["dt"] * 3.6)
err_speed = loc["speed"] > 1000
loc.loc[err_speed, "d"] = 0

first_point = loc["lap_number"] != loc.groupby("driver_number")["lap_number"].shift(1)
along = ((loc["x"] - Px) * loc["dx"] + (loc["y"] - Py) * loc["dy"]) / loc["d"]
cross = first_point & (loc["lap_number"] >= 2) & along.notna()
loc["rest"] = 0.0
loc.loc[cross, "rest"] = loc.loc[cross, "d"] - along[cross]
loc.loc[cross, "d"] = along[cross]

lap_length = loc.groupby(["driver_number", "lap_number"])["d"].sum()
L = lap_length.median()

# s(t) vzdálenost od začátku kola.. součet d pro jezdce v kole
loc["d"] = loc["d"].fillna(0)
loc["s"] = loc.groupby(["driver_number", "lap_number"])["d"].cumsum()

lap_sum = loc.groupby(["driver_number", "lap_number"])["d"].sum()
lap_rest = loc.groupby(["driver_number", "lap_number"])["rest"].sum()
lap_full = lap_sum + lap_rest.groupby(level=0).shift(-1).fillna(0)
lap_total = pd.Series(list(zip(loc["driver_number"], loc["lap_number"])), index=loc.index).map(lap_full)

# 1. kolo se nenormalizuje – začíná na roštu, ne na čáře, takže jeho délka != L
complete = ((lap_total - L).abs() < LAP_TOLERANCE * L) & (loc["lap_number"] >= 2)
loc["s_norm"] = loc["s"]
loc.loc[complete, "s_norm"] = loc.loc[complete, "s"] * L / lap_total[complete]

loc["D"] = (loc["lap_number"] - 1) * L + loc["s_norm"]

""" V čase 0 měli všichni D = 0, což je částečně správně, ale od svých startovních míst, ne podle cílové čáry """
first_lap = loc["lap_number"] == 1
first_lap_distance = loc[first_lap].groupby("driver_number")["s_norm"].max()
# Rošt leží na rovince za čarou měření -> náskok g = přímá vzdálenost startovního místa od čáry.
# Součet d přes celé 1. kolo je zatížen chybou ±80 m (> rozestup na roštu 8 m),
# proto 1. kolo natáhneme tak, aby začínalo v g a končilo v L.
grid_xy = loc[first_lap].groupby("driver_number")[["x", "y"]].first()
g = np.sqrt((grid_xy["x"] - Px)**2 + (grid_xy["y"] - Py)**2)
dn = loc.loc[first_lap, "driver_number"]
loc.loc[first_lap, "D"] = dn.map(g) + loc.loc[first_lap, "s_norm"] * (L - dn.map(g)) / dn.map(first_lap_distance)

result = loc.groupby("driver_number")["D"].max().sort_values(ascending=False).reset_index()
result["name"] = result["driver_number"].map(names)

# print(result)
""" Pořadí podle D = pořadí na trati, sedí s oficiálním výsledkem
až na MAG/ALB a RIC/COL, ty vysvětlují časové penalizace
(MAG +10 s v 25. kole, RIC +5 s a +10 s v 9. a 18. kole). """

# Časová osa
axis = pd.date_range(start,end, freq="500ms")
inter_axis = (axis - start).total_seconds()
loc["t"] = (loc["date"] - start).dt.total_seconds()
# print(loc["t"].describe())

distance_dict = {}

for number in loc["driver_number"].unique():
    driver = loc[loc["driver_number"] == number]
    distance_dict[number] = np.interp(inter_axis, driver["t"], driver["D"])
    
distance_dict = pd.DataFrame(distance_dict, index=inter_axis)
""" print(distance_dict.head())
print(distance_dict.shape) """

# print(distance_dict.iloc[0].sort_values(ascending=False))
# print(result)

position = distance_dict.rank(axis=1, ascending=False)
change = position.diff()

""" 614 oproti 225 z overtake z OpenF1
- kmitání jezdců
- zastávky v boxes
- odstoupení Tsunody během závodu
- 1. kolo"""

events = []
for driver0, driver1 in combinations(distance_dict.columns, 2):
    diff = distance_dict[driver0] - distance_dict[driver1]
    sign = np.sign(diff)
    swap = sign.diff()
    
    for time in swap[swap == 2].index:
        events.append({"t": time, "attacker": driver0, "defender": driver1})
    for time in swap[swap == -2].index:
        events.append({"t": time, "attacker": driver1, "defender": driver0})
        
events = pd.DataFrame(events)

events_all = events.copy()
""" print(len(events))
print(events.head(20)) """
# Stále kmitá

def event_lap(r):
    return int(distance_dict.loc[r["t"], r["attacker"]] // L) + 1

def holds(row):
    t2 = row["t"] + HOLD_POSITION
    if t2 > distance_dict.index[-1]:
        return False
    gap = distance_dict.loc[t2, row["attacker"]] - distance_dict.loc[t2, row["defender"]]
    return gap > MIN_GAP

def stopped(row):
    t2 = row["t"] + HOLD_POSITION
    if t2 > distance_dict.index[-1]:
        return False
    moved = distance_dict.loc[t2, row["defender"]] - distance_dict.loc[row["t"], row["defender"]]
    return moved < 100

# Vyhodnoceno 206 událostí jako kmitání které nelze počítat do skutečných odhadů
events["holds"] = events.apply(holds, axis=1)
events = events[events["holds"]].sort_values("t")
events["lap"] = events.apply(event_lap, axis=1)

events["lap1"] = events["lap"] == 1

# Byl pilot v daný čas v pitu
def in_pit(driver, t):
    p = pit[pit["driver_number"] == driver]
    return ((p["t_in"] <= t) & (t <= p["t_out"])).any()

# Dodání pit stopů
pit["t"] = (pit["date"] - start).dt.total_seconds()
pit["t_in"] = pit["t"] - pit["lane_duration"] - PIT_BEFORE
pit["t_out"] = pit["t"] + PIT_AFTER

events["pit"] = events.apply(lambda r: in_pit(r["attacker"], r["t"]) or in_pit(r["defender"], r["t"]), axis=1)
events["stopped"] = events.apply(stopped, axis=1)

clean = events[~events["lap1"] & ~events["pit"] & ~events["stopped"]].copy()
# print(clean["lap"].value_counts().sort_index())

clean["s_event"] = clean.apply(lambda r: distance_dict.loc[r["t"], r["attacker"]] % L, axis=1)

def time_gap(att, dfd):
    D_att = distance_dict[att].values
    D_dfd = distance_dict[dfd].cummax().values
    t_dfd = np.interp(D_att, D_dfd, inter_axis)
    gap = inter_axis - t_dfd

    ahead = D_dfd - D_att
    valid = (ahead > 0) & (ahead < L / 2)
    return pd.Series(np.where(valid, gap, np.nan), index=inter_axis)

opps = []

# 62 momentů pilota 81 a 4 pod 1s
# print((time_gap(81,4) < 1).sum())

for att in distance_dict.columns:
    for dfd in distance_dict.columns:
        if att == dfd:
            continue
        g = time_gap(att, dfd)
        lap = (distance_dict[att] // L + 1).astype(int)
        close = g < 1
        for k in lap[close].unique():
            in_lap = g[lap == k]
            gap_start = in_lap.iloc[0]                 # mezera v prvním okamžiku kola
            if np.isnan(gap_start):                    # na začátku kola nebyl za obráncem
                continue
            opps.append({"attacker": att, "defender": dfd, "lap": k,
                        "gap_start": gap_start})

opps = pd.DataFrame(opps)
opps = opps[opps["lap"] >= 2]

# Oba piloti byli ve stejnem kole
pit_laps = set(zip(pit["driver_number"], pit["lap_number"]))
# Přidávám následující kolo: pilot na studených pneu nebojuje, a není to běžné
pit_laps |= {(d, l + 1) for d, l in pit_laps}

# Oba piloti byli ve stejnem kole v pitu
def pit_lap(r):
    return (r["attacker"], r["lap"]) in pit_laps or (r["defender"], r["lap"]) in pit_laps

# Finální filtrace 
opps = opps[~opps.apply(pit_lap, axis=1)]

done = clean[["attacker", "defender", "lap"]].drop_duplicates()
done["overtake"] = 1

opps = opps.merge(done, on=["attacker", "defender", "lap"], how="left")
opps["overtake"] = opps["overtake"].fillna(0).astype(int)

check = clean.merge(opps, on=["attacker", "defender", "lap"], how="left")

near_line = (clean["s_event"] < 2000) | (clean["s_event"] > L - 2000)
# print(near_line.sum(), len(clean))
#Skoro 50% overtaků se podle near_line stali přesne v okruhu +-200m okolo čáry

def tyres(driver, lap):
    s = pneu[(pneu["driver_number"] == driver) &
               (pneu["lap_start"] <= lap) & (lap <= pneu["lap_end"])]
    if s.empty:
        return None, np.nan
    s = s.iloc[0]
    age = s["tyre_age_at_start"] + (lap - s["lap_start"])
    return s["compound"], age

opps[["att_comp", "att_age"]] = opps.apply(lambda r: pd.Series(tyres(r["attacker"], r["lap"])), axis=1)
opps[["dfd_comp", "dfd_age"]] = opps.apply(lambda r: pd.Series(tyres(r["defender"], r["lap"])), axis=1)

opps["tyre_age_diff"] = opps["dfd_age"] - opps["att_age"]

hardness = {"SOFT": 1, "MEDIUM": 2, "HARD": 3}
opps["compound_diff"] = opps["dfd_comp"].map(hardness) - opps["att_comp"].map(hardness)

print(opps[["tyre_age_diff", "compound_diff"]].describe())
print(opps["compound_diff"].value_counts())

opps["race"] = "2024-monza"
opps[["race", "attacker", "defender", "lap", "gap_start",
      "tyre_age_diff", "compound_diff", "overtake"]].to_csv("opportunities.csv", index=False)

if args.track:
    import monza_track
    monza_track.plot(loc, clean, distance_dict, drivers, load("position.csv"), Px, Py)