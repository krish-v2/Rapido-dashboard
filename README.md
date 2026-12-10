# Rapido Delhi-NCR Ride Analytics Dashboard

An end-to-end analytics project for bike-taxi, auto and cab operations in Delhi-NCR: a data simulator,
SQL analysis (DuckDB), two machine-learning models, and a 12-page interactive Streamlit dashboard.

**Live demo:** _add your Streamlit Cloud link here_

> **Data disclaimer:** Rapido does not publish ride-level data. All 300K rides are **simulated** by
> `generate_data.py` using 20 real Delhi-NCR areas (real coordinates), Delhi's seasons and realistic behaviour.
> Effects such as "heavy rain raises demand and cancellations" are modelling assumptions, so the dashboard
> demonstrates the analysis pipeline rather than real Rapido findings. The code works unchanged on a real
> dataset with the same columns.

## What it answers

| Page | Question |
|---|---|
| Overview | How big is the business? When does demand happen (day x hour heatmap)? |
| Insights | What should the business do? Recommendations written automatically from the data |
| Trend | Peak day, hour, month; popular routes; demand by service |
| Cancellation | When, where and why do rides get cancelled? |
| Revenue | Revenue by month, service, area; fare distribution; surge in rain |
| Vehicles | Bike / Auto / Cab Economy / Premium / XL performance side by side |
| Weather | How do Clear, Cloudy, Light/Heavy Rain, Fog and Heatwave days change demand, surge and cancellations? |
| Rainfall Zones | Demand and cancellations in heavy-rainfall areas vs dry areas on the same day (IMD thresholds), with a 3D map |
| Captains | Top-rated captains, area-wise (minimum rated rides filter) |
| Demand Map | 3D map of pickups by hour range |
| Forecast | Gradient-boosting demand forecast, error vs baseline, what-if weather scenarios |
| Cancel Risk | Cancellation classifier, risk deciles, and a single-booking risk calculator |

## How it works

```
generate_data.py -> data/rides.csv.gz -> pandas (filters) -> DuckDB SQL (KPIs) -> Plotly / pydeck -> Streamlit
                                      \-> scikit-learn models (demand forecast, cancellation risk)
```

1. **Simulator:** hourly demand curves with rush hours, weekday/weekend effects, 60% growth over the period,
   a seasonal weather type per day, per-area rainfall, distance-based service choice, fare = (base + per-km) x surge,
   cancellation odds that rise with rain, peak hours and for autos, and about 1,300 captains with their own quality.
2. **SQL layer:** every KPI and most charts are DuckDB SQL queries over the filtered data.
3. **Models:** both use `HistGradientBoosting` from scikit-learn and are tested on the final 30 days, never on days
   they trained on.
   - *Demand forecast:* rides per area per hour from area, hour, weekday, month, trend, weather and local rainfall.
     Scored by WAPE on city-hour and area-day totals against a baseline (average by area/hour/weekday); it beats the
     baseline by about 14% at the default seed.
   - *Cancellation risk:* uses only information known at booking time (no wait time, to avoid leakage). AUC is about
     0.58, with the riskiest 10% of bookings cancelling about 1.6x as often as average. This is modest because
     much of the simulated cancellation is random, and the page reports it as is.
4. **Dashboard:** Streamlit with a light theme forced in `.streamlit/config.toml`.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

The dataset is generated automatically on first run (a few seconds). To regenerate it: `python generate_data.py`.
The ML pages train once on first visit (under a minute) and are cached after that.

## Vehicle photos (optional)

The Vehicles page draws built-in illustrations. To use real photos, add an `assets/` folder with `bike`, `auto`,
`cab_economy`, `cab_premium` and `cab_xl` (png/jpg/webp).

## Deploy free on Streamlit Community Cloud

1. Push this repo to GitHub.
2. Go to share.streamlit.io, create an app, and point it to `app.py`.
3. Paste the live link at the top of this README.

## Project structure

```
app.py              Streamlit dashboard (pages, SQL, models)
generate_data.py    Delhi-NCR ride, weather, rainfall and captain simulator
requirements.txt
.streamlit/config.toml
```

## Limitations and next steps

- Simulated data: findings reflect the simulator's assumptions.
- Cancellation drivers beyond what the simulator encodes (captain distance, ETA, app behaviour) are not modelled.
- Next: supply-vs-demand with live captain availability, real weather via Open-Meteo, a Power BI version of the key pages.

## Resume bullets

- Built an end-to-end ride-hailing analytics project for Delhi-NCR (Python, DuckDB SQL, scikit-learn, Streamlit) on a
  300K-ride simulated dataset with seasonal weather, area-level rainfall and 1,300 captains; deployed a 12-page
  interactive dashboard.
- Trained a gradient-boosting demand forecaster that cut error by about 14% against a seasonal-average baseline on a
  held-out month, plus a cancellation-risk classifier with a booking-level risk calculator.
- Quantified how heavy rainfall changes demand, cancellations and wait times by area, and auto-generated
  data-driven operating recommendations.
