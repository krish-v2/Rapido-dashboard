"""Simulated Rapido ride data for Delhi-NCR.

Zones, coordinates and the weather/peak-hour patterns are modelled on real Delhi
conditions, but every ride is SIMULATED. Rapido does not publish ride-level data.
Run:  python generate_data.py
"""
import numpy as np
import pandas as pd
from pathlib import Path

OUT = Path(__file__).parent / "data" / "rides.csv.gz"

# name: (lat, lon, demand weight)
ZONES = {
    "Connaught Place": (28.6315, 77.2167, 1.6), "Karol Bagh": (28.6519, 77.1909, 1.1),
    "Chandni Chowk": (28.6506, 77.2303, 0.9), "New Delhi Station": (28.6431, 77.2197, 1.2),
    "Lajpat Nagar": (28.5677, 77.2433, 1.1), "Saket": (28.5245, 77.2066, 1.2),
    "Hauz Khas": (28.5494, 77.2001, 1.0), "Nehru Place": (28.5491, 77.2518, 1.2),
    "Vasant Kunj": (28.5200, 77.1590, 0.8), "IGI Airport": (28.5562, 77.1000, 1.3),
    "Dwarka": (28.5823, 77.0500, 1.2), "Janakpuri": (28.6219, 77.0878, 0.9),
    "Rohini": (28.7041, 77.1025, 1.1), "Pitampura": (28.7000, 77.1318, 0.9),
    "Anand Vihar": (28.6469, 77.3160, 1.1), "Laxmi Nagar": (28.6304, 77.2773, 1.0),
    "Mayur Vihar": (28.6089, 77.2945, 0.9), "Noida Sec-62": (28.6270, 77.3649, 1.3),
    "Noida Sec-18": (28.5708, 77.3260, 1.2), "Gurugram Cyber City": (28.4950, 77.0890, 1.5),
}
# name: (base fare Rs, Rs per km)
SERVICES = {"Bike": (20, 6.5), "Auto": (30, 11), "Cab Economy": (50, 14),
            "Cab Premium": (70, 19), "Cab XL": (90, 24)}
HOUR_W = np.array([.6, .35, .25, .2, .3, .6, 1.2, 2.4, 3.6, 3.2, 2.2, 1.9, 1.9, 1.9,
                   1.8, 2.0, 2.5, 3.4, 3.8, 3.0, 2.2, 1.6, 1.1, .8])
CAP_R = ["Drop too far", "Pickup too far", "Captain not responding", "Asked for extra fare"]
CUS_R = ["Wait time too long", "Changed plans", "Booked by mistake", "Found another ride"]
WEATHER = ["Clear", "Cloudy", "Light Rain", "Heavy Rain", "Fog", "Heatwave"]
# monthly weather mix, modelled on Delhi seasons (winter fog, summer heat, monsoon Jul-Sep)
_M = {1: [.35, .15, .05, 0, .45, 0], 2: [.5, .2, .1, 0, .2, 0], 3: [.6, .2, .1, 0, .05, .05],
      4: [.6, .1, .05, 0, 0, .25], 5: [.45, .1, .05, 0, 0, .4], 6: [.3, .2, .15, .05, 0, .3],
      7: [.1, .3, .3, .3, 0, 0], 8: [.1, .3, .3, .3, 0, 0], 9: [.2, .3, .3, .2, 0, 0],
      10: [.6, .2, .1, .03, .07, 0], 11: [.5, .15, .03, 0, .32, 0], 12: [.35, .15, .05, 0, .45, 0]}
# per weather type (same order as WEATHER): demand multiplier, surge add, cancel-prob add, extra wait (min)
# These effects are ASSUMPTIONS for the simulation, not measured Rapido numbers.
FX = {k: np.array(v) for k, v in dict(demand=[1, 1.03, 1.2, 1.45, .9, 1.1], surge=[0, 0, .15, .45, .1, .05],
                                      cancel=[0, 0, .04, .12, .03, 0], wait=[0, 0, 2, 5, 1.5, 0]).items()}


def _haversine(a, b, c, d):
    a, b, c, d = map(np.radians, (a, b, c, d))
    x = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(x))


def generate(n=300_000, seed=42):
    rng = np.random.default_rng(seed)
    days = pd.date_range("2025-01-01", "2026-11-30")
    # one weather type per day
    wp = np.array([_M[m] for m in days.month])
    wi = np.minimum((rng.random(len(days))[:, None] > (wp / wp.sum(1, keepdims=True)).cumsum(1)).sum(1), 5)
    growth = 1 + 0.6 * np.arange(len(days)) / len(days)
    w = growth * np.array([1.05, 1.05, 1.05, 1.08, 1.12, .88, .8])[days.dayofweek] * FX["demand"][wi]
    di = rng.choice(len(days), n, p=w / w.sum())
    hr = rng.choice(24, n, p=HOUR_W / HOUR_W.sum())
    ts = days[di] + pd.to_timedelta(hr * 60 + rng.integers(0, 60, n), unit="m")
    wr = wi[di]
    rain = np.isin(wr, [2, 3])
    peak = np.isin(hr, [8, 9, 10, 17, 18, 19, 20])

    names = list(ZONES)
    lat, lon, wt = (np.array([ZONES[k][i] for k in names]) for i in range(3))
    # rainfall (mm/day) differs by area: some areas flood while others stay dry on the same day
    base_mm = np.array([0, 0, 6, 60, 0, 0])[wi][:, None]
    zr = base_mm * rng.lognormal(0, .55, (len(days), len(names)))
    pw = wt[None, :] * (1 + .5 * np.clip(zr[di], 0, 100) / 100)
    pi = np.minimum((rng.random(n)[:, None] > (pw / pw.sum(1, keepdims=True)).cumsum(1)).sum(1), len(names) - 1)
    mm = zr[di, pi]
    ri = np.clip(mm, 0, 100) / 100
    dj = rng.choice(len(names), n, p=wt / wt.sum())
    dj = np.where(dj == pi, (dj + rng.integers(1, len(names), n)) % len(names), dj)
    dist = np.maximum(1.2, _haversine(lat[pi], lon[pi], lat[dj], lon[dj]) * 1.35
                      * rng.uniform(.95, 1.1, n)).round(1)

    # service choice depends on trip length
    bucket = np.select([dist < 8, dist < 18], [0, 1], 2)
    P = np.array([[.45, .30, .17, .05, .03], [.30, .20, .30, .12, .08], [.12, .08, .40, .25, .15]])
    sidx = np.minimum((rng.random(n)[:, None] > P[bucket].cumsum(1)).sum(1), 4)
    svc = np.array(list(SERVICES))[sidx]
    B = np.array([v[0] for v in SERVICES.values()])[sidx]
    K = np.array([v[1] for v in SERVICES.values()])[sidx]
    surge = (1 + FX["surge"][wr] + .25 * ri + .2 * peak + rng.gamma(2, .04, n)).round(2)
    fare = ((B + K * dist) * surge).round(0)
    wait = np.round(rng.lognormal(1.3, .45, n) + FX["wait"][wr] + 6 * ri + 2 * peak, 1)

    # cancellations: worse in rain, peak hours, far-flung hubs, and for autos
    hot = np.isin(np.array(names)[pi], ["Noida Sec-62", "Gurugram Cyber City", "IGI Airport", "Anand Vihar"])
    pc = .10 + FX["cancel"][wr] + .10 * ri + .04 * peak + .05 * hot + .06 * (svc == "Auto") - .02 * (svc == "Bike")
    r = rng.random(n)
    status = np.where(r < pc, "Cancelled", np.where(r < pc + .05, "Incomplete", "Completed"))
    cap = rng.random(n) < np.clip(.55 + .15 * rain + .10 * (svc == "Auto"), 0, .9)
    cancelled = status == "Cancelled"
    reason = np.where(cap, rng.choice(CAP_R, n), rng.choice(CUS_R, n))

    # captains: each works one service from one home zone; quality varies by captain and by area
    first = ["Rahul", "Amit", "Vikram", "Sanjay", "Rohit", "Deepak", "Manoj", "Suresh", "Ajay", "Pankaj", "Naveen",
             "Imran", "Arjun", "Karan", "Mohit", "Sandeep", "Anil", "Ravi", "Vishal", "Gaurav", "Sunil", "Dinesh",
             "Ramesh", "Yash", "Harish", "Pradeep", "Nitin", "Sachin", "Ashok", "Rajesh"]
    share = np.array([.4, .2, .22, .1, .08])
    zq = rng.normal(0, .08, len(names))
    cz, cs = [], []
    for zi in range(len(names)):
        for si in range(5):
            k = max(4, int(wt[zi] * share[si] * 60))
            cz += [zi] * k
            cs += [si] * k
    cz, cs = np.array(cz), np.array(cs)
    cq = np.clip(rng.normal(4.5 + zq[cz], .22), 3.6, 4.95)
    cid = np.char.add("CPT", np.char.zfill(np.arange(1, len(cz) + 1).astype(str), 4))
    cname = np.char.add(np.char.add(rng.choice(first, len(cz)), " "), np.char.add(rng.choice(list("ABGJKMPRSTV"), len(cz)), "."))
    cap = np.zeros(n, int)
    for zi in range(len(names)):
        for si in range(5):
            m = (pi == zi) & (sidx == si)
            pool = np.where((cz == zi) & (cs == si))[0]
            act = rng.gamma(2, 1, len(pool))
            cap[m] = rng.choice(pool, m.sum(), p=act / act.sum())

    df = pd.DataFrame({
        "ts": ts, "pickup": np.array(names)[pi], "dropoff": np.array(names)[dj],
        "service": svc, "distance_km": dist, "fare": fare, "surge": surge, "rain": rain, "weather": np.array(WEATHER)[wr],
        "rainfall_mm": mm.round(1),
        "rain_level": np.select([mm < 2.5, mm < 15.5, mm < 64.5], ["Dry", "Light", "Moderate"], "Heavy"),
        "wait_min": wait, "status": status,
        "cancelled_by": np.where(cancelled, np.where(cap, "Captain", "Customer"), ""),
        "cancel_reason": np.where(cancelled, reason, ""),
        "captain_id": cid[cap], "captain_name": cname[cap],
        "rating": np.where(status == "Completed", np.clip(np.rint(rng.normal(cq[cap], .85)), 1, 5), np.nan),
        "payment": rng.choice(["UPI", "Cash", "Wallet", "Card"], n, p=[.6, .25, .1, .05]),
    }).sort_values("ts").reset_index(drop=True)
    df.insert(0, "booking_id", [f"RPD{i + 1:06d}" for i in range(n)])
    return df


def main():
    OUT.parent.mkdir(exist_ok=True)
    df = generate()
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df):,} simulated rides to {OUT}")


if __name__ == "__main__":
    main()
