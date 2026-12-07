import json, os, time, urllib.parse, urllib.request, urllib.error
from pathlib import Path
import pandas as pd

API = "https://api.openf1.org/v1"
ZAVODY = [(2024, "Monza")]
ENDPOINTY = ["drivers",
             "laps",
             "pit","stints",
             "race_control",
             "position",
             "intervals",
             "overtakes"]

def token():
    user, heslo = os.getenv("OPENF1_USER"), os.getenv("OPENF1_PASS")
    if not user:
        return None
    data = urllib.parse.urlencode({"username": user, "password": heslo}).encode()
    with urllib.request.urlopen("https://api.openf1.org/token", data=data, timeout=30) as r:
        return json.load(r)["access_token"]


TOKEN = token()

def get(path):
    for pokus in range(6):
        time.sleep(0.4)
        try:
            req = urllib.request.Request(f"{API}/{path}")
            if TOKEN:
                req.add_header("Authorization", f"Bearer {TOKEN}")
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return []
            if e.code in (429, 500, 502, 503):
                time.sleep(2 ** pokus)
                continue
            raise RuntimeError(f"OpenF1 HTTP {e.code}: {e.read().decode()[:300]}")
    raise RuntimeError(f"Nepodařilo se stáhnout {path}")

for rok, okruh in ZAVODY:
    session = get(f"sessions?year={rok}&circuit_short_name={okruh}&session_name=Race")[0]
    key = session["session_key"]
    out = Path("raw") / f"{rok}-{okruh.lower()}"
    out.mkdir(parents=True, exist_ok=True)
    print(f"{rok} {okruh}: session_key {key}")

    for ep in ENDPOINTY:
        df = pd.DataFrame(get(f"{ep}?session_key={key}"))
        df.to_csv(out / f"{ep}.csv", index=False)
        print(f"  {ep}: {len(df)} řádků")

    jezdci = pd.read_csv(out / "drivers.csv").driver_number
    loc = [pd.DataFrame(get(f"location?session_key={key}&driver_number={d}")) for d in jezdci]
    loc = pd.concat(loc, ignore_index=True)
    loc.to_csv(out / "location.csv", index=False)
    print(f"  location: {len(loc)} řádků")