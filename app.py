import base64
import calendar
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from generate_data import OUT, SERVICES, WEATHER, ZONES, main as build_data

st.set_page_config(page_title="Rapido Delhi Analytics", page_icon="🏍️", layout="wide")
st.markdown("""<style>
.stApp{background:#F3F4F6}
header[data-testid=stHeader]{background:transparent}
.block-container{padding-top:2rem;max-width:1500px}
[data-testid=stSidebarNavLink]{border-radius:10px;margin:2px 0}
[data-testid=stSidebarNavLink][aria-current=page]{background:#F9C80E}
[data-testid=stSidebarNavLink][aria-current=page] *{color:#111!important;font-weight:600}
[data-testid=stNavSectionHeader] *{text-transform:uppercase;letter-spacing:.08em;font-size:.72rem;color:#9CA3AF!important}
div[data-testid=stVerticalBlockBorderWrapper]{background:#fff;border:1px solid #E5E7EB!important;border-radius:16px;padding:6px 10px}
.kpi{background:#fff;border:1px solid #E5E7EB;border-radius:16px;padding:16px 18px;margin-bottom:12px}
.kpi .l{display:block;color:#6B7280;font-size:.85rem}
.kpi b{display:block;font-size:1.75rem;color:#111827;line-height:1.25}
.kpi .s{display:block;color:#6B7280;font-size:.85rem}.kpi .s.g{color:#15803D;font-weight:600}
.ct{font-weight:700;font-size:1.05rem;color:#111827}.cs{color:#6B7280;font-size:.85rem;margin-bottom:6px}
.pt{font-size:1.9rem;font-weight:800;color:#111827;line-height:1.2}.ps{color:#6B7280;margin-bottom:12px}
.row{display:flex;justify-content:space-between;color:#111827}
.track{background:#EEF0F3;height:10px;border-radius:6px;margin:6px 0 18px}.fill{background:#1F7AE0;height:100%;border-radius:6px}
.leg{display:flex;align-items:center;gap:8px;margin:7px 0;color:#111827}
.leg i{width:12px;height:12px;border-radius:3px;display:inline-block}.leg span{margin-left:auto;font-weight:600}
</style>""", unsafe_allow_html=True)

BLUE = "#1F7AE0"
PALETTE = ["#1F7AE0", "#F37336", "#0DB894", "#F0A500", "#EE7FB0", "#0A8A1F"]


@st.cache_data
def load():
    if not OUT.exists() or not {"weather", "captain_id", "rain_level"} <= set(pd.read_csv(OUT, nrows=0).columns):
        build_data()
    d = pd.read_csv(OUT, parse_dates=["ts"])
    d["year"], d["month"], d["hour"] = d.ts.dt.year, d.ts.dt.month, d.ts.dt.hour
    d["ym"] = d.ts.dt.strftime("%Y-%m")
    d["weekday"] = d.ts.dt.day_name()
    d["date"] = d.ts.dt.date
    d["revenue"] = d.fare.where(d.status == "Completed", 0)
    return d


def Q(d, sql):
    con = duckdb.connect()
    con.register("rides", d)
    return con.sql(sql).df()


def kpi(col, value, label, sub="", good=False):
    s = f'<span class="s{" g" if good else ""}">{sub}</span>' if sub else ""
    col.markdown(f'<div class="kpi"><span class="l">{label}</span><b>{value}</b>{s}</div>', unsafe_allow_html=True)


def show(fig, h=300):
    fig.update_layout(height=h, margin=dict(l=8, r=8, t=44, b=8), paper_bgcolor="white",
                      plot_bgcolor="white", legend_title_text="", title_font_size=18,
                      xaxis_title=None, yaxis_title=None)
    fig.update_yaxes(gridcolor="#eee")
    fig.update_xaxes(showgrid=False)
    with st.container(border=True):
        st.plotly_chart(fig, width="stretch")


def head(t, s=""):
    st.markdown(f'<div class="ct">{t}</div><div class="cs">{s}</div>', unsafe_allow_html=True)


def plot(fig, h=300):
    fig.update_layout(height=h, margin=dict(l=4, r=4, t=8, b=4), paper_bgcolor="white", plot_bgcolor="white",
                      legend_title_text="", title_text=None, xaxis_title=None, yaxis_title=None)
    fig.update_yaxes(gridcolor="#EEF0F3")
    fig.update_xaxes(showgrid=False)
    st.plotly_chart(fig, width="stretch")


def area(df, x, y, t):
    f = px.area(df, x=x, y=y, title=t)
    f.update_traces(line=dict(color=BLUE, width=2), fillcolor="rgba(31,122,224,.10)")
    return f


def bar(df, x, y, t, **k):
    f = px.bar(df, x=x, y=y, title=t, color_discrete_sequence=PALETTE, **k)
    if "color" not in k:
        f.update_traces(marker_color=BLUE)
    return f


def table(d, sql, title):
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.dataframe(Q(d, sql), hide_index=True, width="stretch")


def donut(p):
    f = go.Figure(go.Pie(values=[p, 100 - p], hole=.72, marker_colors=[BLUE, "#E5E7EB"],
                         textinfo="none", sort=False, direction="clockwise"))
    f.add_annotation(text=f"{p:.0f}%", showarrow=False, font=dict(size=26, color="#111"))
    f.update_layout(height=190, margin=dict(l=0, r=0, t=0, b=0), showlegend=False, paper_bgcolor="white")
    return f


def donuts(sh):
    """Completed / Cancelled / Incomplete rings in one figure so they always fit the card width."""
    f = go.Figure()
    for i, name in enumerate(["Completed", "Cancelled", "Incomplete"]):
        p = sh.get(name, 0)
        x0, x1 = i / 3 + .01, (i + 1) / 3 - .01
        f.add_trace(go.Pie(values=[p, 100 - p], hole=.7, marker_colors=[BLUE, "#E5E7EB"], textinfo="none", sort=False,
                           direction="clockwise", domain=dict(x=[x0, x1], y=[.22, 1]), showlegend=False, hoverinfo="skip"))
        f.add_annotation(text=f"<b>{p:.0f}%</b>", x=(x0 + x1) / 2, y=.61, xref="paper", yref="paper", showarrow=False,
                         font=dict(size=17, color="#111"))
        f.add_annotation(text=f"<b>{name}</b>", x=(x0 + x1) / 2, y=.04, xref="paper", yref="paper", showarrow=False,
                         font=dict(size=12, color="#111"))
    f.update_layout(height=170, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="white")
    return f


ASSETS = Path(__file__).parent / "assets"
V_ICON = {"Bike": "🏍️", "Auto": "🛺", "Cab Economy": "🚗", "Cab Premium": "🚕", "Cab XL": "🚙"}
W_ICON = {"Clear": "☀️", "Cloudy": "☁️", "Light Rain": "🌦️", "Heavy Rain": "🌧️", "Fog": "🌫️", "Heatwave": "🌡️"}
W_DESC = {"Clear": "Dry, sunny days", "Cloudy": "Overcast, no rain", "Light Rain": "Drizzle and light showers",
          "Heavy Rain": "Monsoon downpours and waterlogging", "Fog": "Low visibility, mostly Dec-Jan",
          "Heatwave": "40°C+ afternoons, Apr-Jun"}


def _car(body, win, fill, wheels=(105, 300), r=30, wy=152):
    w = "".join(f'<circle cx="{x}" cy="{wy}" r="{r}" fill="#111"/><circle cx="{x}" cy="{wy}" r="{int(r * .4)}" fill="#bbb"/>' for x in wheels)
    return (f'<svg viewBox="0 0 400 220" xmlns="http://www.w3.org/2000/svg"><path d="{body}" fill="{fill}" stroke="#111" '
            f'stroke-width="6" stroke-linejoin="round"/><path d="{win}" fill="#e8f1f5" stroke="#111" stroke-width="4"/>{w}</svg>')


SVG = {
    "Bike": '<svg viewBox="0 0 400 220" xmlns="http://www.w3.org/2000/svg"><g fill="none" stroke="#111" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"><circle cx="95" cy="150" r="40"/><circle cx="305" cy="150" r="40"/><path d="M95 150 L175 150 L235 95 L280 95 L305 150 M235 95 L215 62 L180 62 M175 150 L235 150"/></g><path d="M170 108 Q215 72 262 98 L246 120 L176 120Z" fill="#F9C80E" stroke="#111" stroke-width="6"/><rect x="176" y="122" width="72" height="22" rx="8" fill="#111"/></svg>',
    "Auto": _car("M55 152 L66 98 Q70 58 108 52 L296 52 Q334 52 340 98 L352 152Z",
                 "M92 70 L92 108 L172 108 L172 70Z M186 70 L186 108 L316 108 Q316 74 296 70Z", "#F9C80E", (88, 300), 26, 156),
    "Cab Economy": _car("M45 150 L45 122 Q48 102 88 97 L128 62 Q138 56 158 56 L248 56 Q272 56 288 86 L332 96 Q358 102 358 126 L358 150Z",
                        "M138 90 L152 66 L196 66 L196 90Z M208 66 L248 66 L268 90 L208 90Z", "#F9C80E"),
    "Cab Premium": _car("M30 150 L30 124 Q34 106 78 101 L124 63 Q134 56 156 56 L236 56 Q258 56 272 72 L292 100 L342 106 Q372 110 372 130 L372 150Z",
                        "M134 94 L148 66 L190 66 L190 94Z M200 66 L236 66 L258 94 L200 94Z", "#2b2b2b"),
    "Cab XL": _car("M38 152 L38 104 Q38 88 62 85 L96 60 Q106 50 126 50 L292 50 Q314 50 324 72 L346 90 Q368 96 368 120 L368 152Z",
                   "M108 84 L124 62 L170 62 L170 84Z M180 62 L226 62 L226 84 L180 84Z M236 62 L296 62 L312 84 L236 84Z",
                   "#d9d9d9", (108, 305), 33, 156),
}


def vehicle_img(s):
    """Uses assets/<service>.png (bike, auto, cab_economy, cab_premium, cab_xl) if present, else a built-in drawing."""
    for ext in ("png", "jpg", "jpeg", "webp"):
        p = ASSETS / f"{s.lower().replace(' ', '_')}.{ext}"
        if p.exists():
            st.image(str(p), width="stretch")
            return
    b64 = base64.b64encode(SVG[s].encode()).decode()
    st.markdown(f'<img style="width:100%" src="data:image/svg+xml;base64,{b64}"/>', unsafe_allow_html=True)


df = load()

# ---------- navigation + header filters ----------
NAV = {
    "Analytics": [("Overview", "dashboard"), ("Insights", "lightbulb"), ("Trend", "show_chart")],
    "Operations": [("Cancellation", "cancel"), ("Revenue", "currency_rupee"), ("Vehicles", "two_wheeler")],
    "Environment": [("Weather", "cloud"), ("Rainfall Zones", "rainy")],
    "Network": [("Captains", "person"), ("Demand Map", "map")],
    "ML Models": [("Forecast", "trending_up"), ("Cancel Risk", "shield")],
}
SUB = {"Overview": "Ride analytics across Delhi-NCR · {m} months",
       "Insights": "Findings and suggested actions, written from the data under your filters",
       "Trend": "Peak days, hours and months, and the busiest routes",
       "Cancellation": "When, where and why rides get cancelled",
       "Revenue": "Where the money comes from, and how rain affects fares",
       "Vehicles": "How each vehicle type performs",
       "Weather": "Demand, surge and cancellations by weather type",
       "Rainfall Zones": "Heavy-rain areas vs dry areas on the same day",
       "Captains": "Top-rated captains by area",
       "Demand Map": "Where rides start, hour by hour",
       "Forecast": "Predicted demand, error vs a baseline, and what-if weather",
       "Cancel Risk": "Which bookings are most likely to be cancelled"}


def _stub(slug):
    f = lambda: None
    f.__name__ = slug
    return f


st.logo(str(Path(__file__).parent / "logo.svg"), size="large")
pg = st.navigation({sec: [st.Page(_stub(t.lower().replace(" ", "_")), title=t, icon=f":material/{ic}:") for t, ic in items]
                    for sec, items in NAV.items()})
pg.run()
page = pg.title
st.sidebar.caption("Simulated data · Jan 2025 – Nov 2026")

h0, h1, h2, h3 = st.columns([3.2, 1, 1.25, 1.35])
h0.markdown(f'<div class="pt">{page}</div><div class="ps">{SUB[page].format(m=df.ym.nunique())}</div>', unsafe_allow_html=True)
yr = h1.selectbox("Year", ["All"] + sorted(df.year.unique().tolist()), format_func=lambda v: f"Year  {v}", label_visibility="collapsed")
sv = h2.selectbox("Service", ["All"] + list(SERVICES), format_func=lambda v: f"Service  {v}", label_visibility="collapsed")
zn = h3.selectbox("Pickup", ["All"] + sorted(df.pickup.unique()), format_func=lambda v: f"Pickup  {v}", label_visibility="collapsed")

base = df
if yr != "All":
    base = base[base.year == yr]
if zn != "All":
    base = base[base.pickup == zn]
d = base if sv == "All" else base[base.service == sv]
if d.empty:
    st.warning("No rides match these filters.")
    st.stop()

pct = lambda x: f"{x:.1f}%"

FEATS = ["zone", "hour", "dow", "month", "t", "weather", "rain_mm"]
CF = ["pickup", "service", "weather", "hour", "dow", "month", "distance_km", "surge", "rainfall_mm"]
LABEL = {"zone": "Area", "hour": "Hour of day", "dow": "Day of week", "month": "Month", "t": "Growth trend",
         "weather": "Weather type", "rain_mm": "Local rainfall", "pickup": "Area", "service": "Service",
         "distance_km": "Trip distance", "surge": "Surge", "rainfall_mm": "Local rainfall"}


@st.cache_resource(show_spinner="Training demand model (one-off, about a minute)...")
def train_demand():
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.inspection import permutation_importance
    zones, dates = sorted(df.pickup.unique()), sorted(df.date.unique())
    g = pd.MultiIndex.from_product([zones, dates, range(24)], names=["pickup", "date", "hour"]).to_frame(index=False)
    g = g.merge(df.groupby(["pickup", "date", "hour"]).size().rename("rides").reset_index(), how="left")
    g["rides"] = g.rides.fillna(0)
    zr = df.groupby(["pickup", "date"]).rainfall_mm.first().rename("rain_mm").reset_index()
    g = g.merge(zr, how="left")
    g["rain_mm"] = g.rain_mm.fillna(0)
    g["weather"] = g.date.map(df.groupby("date").weather.first()).map({w: i for i, w in enumerate(WEATHER)})
    ts = pd.to_datetime(g.date)
    g["zone"] = g.pickup.map({z: i for i, z in enumerate(zones)})
    g["dow"], g["month"], g["t"] = ts.dt.dayofweek, ts.dt.month, (ts - ts.min()).dt.days
    cut = ts.max() - pd.Timedelta(days=30)
    tr, te = g[ts <= cut], g[ts > cut].copy()
    m = HistGradientBoostingRegressor(loss="poisson", max_iter=250, learning_rate=.1, random_state=0,
                                      categorical_features=[True, False, False, False, False, True, False])
    m.fit(tr[FEATS], tr.rides)
    te["pred"] = m.predict(te[FEATS])
    te = te.join(tr.groupby(["zone", "hour", "dow"]).rides.mean().rename("base"), on=["zone", "hour", "dow"])
    te["base"] = te.base.fillna(te.rides.mean())

    def wape(keys, col):  # single area-hours hold well under 1 ride, so judge error on city-hour and area-day totals
        a = te.groupby(keys)[["rides", col]].sum()
        return (a.rides - a[col]).abs().sum() / a.rides.sum() * 100
    smp = te.sample(min(20000, len(te)), random_state=0)
    pi = permutation_importance(m, smp[FEATS], smp.rides, n_repeats=3, random_state=0, scoring="neg_mean_absolute_error")
    return dict(m=m, te=te, zones=zones, tmax=int(g.t.max()), wape=wape(["date", "hour"], "pred"), bwape=wape(["date", "hour"], "base"),
                awape=wape(["pickup", "date"], "pred"), abwape=wape(["pickup", "date"], "base"),
                imp=pd.Series(pi.importances_mean, index=[LABEL[f] for f in FEATS]))


@st.cache_resource(show_spinner="Training cancellation model (one-off)...")
def train_cancel():
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.inspection import permutation_importance
    from sklearn.metrics import roc_auc_score
    cats = {"pickup": sorted(df.pickup.unique()), "service": list(SERVICES), "weather": WEATHER}
    x = df[["ts", "hour", "distance_km", "surge", "rainfall_mm"]].copy()
    for c, v in cats.items():
        x[c] = df[c].map({k: i for i, k in enumerate(v)})
    x["dow"], x["month"] = x.ts.dt.dayofweek, x.ts.dt.month
    y = (df.status == "Cancelled").astype(int)
    test = x.ts > x.ts.max() - pd.Timedelta(days=30)
    m = HistGradientBoostingClassifier(max_iter=150, learning_rate=.08, random_state=0,
                                       categorical_features=[c in cats for c in CF])
    m.fit(x.loc[~test, CF], y[~test])
    p, yt = m.predict_proba(x.loc[test, CF])[:, 1], y[test]
    dec = pd.DataFrame({"p": p, "y": yt.values})
    dec["bucket"] = pd.qcut(dec.p.rank(method="first"), 10, labels=range(1, 11)).astype(int)
    dd = dec.groupby("bucket").y.mean().mul(100).round(1).rename("rate").reset_index()
    smp = x.loc[test].sample(min(8000, int(test.sum())), random_state=0)
    pi = permutation_importance(m, smp[CF], y.loc[smp.index], n_repeats=3, random_state=0, scoring="roc_auc")
    return dict(m=m, cats=cats, auc=roc_auc_score(yt, p), base=yt.mean() * 100, dd=dd,
                imp=pd.Series(pi.importances_mean, index=[LABEL[c] for c in CF]))


# ---------- pages ----------
if page == "Overview":
    k = Q(d, """select count(*) n, count(*) filter (where status='Completed') c, sum(revenue) r,
                sum(distance_km) filter (where status='Completed') km from rides""").iloc[0]
    done = max(k.c, 1)
    c = st.columns(6)
    kpi(c[0], f"{int(k.n):,}", "Total bookings", f"{d.ts.min():%b %Y} – {d.ts.max():%b %Y}")
    kpi(c[1], f"{int(k.c):,}", "Completed rides", f"{k.c / k.n * 100:.1f}% completion rate", good=True)
    kpi(c[2], f"₹{k.r / 1e5:,.1f}L", "Total revenue", f"₹{k.r / done:,.0f} per completed ride")
    kpi(c[3], f"{k.km / 1e5:,.1f}L km", "Distance covered", f"{k.km / done:.1f} km per ride")
    kpi(c[4], f"{d.wait_min.mean():.1f} min", "Avg wait time", "pickup to start")
    kpi(c[5], f'{d.rating.mean():.2f} <span style="color:#F9C80E">★</span>', "Avg rating", "rider rating")
    a, b = st.columns([2.1, 1])
    with a, st.container(border=True):
        head("Bookings over time", "Monthly bookings, all services")
        plot(area(Q(d, "select ym, count(*) Bookings from rides group by 1 order by 1"), "ym", "Bookings", ""), 320)
    with b, st.container(border=True):
        head("Bookings by service", f"Share of {len(d):,} bookings")
        vc = d.service.value_counts()
        st.markdown("".join(f'<div class="row"><span>{n}</span><b>{q:,}</b></div><div class="track"><div class="fill" '
                            f'style="width:{q / vc.max() * 100:.0f}%"></div></div>' for n, q in vc.items()), unsafe_allow_html=True)
    a, b = st.columns([2.1, 1])
    with a, st.container(border=True):
        head("Monthly revenue", "₹ lakh per month")
        plot(bar(Q(d, "select ym, sum(revenue)/100000 Revenue from rides group by 1 order by 1"), "ym", "Revenue", ""), 300)
    with b, st.container(border=True):
        head("Bookings by weather", "Share of all bookings")
        wm, tot = d.weather.value_counts().reindex(WEATHER).dropna(), len(d)
        x1, x2 = st.columns([1.1, 1])
        f = go.Figure(go.Pie(values=wm.values, labels=wm.index, hole=.7, sort=False, textinfo="none", marker_colors=PALETTE,
                             showlegend=False, hovertemplate="%{label}: %{percent}<extra></extra>"))
        big = f"{tot / 1000:,.0f}K" if tot >= 1000 else f"{tot}"
        f.add_annotation(text=f"<b>{big}</b><br><span style='font-size:11px;color:#6B7280'>total bookings</span>",
                         showarrow=False, font=dict(size=22, color="#111827"))
        f.update_layout(height=230, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="white")
        x1.plotly_chart(f, width="stretch")
        x2.markdown("".join(f'<div class="leg"><i style="background:{PALETTE[WEATHER.index(w)]}"></i>{w}'
                            f'<span>{q / tot * 100:.1f}%</span></div>' for w, q in wm.items()), unsafe_allow_html=True)
    a, b = st.columns([2.1, 1])
    with a, st.container(border=True):
        head("When do bookings happen?", "Bookings by day and two-hour block · darker is busier")
        order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        p = d.assign(blk=d.hour // 2).pivot_table(index="weekday", columns="blk", values="booking_id",
                                                  aggfunc="count").reindex(order).fillna(0)
        lab = [f"{(2 * h) % 12 or 12} {'AM' if 2 * h < 12 else 'PM'}" for h in p.columns]
        f = go.Figure(go.Heatmap(z=p.values, x=lab, y=[o[:3] for o in order], xgap=4, ygap=4, colorscale="Blues",
                                 showscale=False, hovertemplate="%{y}, %{x}: %{z:,} bookings<extra></extra>"))
        f.update_yaxes(autorange="reversed")
        f.update_xaxes(type="category", dtick=2)
        plot(f, 300)
    with b, st.container(border=True):
        head("Top locations", "Rides by pickup and drop point")
        x1, x2 = st.columns(2)
        for col, key, ttl in ((x1, "pickup", "PICKUP"), (x2, "dropoff", "DROP")):
            col.markdown(f'<div class="cs" style="font-weight:700;letter-spacing:.06em">{ttl}</div>', unsafe_allow_html=True)
            col.dataframe(d[key].value_counts().head(5).rename_axis("Location").reset_index(name="Rides"),
                          hide_index=True, width="stretch")

elif page == "Trend":
    h = int(d.hour.value_counts().idxmax())
    c = st.columns(5)
    kpi(c[0], f"{len(d):,}", "Total BookingIDs")
    kpi(c[1], d.weekday.value_counts().idxmax(), "Peak Booking Day")
    kpi(c[2], f"{h % 12 or 12}:00 {'AM' if h < 12 else 'PM'}", "Peak Booking Hour")
    kpi(c[3], calendar.month_name[int(d.month.value_counts().idxmax())], "Peak Booking Month")
    kpi(c[4], d.service.value_counts().idxmax(), "Popular Service")
    a, b, c = st.columns(3)
    with a:
        show(area(Q(d, "select month, count(*) Bookings from rides group by 1 order by 1"), "month", "Bookings", "Monthly Booking Trends"))
    with b:
        order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        w = d.weekday.value_counts().reindex(order).reset_index()
        w.columns = ["weekday", "Bookings"]
        show(bar(w, "weekday", "Bookings", "Booking Demand by Weekday"))
    with c:
        show(bar(Q(d, "select month, service, count(*) Bookings from rides group by 1,2 order by 1"), "month", "Bookings",
                 "Monthly Demand by Service Category", color="service"))
    a, b = st.columns([3, 2])
    with a:
        show(bar(Q(d, "select hour, count(*) Bookings from rides group by 1 order by 1"), "hour", "Bookings", "Booking Demand by Hour"), 340)
    with b:
        table(d, """select pickup Pickup, dropoff Dropoff, count(*) Bookings, round(sum(revenue)) "Total Fare" from rides
                    group by 1,2 order by 3 desc limit 10""", "Most Popular Routes")

elif page == "Cancellation":
    n = len(d)
    rate = lambda m: 100 * m.sum() / n
    c = st.columns(4)
    kpi(c[0], pct(rate(d.status == "Cancelled")), "Cancellation Rate")
    kpi(c[1], pct(rate(d.cancelled_by == "Captain")), "Cancelled by Captain")
    kpi(c[2], pct(rate(d.cancelled_by == "Customer")), "Cancelled by Customer")
    kpi(c[3], pct(rate(d.status == "Incomplete")), "Incomplete Rides")
    a, b = st.columns(2)
    with a:
        show(bar(Q(d, "select hour, round(100*avg((status='Cancelled')::int),1) pct from rides group by 1 order by 1"),
                 "hour", "pct", "Cancellation % by Hour"))
    with b:
        z = Q(d, "select pickup, round(100*avg((status='Cancelled')::int),1) pct from rides group by 1").nlargest(10, "pct").sort_values("pct")
        show(bar(z, "pct", "pickup", "Highest Cancellation % by Pickup Zone", orientation="h"))
    a, b = st.columns(2)
    with a:
        show(bar(Q(d, "select cancel_reason, count(*) n from rides where cancel_reason is not null group by 1 order by 2"),
                 "n", "cancel_reason", "Cancellation Reasons", orientation="h"))
    with b:
        show(bar(Q(d, """select service, case when rain then 'Rain' else 'Dry' end weather,
                         round(100*avg((status='Cancelled')::int),1) pct from rides group by 1,2"""),
                 "service", "pct", "Cancellation %: Rain vs Dry", color="weather", barmode="group"))

elif page == "Revenue":
    k = Q(d, """select sum(revenue) r, avg(fare) filter (where status='Completed') f,
                sum(revenue)/sum(distance_km) filter (where status='Completed') rpk from rides""").iloc[0]
    wx = Q(d, "select rain, avg(surge) s from rides group by 1").set_index("rain").s
    uplift = (wx.get(True, wx.mean()) / wx.get(False, wx.mean()) - 1) * 100
    c = st.columns(4)
    kpi(c[0], f"₹{k.r / 1e5:,.1f}L", "Total Revenue")
    kpi(c[1], f"₹{k.f:,.0f}", "Average Fare")
    kpi(c[2], f"₹{k.rpk:,.1f}", "Revenue per km")
    kpi(c[3], f"+{uplift:.0f}%", "Avg Surge in Rain")
    a, b = st.columns(2)
    with a:
        show(bar(Q(d, "select ym, sum(revenue) Revenue from rides group by 1 order by 1"), "ym", "Revenue", "Revenue by Month"))
    with b:
        show(bar(Q(d, "select service, sum(revenue) Revenue from rides group by 1 order by 2"), "Revenue", "service",
                 "Revenue by Service", orientation="h"))
    a, b, c = st.columns(3)
    with a:
        z = Q(d, "select pickup, sum(revenue) Revenue from rides group by 1").nlargest(10, "Revenue").sort_values("Revenue")
        show(bar(z, "Revenue", "pickup", "Top 10 Zones by Revenue", orientation="h"), 340)
    with b:
        f = px.histogram(d[d.status == "Completed"], x="fare", nbins=40, title="Fare Distribution")
        f.update_traces(marker_color=BLUE)
        show(f, 340)
    with c:
        p = Q(d, "select payment, count(*) n from rides group by 1")
        f = px.pie(p, names="payment", values="n", hole=.6, title="Payment Mode", color_discrete_sequence=PALETTE)
        show(f, 340)

elif page == "Vehicles":
    sel = st.radio("Vehicle", list(SERVICES), horizontal=True, format_func=lambda s: f"{V_ICON[s]} {s}",
                   label_visibility="collapsed")
    v = base[base.service == sel]
    if v.empty:
        st.info("No rides for this vehicle with the current filters.")
        st.stop()
    sh = v.status.value_counts(normalize=True).mul(100)
    L, R = st.columns([1, 2.2])
    with L, st.container(border=True):
        st.markdown(f"### Rapido · {sel}")
        vehicle_img(sel)
        st.plotly_chart(donuts(sh), width="stretch")
    with R:
        c = st.columns(4)
        kpi(c[0], f"{len(v):,}", "Total Bookings")
        kpi(c[1], f"{(v.status == 'Completed').sum():,}", "Completed Rides")
        kpi(c[2], f"₹{v.revenue.sum() / 1e5:,.1f}L", "Total Revenue")
        kpi(c[3], f"{v.distance_km[v.status == 'Completed'].sum():,.0f} km", "Distance Covered")
        a, b = st.columns(2)
        with a:
            show(area(Q(v, "select ym, count(*) Bookings from rides group by 1 order by 1"), "ym", "Bookings", f"{sel}: Bookings over Time"))
        with b:
            show(bar(Q(v, "select ym, sum(revenue) Revenue from rides group by 1 order by 1"), "ym", "Revenue", f"{sel}: Revenue by Month"))
        a, b = st.columns(2)
        with a:
            table(v, "select pickup Pickup, count(*) Bookings from rides group by 1 order by 2 desc limit 8", "Top Pickup Location")
        with b:
            table(v, "select dropoff Dropoff, count(*) Bookings from rides group by 1 order by 2 desc limit 8", "Top Dropoff Location")

elif page == "Weather":
    sel = st.radio("Weather", WEATHER, horizontal=True, format_func=lambda s: f"{W_ICON[s]} {s}",
                   label_visibility="collapsed")
    ndays = d.groupby("weather").date.nunique()
    perday = (d.groupby("weather").size() / ndays).reindex(WEATHER)
    x = d[d.weather == sel]
    if x.empty:
        st.info("No rides in this weather with the current filters.")
        st.stop()
    ref = perday.get("Clear", float("nan"))
    sh = x.status.value_counts(normalize=True).mul(100)
    c = st.columns(6)
    kpi(c[0], f"{ndays[sel]:,}", "Days Observed")
    kpi(c[1], f"{perday[sel]:,.0f}", "Avg Rides per Day")
    kpi(c[2], f"{perday[sel] / ref * 100:.0f}" if ref == ref else "–", "Demand Index (Clear = 100)")
    kpi(c[3], f"{x.surge.mean():.2f}x", "Avg Surge")
    kpi(c[4], pct(100 * (x.status == "Cancelled").mean()), "Cancellation Rate")
    kpi(c[5], f"{x.wait_min.mean():.1f} min", "Avg Wait Time")
    L, R = st.columns([1, 2.2])
    with L, st.container(border=True):
        st.markdown(f"### {sel}")
        st.markdown(f'<div style="text-align:center;font-size:7rem;line-height:1.3">{W_ICON[sel]}</div>', unsafe_allow_html=True)
        st.caption(W_DESC[sel])
        st.plotly_chart(donuts(sh), width="stretch")
    with R:
        a, b = st.columns(2)
        with a:
            pdf = perday.dropna().rename("rides").reset_index()
            pdf["hl"] = pdf.weather.eq(sel).map({True: "Selected", False: "Other"})
            f = bar(pdf, "weather", "rides", "Avg Rides per Day by Weather", color="hl",
                    color_discrete_map={"Selected": BLUE, "Other": "#CBD5E1"})
            f.update_layout(showlegend=False)
            show(f)
        with b:
            def hourly(w):
                return (d[d.weather == w].groupby("hour").size() / ndays[w]).reindex(range(24), fill_value=0)
            hp = pd.DataFrame({sel: hourly(sel)})
            if sel != "Clear" and "Clear" in ndays:
                hp["Clear"] = hourly("Clear")
            show(px.line(hp, title=f"Rides per Day by Hour: {sel} vs Clear",
                         color_discrete_map={sel: BLUE, "Clear": "#9CA3AF"}))
        a, b = st.columns(2)
        with a:
            cw = Q(d, "select weather, round(100*avg((status='Cancelled')::int),1) pct from rides group by 1")
            cw = cw.set_index("weather").reindex(WEATHER).dropna().reset_index()
            cw["hl"] = cw.weather.eq(sel).map({True: "Selected", False: "Other"})
            f = bar(cw, "weather", "pct", "Cancellation % by Weather", color="hl",
                    color_discrete_map={"Selected": BLUE, "Other": "#CBD5E1"})
            f.update_layout(showlegend=False)
            show(f)
        with b:
            table(x, "select pickup Zone, count(*) Bookings, round(sum(revenue)) Revenue from rides group by 1 order by 2 desc limit 8",
                  f"Busiest Pickup Zones in {sel}")

elif page == "Captains":
    minr = st.number_input("Minimum rated rides to qualify for the leaderboard", 10, 500, 30, step=10)
    cap = Q(d, f"""select pickup Area, captain_name Captain, captain_id ID, service Service, count(rating) Rated,
                   round(avg(rating), 2) "Avg Rating", count(*) filter (where status='Completed') Completed,
                   round(100*avg((status='Cancelled')::int), 1) "Cancel %"
                   from rides group by 1,2,3,4 having count(rating) >= {int(minr)}""")
    if cap.empty:
        st.info("No captains meet the minimum yet. Lower it or widen the filters.")
        st.stop()
    cap = cap.sort_values(["Avg Rating", "Rated"], ascending=False)
    c = st.columns(4)
    kpi(c[0], f"{len(cap):,}", "Qualified Captains")
    kpi(c[1], f"{cap['Avg Rating'].mean():.2f} ★", "Avg Captain Rating")
    kpi(c[2], pct(100 * (cap["Avg Rating"] >= 4.5).mean()), "Captains Rated 4.5+")
    kpi(c[3], f"{cap['Avg Rating'].max():.2f} ★", "Highest Rating")
    a, b = st.columns([2, 3])
    with a:
        ar = cap.groupby("Area")["Avg Rating"].mean().round(2).sort_values().reset_index()
        f = bar(ar, "Avg Rating", "Area", "Avg Captain Rating by Area (axis starts at 4.0)", orientation="h")
        f.update_xaxes(range=[4, 5])
        show(f, 440)
    with b:
        with st.container(border=True):
            st.markdown(f"**Top 10 Captains{'' if zn == 'All' else ' in ' + zn}**")
            st.dataframe(cap.head(10), hide_index=True, width="stretch")
    if zn == "All":
        with st.container(border=True):
            st.markdown("**Top Rated Captain in Every Area**")
            st.dataframe(cap.drop_duplicates("Area").sort_values("Avg Rating", ascending=False), hide_index=True, width="stretch")
    else:
        st.caption("Set Pickup Location to All to see the best captain in every area.")

elif page == "Rainfall Zones":
    LV = ["Dry", "Light", "Moderate", "Heavy"]
    f1 = lambda v, fmt: fmt.format(v) if v == v else "–"
    zdays = d.drop_duplicates(["date", "pickup"]).groupby("rain_level").size()
    pz = (d.groupby("rain_level").size() / zdays).reindex(LV)
    cr = Q(d, """select rain_level, round(100*avg((status='Cancelled')::int),1) pct, round(avg(wait_min),1) wait
                 from rides group by 1""").set_index("rain_level").reindex(LV)
    c = st.columns(4)
    kpi(c[0], pct(100 * (d.rain_level == "Heavy").mean()), "Rides from Heavy-Rain Areas")
    kpi(c[1], f1(pz["Heavy"] / pz["Dry"] * 100, "{:.0f}"), "Demand per Area-Day (Dry = 100)")
    kpi(c[2], f1(cr.loc["Heavy", "pct"], "{:.1f}%"), "Cancellation in Heavy-Rain Areas")
    kpi(c[3], f1(cr.loc["Heavy", "wait"], "{:.1f} min"), "Avg Wait in Heavy-Rain Areas")
    st.caption("Rainfall levels follow IMD daily thresholds: Light 2.5-15.5 mm, Moderate 15.5-64.5 mm, Heavy 64.5 mm+. "
               "Each area has its own rainfall each day, so heavy-rain and dry areas can be compared on the same day.")
    a, b, e = st.columns(3)
    with a:
        show(bar(pd.DataFrame({"level": LV, "rides": pz.values}), "level", "rides", "Rides per Area-Day by Rainfall"))
    with b:
        show(bar(pd.DataFrame({"level": LV, "pct": cr.pct.values}), "level", "pct", "Cancellation % by Rainfall"))
    with e:
        show(bar(pd.DataFrame({"level": LV, "wait": cr.wait.values}), "level", "wait", "Avg Wait (min) by Rainfall"))
    hv = d[d.weather == "Heavy Rain"]
    if hv.empty:
        st.info("No heavy-rain days under the current filters.")
        st.stop()
    day = st.selectbox("Explore a heavy-rain day", sorted(hv.date.unique(), reverse=True),
                       format_func=lambda x: x.strftime("%d %b %Y"))
    z = d[d.date == day].groupby("pickup").agg(
        rides=("booking_id", "size"), mm=("rainfall_mm", "first"), level=("rain_level", "first"),
        cancel=("status", lambda s: round(100 * (s == "Cancelled").mean(), 1))).reset_index()
    cmap = {"Dry": [249, 200, 14, 230], "Light": [170, 170, 170, 230], "Moderate": [90, 90, 90, 230], "Heavy": [17, 17, 17, 240]}
    z["color"] = z.level.map(cmap)
    z["lat"], z["lon"] = z.pickup.map(lambda k: ZONES[k][0]), z.pickup.map(lambda k: ZONES[k][1])
    z["height"] = z.rides / z.rides.max() * 9000
    a, b = st.columns([3, 2])
    with a, st.container(border=True):
        st.markdown("**Rides by area on this day** (height = rides; yellow = dry, grey = light/moderate rain, black = heavy rain)")
        st.pydeck_chart(pdk.Deck(
            map_style="light", tooltip={"text": "{pickup}: {rides} rides, {mm} mm rain"},
            initial_view_state=pdk.ViewState(latitude=28.61, longitude=77.18, zoom=9.2, pitch=45),
            layers=[pdk.Layer("ColumnLayer", z, get_position=["lon", "lat"], get_elevation="height", radius=800,
                              get_fill_color="color", pickable=True, extruded=True)]))
    with b, st.container(border=True):
        st.markdown("**Rainfall and demand by area**")
        st.dataframe(z.sort_values("mm", ascending=False)[["pickup", "mm", "level", "rides", "cancel"]].rename(
            columns={"pickup": "Area", "mm": "Rain (mm)", "level": "Level", "rides": "Rides", "cancel": "Cancel %"}),
            hide_index=True, width="stretch", height=420)

elif page == "Insights":
    ins = []
    cancel = lambda g: g.status.apply(lambda s: (s == "Cancelled").mean() * 100)
    pk = d.hour.isin([8, 9, 17, 18, 19]).mean() * 100
    ins.append((f"{pk:.0f}% of bookings happen in just five rush hours (8-10 AM and 5-8 PM).",
                "Concentrate captain incentives and availability checks in these windows."))
    daily = d.groupby("date").size()
    we = pd.to_datetime(daily.index).dayofweek >= 5
    if we.any() and (~we).any():
        ins.append((f"Weekend demand is {(1 - daily[we].mean() / daily[~we].mean()) * 100:.0f}% lower per day than on weekdays.",
                    "Move incentive budget to weekdays; use rider promotions to lift weekends."))
    perday = d.groupby("weather").size() / d.groupby("weather").date.nunique()
    cw = d.groupby("weather").status.apply(lambda s: (s == "Cancelled").mean() * 100)
    if {"Heavy Rain", "Clear"} <= set(perday.index):
        ins.append((f"Heavy-rain days bring {(perday['Heavy Rain'] / perday['Clear'] - 1) * 100:.0f}% more rides per day than clear days, "
                    f"but cancellations rise from {cw['Clear']:.0f}% to {cw['Heavy Rain']:.0f}%.",
                    "Pre-position captains and raise incentives as soon as heavy rain is forecast."))
    zdays = d.drop_duplicates(["date", "pickup"]).groupby("rain_level").size()
    pz = d.groupby("rain_level").size() / zdays
    cl = d.groupby("rain_level").status.apply(lambda s: (s == "Cancelled").mean() * 100)
    if {"Heavy", "Dry"} <= set(pz.index):
        ins.append((f"Areas hit by heavy rainfall see {(pz['Heavy'] / pz['Dry'] - 1) * 100:.0f}% more rides per day than dry areas, "
                    f"and {cl['Heavy']:.0f}% of their bookings are cancelled (dry areas: {cl['Dry']:.0f}%).",
                    "Route captains toward flooded areas early and offer area-specific rain incentives."))
    sc = d.groupby("service").status.apply(lambda s: (s == "Cancelled").mean() * 100).sort_values()
    if len(sc) > 1:
        ins.append((f"{sc.index[-1]} has the highest cancellation rate ({sc.iloc[-1]:.0f}%), against {sc.index[0]} at {sc.iloc[0]:.0f}%.",
                    f"Investigate {sc.index[-1]} cancellations: captain refusals, pickup distance and wait time."))
    ac = d.groupby("pickup").status.apply(lambda s: (s == "Cancelled").mean() * 100).sort_values()
    if len(ac) > 1:
        ins.append((f"{ac.index[-1]} has the highest cancellation rate ({ac.iloc[-1]:.0f}%); the average is {(d.status == 'Cancelled').mean() * 100:.0f}%.",
                    f"Add captains and incentives in {ac.index[-1]}, especially at peak hours."))
    rv = d.groupby("pickup").revenue.sum().sort_values(ascending=False)
    if rv.sum() > 0 and len(rv) >= 3:
        ins.append((f"The top 3 areas ({', '.join(rv.index[:3])}) generate {rv.iloc[:3].sum() / rv.sum() * 100:.0f}% of revenue.",
                    "Protect captain supply in these areas first; they carry the business."))
    ar = d.groupby("pickup").rating.mean().sort_values()
    if len(ar) > 1:
        ins.append((f"Average ride rating ranges from {ar.iloc[0]:.2f} in {ar.index[0]} to {ar.iloc[-1]:.2f} in {ar.index[-1]}.",
                    f"Run captain training in {ar.index[0]} and share practices from {ar.index[-1]}."))
    st.caption("Written automatically from the data under the current filters. The data is simulated, so these show what the "
               "analysis pipeline surfaces, not real Rapido findings.")
    for i, (txt, act) in enumerate(ins, 1):
        with st.container(border=True):
            st.markdown(f"**{i}. {txt}**")
            st.caption(f"→ Recommended action: {act}")

elif page == "Forecast":
    try:
        R = train_demand()
    except ImportError:
        st.error("This page needs scikit-learn. Install it with: python -m pip install scikit-learn")
        st.stop()
    st.caption("Gradient-boosting model trained on all but the last 30 days and tested on those 30 days. Inputs: area, hour, "
               "weekday, month, growth trend, weather type and local rainfall (assumes a weather forecast is available). "
               "Error is WAPE: total absolute error divided by total actual rides. "
               "Pickup Location filter applies to the charts; the model itself always trains on all areas.")
    c = st.columns(4)
    kpi(c[0], f"{R['wape']:.1f}%", "Model Error: City Rides per Hour")
    kpi(c[1], f"{R['bwape']:.1f}%", "Baseline Error (avg by area/hour/weekday)")
    kpi(c[2], f"{(1 - R['wape'] / R['bwape']) * 100:.0f}%", "Error Reduction vs Baseline")
    kpi(c[3], f"{R['awape']:.1f}%", "Model Error: Area Rides per Day")
    te = R["te"] if zn == "All" else R["te"][R["te"].pickup == zn]
    a, b = st.columns([3, 2])
    with a:
        s = te.groupby(["date", "hour"])[["rides", "pred"]].sum().reset_index()
        s["time"] = pd.to_datetime(s.date) + pd.to_timedelta(s.hour, unit="h")
        s = s[s.time > s.time.max() - pd.Timedelta(days=7)].set_index("time")[["rides", "pred"]]
        s.columns = ["Actual", "Predicted"]
        show(px.line(s, title="Actual vs Predicted Rides per Hour (last 7 days)",
                     color_discrete_map={"Actual": "#9CA3AF", "Predicted": BLUE}), 340)
    with b:
        imp = R["imp"].sort_values().reset_index()
        imp.columns = ["Factor", "Importance"]
        show(bar(imp, "Importance", "Factor", "What Drives Demand (permutation importance)", orientation="h"), 340)
    a, b = st.columns([1, 3])
    with a, st.container(border=True):
        st.markdown("**What-if scenario**")
        wx = st.selectbox("Weather", WEATHER, index=3)
        mm = st.slider("Rainfall in every area (mm)", 0, 100, 60)
    zs = R["zones"]
    sc = pd.MultiIndex.from_product([range(len(zs)), range(24)], names=["zone", "hour"]).to_frame(index=False)
    sc["dow"], sc["month"], sc["t"] = 1, 7, R["tmax"]
    city = lambda w, r: R["m"].predict(sc.assign(weather=WEATHER.index(w), rain_mm=r)[FEATS]).reshape(len(zs), 24).sum(0)
    with b:
        show(px.line(pd.DataFrame({"Clear day": city("Clear", 0), f"{wx}, {mm} mm": city(wx, mm)}, index=range(24)),
                     title="Predicted city rides per hour on a typical July weekday",
                     color_discrete_sequence=["#9CA3AF", BLUE]), 300)

elif page == "Cancel Risk":
    try:
        R = train_cancel()
    except ImportError:
        st.error("This page needs scikit-learn. Install it with: python -m pip install scikit-learn")
        st.stop()
    st.caption("Classifier trained on all but the last 30 days and tested on those 30 days. It only uses what is known at "
               "booking time (area, service, hour, weekday, month, distance, surge, weather and local rainfall), not wait time.")
    top = R["dd"].rate.iloc[-1]
    c = st.columns(4)
    kpi(c[0], f"{R['auc']:.2f}", "Model AUC (0.5 = guessing)")
    kpi(c[1], pct(R["base"]), "Average Cancellation Rate")
    kpi(c[2], pct(top), "Cancel Rate in Riskiest 10%")
    kpi(c[3], f"{top / R['base']:.1f}x", "Lift vs Average")
    a, b = st.columns(2)
    with a:
        show(bar(R["dd"], "bucket", "rate", "Actual Cancellation % by Predicted Risk Decile (10 = riskiest)"), 320)
    with b:
        imp = R["imp"].sort_values().reset_index()
        imp.columns = ["Factor", "Importance"]
        show(bar(imp, "Importance", "Factor", "What Drives Cancellations (permutation importance)", orientation="h"), 320)
    with st.container(border=True):
        st.markdown("**Booking risk calculator**: estimate the cancellation risk of one booking")
        cats = R["cats"]
        r1, r2 = st.columns(4), st.columns(4)
        pkz = r1[0].selectbox("Area", cats["pickup"])
        svz = r1[1].selectbox("Service", cats["service"])
        hrz = r1[2].slider("Hour of day", 0, 23, 18)
        wxz = r1[3].selectbox("Weather", WEATHER, index=3)
        mmz = r2[0].slider("Rainfall (mm)", 0, 100, 40)
        dsz = r2[1].slider("Trip distance (km)", 1.0, 35.0, 10.0)
        sgz = r2[2].slider("Surge multiplier", 1.0, 2.5, 1.2)
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        dwz = r2[3].selectbox("Day", days, index=1)
        row = pd.DataFrame([dict(pickup=cats["pickup"].index(pkz), service=cats["service"].index(svz),
                                 weather=WEATHER.index(wxz), hour=hrz, dow=days.index(dwz), month=7,
                                 distance_km=dsz, surge=sgz, rainfall_mm=mmz)])[CF]
        p = R["m"].predict_proba(row)[0, 1] * 100
        k1, k2 = st.columns(2)
        kpi(k1, f"{p:.0f}%", "Predicted Cancellation Risk")
        kpi(k2, f"{p / R['base']:.1f}x", "vs Average Booking")

else:  # Demand Map
    lo, hi = st.slider("Hour of day", 0, 23, (8, 10))
    z = d[d.hour.between(lo, hi)].groupby("pickup").size().reset_index(name="bookings")
    z["lat"] = z.pickup.map(lambda k: ZONES[k][0])
    z["lon"] = z.pickup.map(lambda k: ZONES[k][1])
    z["height"] = z.bookings / z.bookings.max() * 9000
    deck = pdk.Deck(
        map_style="light", tooltip={"text": "{pickup}: {bookings} bookings"},
        initial_view_state=pdk.ViewState(latitude=28.61, longitude=77.18, zoom=9.2, pitch=45),
        layers=[pdk.Layer("ColumnLayer", z, get_position=["lon", "lat"], get_elevation="height",
                          radius=800, get_fill_color=[249, 200, 14, 220], pickable=True, extruded=True)])
    with st.container(border=True):
        st.markdown(f"**Pickup demand, {lo}:00 – {hi}:59** (column height = bookings)")
        st.pydeck_chart(deck)
    table(d[d.hour.between(lo, hi)], "select pickup Zone, count(*) Bookings from rides group by 1 order by 2 desc limit 8", "Busiest zones in this window")

