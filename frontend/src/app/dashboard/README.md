# Management dashboard

## Overview

The **management dashboard** (`/dashboard`) is the main view for running the plant. It brings
together the data from the data warehouse.

## Key features

### 1. Global filters

- Equipment selector (osmosis unit / filling machine).
- Date range (start / end) at the top right.
- Applies to every KPI and chart on the page.
- Refresh button to reload the data from the API.

### 2. Sections

- **KPI cards**: headline indicators (efficiency, output, downtime…), coloured according to the
  thresholds in [config/kpiThresholds.ts](config/kpiThresholds.ts).
- **Alert banner**: alerts returned by the analytics API with the dashboard data.
- **Time-series charts**:
  - efficiency curve (filling machine);
  - recovery rate curve (osmosis unit).
- **Advanced analysis**:
  - correlation (e.g. temperature vs efficiency);
  - water quality (osmosis unit).
- **Team ranking**: technicians sorted by efficiency.

## Technical architecture

- **Data source**: analytics API (`/analytics/*`), called from
  [src/services/dashboardService.ts](../../services/dashboardService.ts).
- **Data loading**: [hooks/useDashboardData.ts](hooks/useDashboardData.ts).
- **Components**:
  - `components/DashboardCharts.tsx`: `TimeSeriesChart` and `CorrelationChart` (Recharts);
  - `components/TechnicianTable.tsx`: performance table;
  - `components/AlertBanner.tsx`, `components/EquipmentSelector.tsx`;
  - `src/components/dashboard/KPICard.tsx`: KPI card shared with other pages.

## Adding a new chart

1. Create the endpoint in `backend/analytics/router.py`.
2. Add the call in `src/services/dashboardService.ts`, then expose the data through `useDashboardData`.
3. Reuse `TimeSeriesChart`, or create a new component in `DashboardCharts.tsx`.
