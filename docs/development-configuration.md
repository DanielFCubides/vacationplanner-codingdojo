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
| `secrets/anthropic_api_key` | File import service. Must exist even while file import is off, and may be empty |

Restrict local file permissions (for example, owner read/write only) and rotate
any credential that has previously been committed or otherwise exposed. Compose
mounts these files as read-only secrets at `/run/secrets/` inside the relevant
containers.

## File import

Importing Flights from a booking file is **off by default**. While it is off, the
web app offers no upload and the import API answers 404. The service still
starts, and `/health` answers.

To switch it on, add this line to the ignored root `.env`:

```sh
FILE_IMPORT_ENABLED=true
```

Then recreate both containers, with the rest of the app running:

```sh
make run SERVICE=file-import-service
make run SERVICE=fe-client
```

Only the exact value `true` switches it on. Remove the line and run the same two
commands to switch it off.

Reading files with Claude needs a key in `secrets/anthropic_api_key`; with an
empty file, uploads answer "not available". Use an Anthropic API key scoped to a
workspace. Each import sends the uploaded booking file to Anthropic and is billed
to that key. The service reads the key when it starts, so recreate it after
changing the file.

To try imports without a key or cost, run [Ollama](https://ollama.com) on this
machine, pull a model, add `IMPORT_PROVIDER=ollama` to `.env` as well, and
recreate the service. The file's text then goes only to Ollama. This is for
testing: it reads PDFs that contain text, not images or scans, and a local
model's answers say nothing about how well Claude reads the same file.

Production does not include file import: `docker/compose.prod.yml` has no service
for it, and the web image is built without the flag.

## Other settings

Non-secret development overrides can be supplied through the shell or an
ignored root `.env` file:

| Variable | Purpose | Default |
|---|---|---|
| `SERVER` | Flight API adapter (`rest`, `grpc`, or `graphql`) | `rest` |
| `SELENIUM_REMOTE_URL` | Selenium Grid URL for flight scraping | Uses `flight_service/conf.ini` when unset |
| `FILE_IMPORT_ENABLED` | `true` switches file import on, in both the API and the web app. See [File import](#file-import) | `false` |
| `IMPORT_MODEL` | Claude model that reads booking files. It must accept structured output, `effort` and server-side `fallbacks` | `claude-opus-5-5` |
| `IMPORT_DAILY_LIMIT` | Accepted file imports per user per UTC day | `20` |
| `IMPORT_PROVIDER` | Who reads booking files: `claude`, or `ollama` for a local model. Anything else stops the service | `claude` |
| `OLLAMA_URL` | Where the service finds Ollama | `http://host.docker.internal:11434` in Compose |
| `OLLAMA_MODEL` | Local model, already pulled | `llama3.1:8b` |
| `VITE_AUTH_BACKEND_URL` | Auth BFF URL used by the Vite development server | `http://localhost:8000` |

`fe-client` reads `VITE_AUTH_BACKEND_URL` at Vite startup. Its production image
is built with the same setting as a required build argument because Vite embeds
this value into the static bundle.

The local Compose dependencies require their secret files even when a
particular application feature is not being exercised. Production server-side
configuration and secret synchronization are documented and implemented in a
separate deployment phase.
