# Colatrack — Frontend

Colatrack web interface: production dashboard, AI predictions, IoT monitoring, incident and
technician management, real-time notifications and a conversational assistant.

**Stack:** Next.js 16 (App Router, Turbopack) · React 19 · TypeScript (strict) · Tailwind CSS 4 · Recharts · Framer Motion · lucide-react

> The user interface is in French, as it is meant for the plant's teams.

---

## Screens

| Route | Screen | Content |
| --- | --- | --- |
| `/` | Login | Credentials, or the **“Voir la démo”** (view demo) button: read-only access without an account |
| `/dashboard` | Dashboard | Production KPIs with colour-coded thresholds, trend charts, alert banner, equipment selector |
| `/dashboard/predictions` | AI predictions | Health, 24-hour failure probability, quality risk, remaining useful life, anomalies, diagnosis, recommendations, feature importance, sensor trends, timeline |
| `/dashboard/iot-monitoring` | IoT monitoring | Latest sensor readings from the osmosis unit and device status |
| `/dashboard/input` | Data entry | Osmosis / filling machine forms and measurement table (add, edit, delete) |
| `/dashboard/incidents` | Incidents | Filterable table, creation, assignment with user search, deadline, resolution |
| `/dashboard/technicians` | Technicians *(manager)* | Summary indicators, list, detailed profile with activity statistics |
| `/dashboard/energy` | Energy performance | Mock-up (static data): electricity, water, compressed air, thermal energy |
| `/dashboard/profile` | My account | Account details, password change |

On every dashboard page:

- **ColaAssist**, a chatbot that receives the context of the current page;
- the **notification bell**, updated in real time over WebSocket;
- in demo mode, a **banner** reminding that changes are disabled.

## Technical choices

- **Centralised API calls**: everything goes through [src/services/](src/services/), one file per
  domain. Components never call `fetch` directly. The backend URL is defined in a single place,
  [src/lib/config.ts](src/lib/config.ts).
- **Authentication**: the JWT is stored after login by [AuthContext](src/context/AuthContext.tsx).
  [src/lib/auth.ts](src/lib/auth.ts) adds it to requests and sends the user back to the login
  page when the token expires (401).
- **Shared state**: `AuthContext` (session) and `DataContext` (machine measurements).
- **Performance**: Recharts components are loaded on demand
  ([src/lib/dynamicCharts.ts](src/lib/dynamicCharts.ts)) to lighten the first load.
- **Feature-based organisation**: a complex page keeps its own `components/`, `hooks/` and
  `config/` (e.g. [src/app/dashboard/technicians/](src/app/dashboard/technicians/)). Only
  elements reused elsewhere go to `src/components/`.
- **Typing**: strict TypeScript, shared types in [src/types/](src/types/).

## Running

Requirements: Node.js ≥ 22. For `npm run dev`, the backend must be installed (see
[backend/README.md](../backend/README.md#installation)).

```bash
npm install
npm run dev            # frontend (:3000) + backend (:8000) together
npm run dev:frontend   # frontend only
npm run build          # production build
npm start              # serve the build
npm run lint           # ESLint
```

## Configuration

| Variable | Role | Default |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | Backend URL, **without** `/api` (e.g. `https://colatrack-api.onrender.com`) | `http://localhost:8000` |
| `NEXT_PUBLIC_WS_URL` | WebSocket URL (optional, derived from the previous one) | `ws://localhost:8000` |

These variables are embedded **at build time**: after changing them on Vercel, redeploy.

## Deployment

Deployed on **Vercel**: *Root Directory* = `frontend`, Next.js framework detected
automatically, `NEXT_PUBLIC_API_URL` = Render API URL. The Vercel URL must be listed in the
backend's `CORS_ORIGINS`.

## Structure

```text
frontend/
├── public/                  # Static images (logo, login screen)
└── src/
    ├── app/                 # Routes (App Router)
    │   ├── page.tsx         # Login + demo button
    │   └── dashboard/       # Logged-in area (one folder per screen)
    │       ├── page.tsx     # Main dashboard (see dashboard/README.md)
    │       ├── components/  hooks/  config/   # dashboard-specific (KPI thresholds…)
    │       ├── predictions/  iot-monitoring/  input/  incidents/
    │       ├── technicians/ # with its own components/ and hooks/
    │       ├── energy/
    │       └── profile/
    ├── components/          # Reusable components, grouped by domain
    │   ├── layout/          # Sidebar, Header, DashboardLayout, DemoBanner
    │   ├── ui/              # Button, Card, Input, Modal
    │   ├── predictions/     # Health / failure / quality cards, RUL charts, advanced analysis
    │   ├── incidents/  forms/  notifications/  data-table/  dashboard/
    │   └── colaassist/      # AI chatbot
    ├── context/             # Global state (AuthContext, DataContext)
    ├── hooks/               # Shared hooks (useNotifications)
    ├── lib/                 # Infrastructure: config (API URL), auth (token), utilities, charts
    ├── services/            # All API calls, one file per domain
    │                        # (api, dashboard, technicians, incident, iot, ml, notification, user, ai)
    └── types/               # Shared TypeScript types
```

The `@/` alias points to `src/` (see [tsconfig.json](tsconfig.json)).
