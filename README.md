# Voyage Estimation & Decision System

[Open the planner](https://voyage-planner-rk.vercel.app/) · [Try the API](https://voyage-planner-rk.vercel.app/docs) · [FastAPI entry point](backend/main.py) · [Cost rules](backend/decision_engine.py)

Compare freight income with fuel, port charges and other expenses for a single voyage. The planner shows where the money goes and which assumptions drive a warning. It is a deterministic scenario calculator. The route catalog contains illustrative distances. The map connects ports for orientation only. Do not use this project for navigation or operational safety decisions.

## Run the app

Use Python 3.11 or later. From the repository root, create and activate a virtual environment, then run

```sh
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```

Open [the planner](http://127.0.0.1:8000/), [the original form](http://127.0.0.1:8000/classic/) or [interactive API docs](http://127.0.0.1:8000/docs). Windows users can also run `start_all.bat`. One server serves both clients and the API. No credentials are required.

## Try a scenario

```sh
curl http://127.0.0.1:8000/estimate -H 'Content-Type: application/json' -d '{
  "start_port":"Singapore", "end_port":"Shanghai", "speed":14,
  "fuel_consumption":30, "fuel_price":540, "port_charges":25000,
  "freight_income":180000, "other_costs":0, "currency":"USD"
}'
```

At 14 knots the example distance of 2,450 nautical miles takes 7.29 days. At 30 tons per day and $540 per ton, fuel costs $118,125. Total expense is $143,125. Net profit is $36,875, or 25.76% of expense. Fuel represents over 60% of expense, so the cost assessment drops to **GO WITH CAUTION**.

- `GET /routes` returns the 18 reversible example port pairs. The backend ignores repeated whitespace and letter case. Use `manual_distance` in nautical miles for a custom route. A missing route returns `needs_manual_distance` with empty estimates.
- `POST /estimate` validates the inputs, calculates duration and fuel using a constant daily burn rate, and rounds fuel cost to two decimals. A supplied `manual_fuel_cost` overrides the cost. Use one currency throughout. USD, EUR and INR are labels without exchange-rate conversion.
- Fuel cost plus port charges and other costs gives total expense. Net profit divided by total expense gives return on cost. The API field is `profit_percent`. A negative profit triggers **DO NOT SAIL**. The positive thresholds are 5% and 15%. Concentrations above 60% fuel or 20% port charges downgrade a strong result. A speed above 18 knots triggers a fuel warning.
- The service retries a failed tool once. A fuel failure requests a manual cost. A decision failure preserves the raw totals and asks for manual review. Invalid inputs return HTTP 422. `GET /health` reports availability.

## Development

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q backend
cd browser-demo
npm install
npm run build
```

The React source and built HTML are in [browser-demo](browser-demo/). Commit the generated index.html after editing the client. The classic client lives in [frontend](frontend/). Vercel loads `backend.main:app` using [pyproject.toml](pyproject.toml).

Built by [Rahul Kadyan](https://github.com/soulrahulrk). MIT License.
