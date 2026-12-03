# Local development configuration

The development Compose stack reads credentials from local files under the
repository-root `secrets/` directory. These files are intentionally not tracked
by Git or included in application image build contexts. Create or provision the
files locally before starting the stack; do not add their contents to this
documentation.

Required files:

| File | Used by |
|---|---|
| `secrets/keycloak_client_secret_key` | Auth service Keycloak client |
| `secrets/postgres_password` | PostgreSQL and vacation planner |
| `secrets/redis_password` | Redis, auth service, flight service, and file import service |
| `secrets/grafana_admin_password` | Local Grafana admin account in the optional observability stack |
| `secrets/anthropic_api_key` | File import service. Must exist, and may be empty: imports then answer "not available" |

Use an Anthropic API key scoped to a workspace. Each import sends the uploaded
booking file to Anthropic and is billed to that key. The file import service
reads the key when it starts, so recreate it after changing the file.

Restrict local file permissions (for example, owner read/write only) and rotate
any credential that has previously been committed or otherwise exposed. Compose
mounts these files as read-only secrets at `/run/secrets/` inside the relevant
containers.

Non-secret development overrides can be supplied through the shell or an
ignored root `.env` file:

| Variable | Purpose | Default |
|---|---|---|
| `SERVER` | Flight API adapter (`rest`, `grpc`, or `graphql`) | `rest` |
| `SELENIUM_REMOTE_URL` | Selenium Grid URL for flight scraping | Uses `flight_service/conf.ini` when unset |
| `IMPORT_MODEL` | Claude model that reads booking files. It must accept structured output, `effort` and server-side `fallbacks` | `claude-opus-5-5` |
| `IMPORT_DAILY_LIMIT` | Accepted file imports per user per UTC day | `20` |
| `VITE_AUTH_BACKEND_URL` | Auth BFF URL used by the Vite development server | `http://localhost:8000` |

`fe-client` reads `VITE_AUTH_BACKEND_URL` at Vite startup. Its production image
is built with the same setting as a required build argument because Vite embeds
this value into the static bundle.

The local Compose dependencies require their secret files even when a
particular application feature is not being exercised. Production server-side
configuration and secret synchronization are documented and implemented in a
separate deployment phase.
