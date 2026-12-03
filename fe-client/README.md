# Vacation Planner UI

The React 19 + Vite web app for planning Trips.

## Login

Login goes through the auth service, which keeps the tokens. The browser only holds its session cookie.

1. **Start Planning** sends the browser to Keycloak's login page.
2. Keycloak returns to the auth service (`/auth/login`), which exchanges the code, creates the session and redirects back to the app.
3. The app calls `/auth/silent_check` to learn who is logged in. Logout calls `/auth/logout`.

The code is in `src/services/authService.js` and `src/authContext.jsx`. Read auth state through `useAuth()`.

## Running

```bash
npm install
npm run dev      # http://localhost:3001
npm run build
npm run preview
npm run lint
```

The app needs the auth service and the trip service; `make vacation-planner` in the repository root starts them with the app.

## Configuration

All variables are optional and read at build time (at startup by the dev server).

| Variable | Default |
|---|---|
| `VITE_AUTH_BACKEND_URL` | `http://localhost:8000` |
| `VITE_KEYCLOAK_URL` | `https://keycloack.dfcubidesc.com` |
| `VITE_KEYCLOAK_REALM` | `habit-tracker` |
| `VITE_KEYCLOAK_CLIENT_ID` | `auth-service` |
| `VITE_KEYCLOAK_REDIRECT_URI` | `http://localhost:8000/auth/login` |
| `VITE_KEYCLOAK_SCOPES` | `openid profile email` |
| `VITE_TRIPS_USE_IN_MEMORY` | `false`; `true` keeps Trips in the browser's memory instead of calling the API |
| `VITE_FILE_IMPORT_ENABLED` | `false`; `true` offers "Import from file" on a Trip's Flights tab. Needs `file-import-service` running with `FILE_IMPORT_ENABLED=true`. Docker Compose sets both from `FILE_IMPORT_ENABLED`: see [File import](../docs/development-configuration.md#file-import) |

## Layout

```
src/
├── App.jsx              # routes
├── authContext.jsx      # who is logged in
├── Models.ts            # data models
├── services/            # authService.js, TripService.ts, ImportService.ts
├── components/          # screens, tabs, forms; wizard-steps/ for the new Trip wizard
├── config/              # constants, feature flags, shared option lists
├── hooks/
└── utils/
```
