# Production image publishing

`.github/workflows/ci.yml` runs on pushes to `main`. It plans changes once,
builds service images in parallel matrix jobs, then publishes a build mapping as an OCI artifact in
`<DOCKER_HUB_REGISTRY_SEBAS>/vacation-planner-manifests:build-<full-sha>`.
The plan is passed to build and publish jobs as a workflow artifact, avoiding
GitHub's secret-masking rules for job outputs. It contains only the revision,
registry namespace, selected services, and image tags—not credentials.
There is no test workflow yet. After publishing, CI calls the reusable
`.github/workflows/deploy.yml` Continuous Deployment workflow. Deployment,
verification, and publishing verified production state are separate steps.
The calling workflow's concurrency group covers both build and deployment.

After publishing the manifest, CI creates a lightweight Git tag named
`deploy-<full-sha>` pointing directly to the same commit. Portainer requires a
Git reference rather than a raw SHA. Protect `deploy-*` tags against modification
and deletion with a GitHub ruleset, while allowing the GitHub Actions identity
to create them. CI requires `contents: write`. The tag creation step verifies an
existing tag points directly to the expected commit and never moves it.

## GitHub production environment

Configure `DOCKER_HUB_REGISTRY_SEBAS` (Docker Hub namespace) and the public
`VITE_AUTH_BACKEND_URL` as variables, and `DOCKER_USERNAME_SEBAS` and
`DOCKER_PASSWORD_SEBAS` as secrets. The Docker Hub account needs push access to
all four image repositories and the manifest repository. Registry access must
also permit reading the artifacts. No secrets belong in frontend build args.
The image build also requires public `VITE_KEYCLOAK_URL`,
`VITE_KEYCLOAK_REALM`, `VITE_KEYCLOAK_CLIENT_ID`, and
`VITE_KEYCLOAK_REDIRECT_URI` variables; `VITE_KEYCLOAK_SCOPES` is optional.
All Vite values are public, embedded in the image and require an image rebuild
to change. The runtime stack variables are documented in
`production-config-sync.md`; optional `REDIS_PORT` and `POSTGRES_PORT` default
to 6379 and 5432.

Configure `PORTAINER_URL` (HTTP or HTTPS base URL), `PORTAINER_ENDPOINT_ID` and
`PORTAINER_STACK_NAME` (normally `vacation-planner`) and `SERVICES_HOST`
(IP address without scheme or port, reachable over HTTP on ports 8000, 8001,
8002 and 3001)
as variables, and
`PORTAINER_API_TOKEN` as a secret. The token must be able to list all relevant
stacks and create and manage stacks on the target standalone Docker environment.
The GitHub runner must reach Portainer. HTTP sends the Portainer API token in
plaintext; use a trusted network and move to HTTPS as soon as possible. For
HTTPS, the runner must trust the certificate. Portainer
must reach the public Git repository and pull the images; host configuration
and secret files must already exist (see `production-config-sync.md`).

The workflow finds a matching stack by name and endpoint or creates it from
`docker/compose.prod.yml`. An existing stack must be a Compose stack using the
same repository and Compose path. Ambiguous matches and API errors stop the
deployment. Portainer's asynchronous deployment status is checked for up to
10 minutes. The workflow checks running Compose containers and their image IDs
via the Portainer Docker proxy, then checks auth and vacation planner `/health`,
flight `/`, and the frontend index. These are liveness checks, not dependency
or functional tests. Each HTTP check gets up to 12 attempts with a five-second
timeout and ten-second delay. The proxy token needs Docker container and image
inspection access. Rollback and a dedicated manual recovery workflow are not
implemented.

Before applying the stack, the workflow publishes a `deployment-status` marker
requiring manual revision. It reports changed image tags as full or partial, but
Portainer still applies the entire Compose stack. Only after all checks pass does
it publish `production-state` and mark the deployment verified. Incomplete
container or health validation failures leave the marker in place, report the
unverified services in the job summary, and finish with manual revision required.
Portainer API errors, stack deployment errors, and other operational errors fail
the job and also leave the marker in place. Investigate before retrying;
there is no independent service
recovery job yet. Normal builds refuse an unresolved marker or a mismatch with
the verified production state. Registry errors when writing state require manual
investigation, even if services appear healthy.

When no production state or deployment status exists, all four services are
selected. Only an explicit registry manifest-unknown response counts as absent;
access and network failures stop the build. For an explicit initial bootstrap,
set `MANIFEST_BOOTSTRAP=true`: all four images are selected.
Bootstrap ignores any prior state, so remove
or set the variable to `false` before later builds. Bootstrap bypasses the
baseline and deployment-status checks and must never be used to bypass manual
revision. Restrict access to this variable and registry writes. Registry tags
are not protected by a compare-and-swap operation: all deployers and manual
recovery processes must be serialized and external writers must not alter these
artifacts.

Normal builds retrieve `production-state` and its current build manifest by OCI
digest, verify the namespace and revision, and compare the deployed revision to
the current main commit. A changed service directory rebuilds that service; a
change outside the four service directories conservatively rebuilds all four.
The baseline must be an ancestor of the new revision. A production rollback can
therefore cause subsequent builds to rebuild all changes since the rolled-back
revision. If the baseline cannot be read or verified the build fails rather than
assuming tags. The manifest records a full SHA revision and four SHA tags.

Each successful build writes an OCI record tagged `image-<service>-<full-sha>`
containing the pushed image digest. A rerun verifies the record and image digest
before reusing the image; a failed service does not prevent other matrix jobs
finishing. The combined build manifest is published only when all selected
services have verified records. A matching existing build manifest is reused;
a mismatch fails. If an image was pushed but the job failed before writing its
record, the workflow fails closed and requires manual investigation instead of
overwriting the image. Protect `image-*` and `build-*` tags with registry
immutability rules, and restrict who can write them. Image tags also need
registry-side immutability policies if available: the build workflow alone does
not prevent a writer from replacing an application image tag. Treat registry
credentials and access controls accordingly. Docker Hub OCI artifact support and
the first real build must be verified before relying on the pipeline.

The build manifest is not evidence of a successful deployment; only a matching
verified production state and deployment status record the workflow checks.
Public frontend Keycloak URLs and redirects are baked into the bundle.
