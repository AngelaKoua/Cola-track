# Backend analytics layer

This module exposes endpoints optimised for Business Intelligence (BI). They query the data
warehouse only, through the `dw` schema.

## Base URL

`/analytics`

## Endpoints

### 1. Dashboard overview

**GET** `/analytics/dashboard/overview`
All the data for the management dashboard in a single call: KPIs (with status against
targets, trend and change vs the previous period), time series, alerts, technician performance
and correlations.

- **Params**: `start_date`, `end_date` (YYYY-MM-DD), `equipment` (`all`, `osmoseur`, `remplisseuse`)

### 2. Global KPIs

**GET** `/analytics/kpi/global`
Headline indicators for a given period.

- **Params**: `start_date`, `end_date` (YYYY-MM-DD)
- **Source**: `dw.fact_osmoseur_hourly`, `dw.fact_remplisseuse_hourly`
- **Example response**:

```json
{
  "osmoseur": { "avg_recovery_rate": 75.3 },
  "remplisseuse": { "avg_efficiency": 92.1 }
}
```

### 3. Time series (charts)

**GET** `/analytics/series`
Data formatted for trend charts.

- **Params**:
  - `metric`: measure name (`taux_recuperation` = recovery rate, `rendement` = efficiency, etc.)
  - `start_date`, `end_date`
  - `granularity`: `day` (default), `hour`, `month`
- **Source**: `fact` + `dim_time` join
- **Frontend use**: ready for Recharts / Chart.js

### 4. Technician comparison

**GET** `/analytics/technician/comparison`
Performance ranking per operator.

- **Params**: `start_date`, `end_date`
- **Source**: `fact` + `dim_technician` join

### 5. Correlations

**GET** `/analytics/correlations`
Simple statistical analysis (SQL `CORR` function).

- **Example**: impact of temperature on efficiency.

## Dependencies

- Requires the ETL to have run at least once (`python -m scripts.etl.run_etl`, or
  `POST /admin/run-dw-etl` as a manager).
- Uses native SQL queries for OLAP performance.
