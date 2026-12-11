# Colatrack — Frontend

Interface web de Colatrack : tableau de bord de production, prédictions IA, monitoring IoT,
gestion des incidents et des techniciens, notifications temps réel et assistant conversationnel.

**Stack :** Next.js 16 (App Router, Turbopack) · React 19 · TypeScript (strict) · Tailwind CSS 4 · Recharts · Framer Motion · lucide-react

---

## Écrans

| Route | Écran | Contenu |
| --- | --- | --- |
| `/` | Connexion | Identifiants, ou bouton **« Voir la démo »** (accès en consultation seule, sans compte) |
| `/dashboard` | Tableau de bord | KPI de production avec seuils colorés, courbes d'évolution, bandeau d'alertes, sélection de l'équipement |
| `/dashboard/predictions` | Prédictions IA | Santé, probabilité de panne à 24 h, risque qualité, durée de vie restante, anomalies, diagnostic, recommandations, importance des variables, tendances capteurs, timeline |
| `/dashboard/iot-monitoring` | Monitoring IoT | Dernières lectures des capteurs de l'osmoseur et état de l'équipement |
| `/dashboard/input` | Saisie des relevés | Formulaires osmoseur / remplisseuse et tableau des mesures (ajout, modification, suppression) |
| `/dashboard/incidents` | Incidents | Tableau filtrable, création, assignation avec recherche d'utilisateur, échéance, résolution |
| `/dashboard/technicians` | Techniciens *(manager)* | Indicateurs de synthèse, liste, fiche détaillée avec statistiques d'activité |
| `/dashboard/energy` | Performance énergétique | Maquette (données statiques) : électricité, eau, air comprimé, énergie thermique |
| `/dashboard/profile` | Mon compte | Informations du compte, changement de mot de passe |

Sur toutes les pages du tableau de bord :

- **ColaAssist**, un chatbot qui reçoit le contexte de la page consultée ;
- la **cloche de notifications**, alimentée en temps réel par WebSocket ;
- en mode démo, un **bandeau** qui rappelle que les modifications sont désactivées.

## Choix techniques

- **Appels API centralisés** : tout passe par [src/services/](src/services/), un fichier par
  domaine. Les composants n'appellent jamais `fetch` directement. L'URL du backend n'est
  définie qu'à un seul endroit, [src/lib/config.ts](src/lib/config.ts).
- **Authentification** : le jeton JWT est stocké après la connexion par
  [AuthContext](src/context/AuthContext.tsx). [src/lib/auth.ts](src/lib/auth.ts) l'ajoute aux
  requêtes et renvoie vers la page de connexion en cas de jeton expiré (401).
- **État partagé** : `AuthContext` (session) et `DataContext` (mesures des machines).
- **Performance** : les composants Recharts sont chargés à la demande
  ([src/lib/dynamicCharts.ts](src/lib/dynamicCharts.ts)) pour alléger le premier chargement.
- **Organisation par fonctionnalité** : une page complexe garde ses propres `components/`,
  `hooks/` et `config/` (ex. [src/app/dashboard/technicians/](src/app/dashboard/technicians/)).
  Seuls les éléments réutilisés ailleurs vont dans `src/components/`.
- **Typage** : TypeScript en mode strict, types partagés dans [src/types/](src/types/).

## Lancer

Prérequis : Node.js ≥ 22. Pour `npm run dev`, le backend doit être installé (voir
[backend/README.md](../backend/README.md#installation)).

```bash
npm install
npm run dev            # frontend (:3000) + backend (:8000) en parallèle
npm run dev:frontend   # frontend seul
npm run build          # build de production
npm start              # servir le build
npm run lint           # ESLint
```

## Configuration

| Variable | Rôle | Défaut |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | URL du backend, **sans** `/api` (ex. `https://colatrack-api.onrender.com`) | `http://localhost:8000` |
| `NEXT_PUBLIC_WS_URL` | URL WebSocket (facultative, déduite de la précédente) | `ws://localhost:8000` |

Ces variables sont intégrées **au moment du build** : après une modification sur Vercel, il
faut redéployer.

## Déploiement

Déployé sur **Vercel** : *Root Directory* = `frontend`, framework Next.js détecté
automatiquement, variable `NEXT_PUBLIC_API_URL` = URL de l'API Render. L'URL Vercel doit
figurer dans `CORS_ORIGINS` côté backend.

## Structure

```text
frontend/
├── public/                  # Images statiques (logo, écran de connexion)
└── src/
    ├── app/                 # Routes (App Router)
    │   ├── page.tsx         # Connexion + bouton démo
    │   └── dashboard/       # Espace connecté (un dossier par écran)
    │       ├── page.tsx     # Tableau de bord principal
    │       ├── components/  hooks/  config/   # propres au tableau de bord (seuils KPI…)
    │       ├── predictions/  iot-monitoring/  input/  incidents/
    │       ├── technicians/ # avec ses propres components/ et hooks/
    │       ├── energy/
    │       └── profile/
    ├── components/          # Composants réutilisables, rangés par domaine
    │   ├── layout/          # Sidebar, Header, DashboardLayout, DemoBanner
    │   ├── ui/              # Button, Card, Input, Modal
    │   ├── predictions/     # Cartes santé / panne / qualité, graphiques RUL, analyse avancée
    │   ├── incidents/  forms/  notifications/  data-table/  dashboard/
    │   └── colaassist/      # Chatbot IA
    ├── context/             # État global (AuthContext, DataContext)
    ├── hooks/               # Hooks partagés (useNotifications)
    ├── lib/                 # Infrastructure : config (URL API), auth (jeton), utilitaires, graphiques
    ├── services/            # Tous les appels API, un fichier par domaine
    │                        # (api, dashboard, technicians, incident, iot, ml, notification, user, ai)
    └── types/               # Types TypeScript partagés
```

L'alias `@/` pointe vers `src/` (voir [tsconfig.json](tsconfig.json)).
