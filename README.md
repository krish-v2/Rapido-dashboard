Rapido Delhi-NCR Analytics Dashboard

A dashboard I built to analyse ride-hailing demand in Delhi-NCR, in the style of Rapido. It looks at when and where people book rides, why rides get cancelled, how weather and rainfall change things, and which captains are rated best in each area. There are also two small models, one for forecasting demand and one for predicting cancellations.

Live app: (add link here)

About the data

Rapido doesn't share ride data, so everything here is simulated. I wrote a generator (generate_data.py) that creates about 300,000 rides across 20 real areas of Delhi-NCR, using their real coordinates. The simulation has rush hours, lower demand on weekends, steady growth over time, Delhi-style seasons (monsoon, winter fog, summer heat), and rainfall that differs from one area to another on the same day. It also has about 1,300 captains, each working one service from one home area.

Because I decided how weather and peak hours affect demand and cancellations, the dashboard isn't discovering real facts about Rapido. What it shows is the analysis itself. The same code should work on a real dataset with the same columns.

What's in it

There are 12 pages, switched from the sidebar:

Overview: main numbers, a day-by-hour heatmap, bookings by weather
Insights: a few findings and suggested actions, written automatically from whatever filters are selected
Trend: peak day, hour and month, popular routes, demand by service
Cancellation: when, where and why rides get cancelled
Revenue: revenue by month, service and area, fare spread, surge in rain
Vehicles: Bike, Auto, Cab Economy, Premium and XL compared
Weather: demand, surge and cancellations on clear, cloudy, rainy, foggy and heatwave days
Rainfall Zones: heavy-rain areas vs dry areas on the same day, with a 3D map. Rainfall levels use the IMD daily bands
Captains: top-rated captains, area by area
Demand Map: 3D map of pickups for a chosen range of hours
Forecast: demand forecast with a what-if option for weather
Cancel Risk: cancellation model plus a calculator for a single booking

The Year, Service and Pickup Location filters at the top apply to most pages.

How it's built

The data is generated with NumPy and pandas and saved as a compressed CSV. The app loads it with pandas and most of the numbers come from SQL queries run with DuckDB. Charts are Plotly (the maps use pydeck) and the app itself is Streamlit.

Both models use HistGradientBoosting from scikit-learn, and both are tested on the last 30 days of data, which the model never sees during training.

The demand forecast predicts rides per area per hour from the area, hour, weekday, month, trend, weather and local rainfall. A single area-hour only has around half a ride on average, so that level is mostly noise. I score the model on city-wide hourly totals and on area daily totals instead. On city hourly totals the error is about 17%, against about 19.6% for a baseline that just averages by area, hour and weekday.

The cancellation model only uses what is known when a booking is made, so I left out wait time. It isn't strong, with an AUC of about 0.58. The riskiest 10% of bookings get cancelled about 1.6 times as often as average. A lot of the cancellations in my simulation are random, so I wouldn't expect much more than that.

Running it
pip install -r requirements.txt
streamlit run app.py

The data is generated the first time you run it, which takes a few seconds. The two model pages train when you first open them and are cached after that.

If you want real vehicle photos on the Vehicles page, make an assets folder and add bike, auto, cab_economy, cab_premium and cab_xl images (png, jpg or webp). Without them it shows simple drawings.

Files
app.py: the dashboard, queries and models
generate_data.py: the data simulator
requirements.txt
.streamlit/config.toml: forces the light theme
Things I'd improve
Use real weather data (for example from Open-Meteo) instead of simulated weather
Add supply vs demand using captain availability
Rebuild the main pages in Power BI for comparison
