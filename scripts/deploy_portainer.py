#!/usr/bin/env python3
"""Deploy a published build manifest to a Git-backed Portainer Compose stack."""
import argparse
from contextlib import contextmanager
import ipaddress
import json
import os
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from publish_images import SHA, load_manifest

COMPOSE_FILE = "docker/compose.prod.yml"
IMAGE_VARIABLES = {
    "auth-service": "AUTH_SERVICE_TAG",
    "vacation-planner": "VACATION_PLANNER_TAG",
    "flight-service": "FLIGHT_SERVICE_TAG",
    "fe-client": "FE_CLIENT_TAG",
}
HEALTH_CHECKS = {
    "auth-service": (8000, "/health"),
    "vacation-planner": (8001, "/health"),
    "flight-service": (8002, "/"),
    "fe-client": (3001, "/"),
}
HEALTH_ATTEMPTS = 12
HEALTH_TIMEOUT = 5
HEALTH_DELAY = 10
RUNTIME_VARIABLES = (
    "KEYCLOAK_SERVER_URL", "KEYCLOAK_CLIENT_ID", "KEYCLOAK_REALM_NAME",
    "FRONTEND_URL", "KEYCLOAK_REDIRECT_URI", "REDIS_HOST", "KEYCLOAK_BASE_URL",
    "KEYCLOAK_REALM", "POSTGRES_HOST", "POSTGRES_USER", "POSTGRES_DB",
    "SELENIUM_REMOTE_URL",
)
OPTIONAL_VARIABLES = {"REDIS_PORT": "6379", "POSTGRES_PORT": "5432"}


def log(message):
    print(f"[deployment] {message}", flush=True)


@contextmanager
def external_call(operation, target):
    """Log external call progress without logging credentials or payloads."""
    log(f"Starting {operation}: {target}")
    try:
        yield
    except Exception as exc:
        log(f"Failed {operation}: {target} ({type(exc).__name__})")
        raise
    else:
        log(f"Completed {operation}: {target}")


def run_oras(action, reference, *args, **kwargs):
    with external_call(f"ORAS {action}", reference):
        return subprocess.run(["oras", action, reference, *args], check=True, **kwargs)


def runtime_environment():
    values = {}
    for name in RUNTIME_VARIABLES:
        value = os.environ.get(name, "")
        if not value.strip() or any(char in value for char in "\r\n\0"):
            raise ValueError(f"Missing or invalid runtime variable: {name}")
        values[name] = value
    for name, default in OPTIONAL_VARIABLES.items():
        value = os.environ.get(name) or default
        if not value.isdigit() or not 1 <= int(value) <= 65535:
            raise ValueError(f"Invalid port: {name}")
        values[name] = value
    return values


def merge_environment(existing, managed):
    if not isinstance(existing, list):
        raise ValueError("Invalid existing Portainer stack environment")
    values = {}
    for pair in existing:
        if not isinstance(pair, dict) or not isinstance(pair.get("name"), str) or not isinstance(pair.get("value"), str):
            raise ValueError("Invalid existing Portainer stack environment entry")
        name = pair["name"]
        if name in values:
            raise ValueError("Duplicate Portainer stack environment variable")
        if re.search(r"PASSWORD|SECRET|TOKEN|API_KEY", name, re.I) and not name.upper().endswith("_FILE"):
            raise ValueError("Existing stack environment contains a potentially secret value; move it to a secret file")
        values[name] = pair["value"]
    values.update(managed)
    return [{"name": name, "value": value} for name, value in values.items()]

def portainer_error_details(error):
    """Read only the error response body, not its headers."""
    return error.read().decode("utf-8", errors="replace")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class AmbiguousStack(ValueError):
    pass


class Portainer:
    def __init__(self, url, token):
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("PORTAINER_URL must be an HTTP(S) base URL without credentials, query, or fragment")
        if not token:
            raise ValueError("PORTAINER_API_TOKEN is required")
        self.url = url.rstrip("/")
        self.token = token
        self.opener = build_opener(NoRedirect)

    def request(self, method, path, payload=None, timeout=30):
        data = json.dumps(payload).encode() if payload is not None else None
        request = Request(self.url + "/api" + path, data=data, method=method,
                          headers={"X-API-Key": self.token, "Content-Type": "application/json"})
        target = f"{method} /api{path.split('?')[0]}"
        with external_call("Portainer API", target):
            try:
                with self.opener.open(request, timeout=timeout) as response:
                    return json.load(response)
            except HTTPError as exc:
                details = portainer_error_details(exc).replace(self.token, "[REDACTED]")
                raise ValueError(f"Portainer {target} failed with HTTP {exc.code}: {details}") from exc
            except TimeoutError as exc:
                raise ValueError(f"Portainer {target} timed out (request timeout: {timeout} seconds)") from exc
            except URLError as exc:
                if isinstance(exc.reason, TimeoutError):
                    raise ValueError(f"Portainer {target} timed out (request timeout: {timeout} seconds)") from exc
                raise ValueError(f"Portainer {target} connection failed: {type(exc.reason).__name__}") from exc


def deploy(client, endpoint, name, repository, revision, manifest, timeout=600, current_only=False):
    ref = f"refs/tags/deploy-{revision}"
    env = [{"name": "DOCKER_HUB_REGISTRY_SEBAS", "value": manifest["registry"]}]
    env += [
        {"name": variable, "value": manifest["images"][service]}
        for service, variable in IMAGE_VARIABLES.items()
    ]
    env += [{"name": key, "value": value} for key, value in runtime_environment().items()]
    log(f"Looking up stack {name} on endpoint {endpoint}")
    stacks = client.request("GET", "/stacks")
    if not isinstance(stacks, list):
        raise ValueError("Invalid Portainer stack list")
    matches = [s for s in stacks if s.get("Name") == name and s.get("EndpointId") == endpoint]
    if len(matches) > 1:
        raise AmbiguousStack("Multiple matching stacks found; refusing deployment")
    if not matches:
        if any(s.get("Name") == name for s in stacks):
            raise ValueError("A stack with this name exists on a different endpoint")
        if current_only:
            raise ValueError("Cannot redeploy current manifest: stack does not exist on the target endpoint")
        payload = {"Name": name, "RepositoryURL": repository,
                   "RepositoryReferenceName": ref, "ComposeFile": COMPOSE_FILE,
                   "RepositoryAuthentication": False, "Env": env}
        stack = client.request("POST", f"/stacks/create/standalone/repository?endpointId={endpoint}", payload, timeout=300)
        print("Created Git-backed stack")
    else:
        stack = matches[0]
        stack_id = stack.get("Id")
        if not isinstance(stack_id, int) or isinstance(stack_id, bool) or stack_id <= 0:
            raise ValueError("Invalid stack ID")
        stack = client.request("GET", f"/stacks/{stack_id}")
        info = stack.get("CurrentDeploymentInfo") or {}
        git = stack.get("GitConfig") or {}
        repo = info.get("RepositoryURL") or git.get("URL")
        path = info.get("ConfigFilePath") or git.get("ConfigFilePath") or stack.get("EntryPoint")
        if (stack.get("Id") != stack_id or stack.get("Name") != name
                or stack.get("EndpointId") != endpoint or stack.get("Type") != 2
                or not isinstance(repo, str) or repo.rstrip("/").removesuffix(".git") != repository.removesuffix(".git")
                or path != COMPOSE_FILE):
            raise ValueError("Existing stack does not match the expected Git repository, Compose path, or endpoint")
        if current_only and (info.get("ConfigHash") != revision or info.get("ReferenceName") != ref):
            raise ValueError("Current stack revision does not match verified production state")
        env = merge_environment(stack.get("Env") or [], {item["name"]: item["value"] for item in env})
        payload = {"RepositoryReferenceName": ref, "Env": env, "RepullImageAndRedeploy": True}
        stack = client.request("PUT", f"/stacks/{stack_id}/git/redeploy?endpointId={endpoint}", payload, timeout=300)
        print("Redeploying Git-backed stack")
    stack_id = stack.get("Id")
    if not isinstance(stack_id, int) or isinstance(stack_id, bool) or stack_id <= 0:
        raise ValueError("Portainer returned an invalid stack ID")
    log(f"Waiting up to {timeout} seconds for stack {stack_id} deployment")
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        stack = client.request("GET", f"/stacks/{stack_id}")
        status = stack.get("Status")
        log(f"Stack {stack_id} deployment status: {status}")
        if status == 1:
            info = stack.get("CurrentDeploymentInfo") or {}
            if info.get("ConfigHash") != revision or info.get("ReferenceName") != ref:
                raise ValueError("Portainer active stack does not report the expected Git revision and reference")
            print(f"Portainer deployment completed for stack {stack_id}; application health is unverified")
            return stack_id
        if status != 3:
            raise ValueError(f"Portainer deployment failed or has unexpected status: {status}")
        time.sleep(5)
    raise ValueError("Timed out waiting for Portainer deployment; check stack status before retrying")


def check_containers(client, endpoint, name, manifest):
    log(f"Starting container verification for stack {name} on endpoint {endpoint}")
    filters = urlencode({"all": "1", "filters": json.dumps({"label": [f"com.docker.compose.project={name}"]})})
    containers = client.request("GET", f"/endpoints/{endpoint}/docker/containers/json?{filters}")
    if not isinstance(containers, list):
        raise ValueError("Invalid Docker container list")
    failures = []
    for service in IMAGE_VARIABLES:
        log(f"Verifying container image and state: {service}")
        matches = [c for c in containers if c.get("Labels", {}).get("com.docker.compose.service") == service
                   and c.get("State") == "running"]
        image = f'{manifest["registry"]}/{service}:{manifest["images"][service]}'
        if len(matches) != 1:
            failures.append(service)
            continue
        inspected = client.request("GET", f"/endpoints/{endpoint}/docker/containers/{quote(matches[0]['Id'], safe='')}/json")
        expected = client.request("GET", f"/endpoints/{endpoint}/docker/images/{quote(image, safe='')}/json")
        if (not expected.get("Id") or inspected.get("Image") != expected["Id"]
                or not inspected.get("State", {}).get("Running")):
            failures.append(service)
    return failures


def check_health(host, service, port, path):
    opener = build_opener(NoRedirect)
    address = ipaddress.ip_address(host)
    host = f"[{host}]" if address.version == 6 else host
    for attempt in range(HEALTH_ATTEMPTS):
        try:
            with external_call("health check", f"{service} GET http://{host}:{port}{path} (attempt {attempt + 1}/{HEALTH_ATTEMPTS})"), \
                 opener.open(f"http://{host}:{port}{path}", timeout=HEALTH_TIMEOUT) as response:
                body = response.read(65536)
                if response.status != 200:
                    raise ValueError("Unexpected HTTP status")
                if service == "fe-client":
                    if "text/html" not in response.headers.get("Content-Type", "").lower():
                        raise ValueError("Frontend did not return HTML")
                else:
                    data = json.loads(body)
                    if service == "flight-service":
                        if data.get("status") not in ("alive", "running"):
                            raise ValueError("Unexpected flight health response")
                    elif data.get("status") != "healthy" or data.get("service") != service:
                        raise ValueError("Unexpected health response")
                return True
        except (OSError, ValueError, json.JSONDecodeError):
            pass
        if attempt + 1 < HEALTH_ATTEMPTS:
            time.sleep(HEALTH_DELAY)
    return False


def summary(message):
    print(message, flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as output:
            output.write(message + "\n")


def publish_state(repo, revision, digest, directory):
    state = {"schema_version": 1, "status": "verified",
             "current": {"revision": revision, "manifest_digest": digest}}
    path = Path(directory) / "production-state.json"
    path.write_text(json.dumps(state, indent=2) + "\n")
    run_oras("push", f"{repo}:production-state", "--artifact-type",
                    "application/vnd.vacation-planner.production-state.v1+json",
                    "production-state.json:application/json", cwd=directory)


def publish_status(repo, revision, status, changed, directory, unverified=None):
    path = Path(directory) / "deployment-status.json"
    path.write_text(json.dumps({"schema_version": 1, "revision": revision, "status": status,
                                "changed_services": changed,
                                "unverified_services": unverified}, indent=2) + "\n")
    run_oras("push", f"{repo}:deployment-status", "--artifact-type",
                    "application/vnd.vacation-planner.deployment-status.v1+json",
                    "deployment-status.json:application/json", cwd=directory)


def output(name, value):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as stream:
            stream.write(f"{name}={value}\n")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("deploy", "verify", "publish"),
                        help="deployment phase to run")
    return parser.parse_args()


@dataclass(frozen=True)
class DeploymentConfig:
    revision: str
    namespace: str
    endpoint: int
    stack_name: str
    github_repo: str
    services_host: str
    context_path: Path
    client: Portainer

    @property
    def manifest_repo(self):
        return f"docker.io/{self.namespace}/vacation-planner-manifests"


def load_config():
    """Read and validate the environment shared by the workflow phases."""
    if os.environ.get("DEPLOY_MODE", "build") not in ("build", "current"):
        raise ValueError("DEPLOY_MODE must be build or current")
    revision = os.environ.get("GITHUB_SHA", "")
    namespace = os.environ.get("DOCKER_HUB_REGISTRY_SEBAS", "")
    endpoint = os.environ.get("PORTAINER_ENDPOINT_ID", "")
    name = os.environ.get("PORTAINER_STACK_NAME", "")
    github_repo = os.environ.get("GITHUB_REPOSITORY", "")
    host = os.environ.get("SERVICES_HOST", "")
    if os.environ.get("DEPLOY_MODE", "build") == "current":
        with tempfile.TemporaryDirectory(prefix="current-state-") as directory:
            repo = f"docker.io/{namespace}/vacation-planner-manifests"
            run_oras("pull", f"{repo}:production-state", "-o", directory)
            state = json.loads((Path(directory) / "production-state.json").read_text())
            if state.get("status") != "verified":
                raise ValueError("Current production state is not verified")
            revision = (state.get("current") or {}).get("revision", "")
    if (not SHA.fullmatch(revision) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", namespace)
            or not re.fullmatch(r"[1-9][0-9]*", endpoint)
            or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name)
            or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", github_repo)):
        raise ValueError("Invalid revision, registry, endpoint ID, stack name, or GitHub repository")
    try:
        ipaddress.ip_address(host)
    except ValueError as exc:
        raise ValueError("SERVICES_HOST must be an IP address without a scheme or port") from exc
    return DeploymentConfig(
        revision=revision,
        namespace=namespace,
        endpoint=int(endpoint),
        stack_name=name,
        github_repo=github_repo,
        services_host=host,
        context_path=Path(os.environ["RUNNER_TEMP"]) / "vacation-planner-deployment.json",
        client=Portainer(os.environ.get("PORTAINER_URL", ""), os.environ.get("PORTAINER_API_TOKEN", "")),
    )


def load_context(config):
    """Load the context written by the deployment phase on this runner."""
    context = json.loads(config.context_path.read_text())
    if context.get("revision") != config.revision or context.get("registry") != config.namespace:
        raise ValueError("Deployment context does not match this run")
    return context


def fetch_build_manifest(config, directory):
    repo = config.manifest_repo
    reference = f"{repo}:build-{config.revision}"
    with external_call("ORAS manifest fetch", reference):
        descriptor = subprocess.run(
            ["oras", "manifest", "fetch", "--descriptor", reference],
            check=True, capture_output=True, text=True,
        )
    digest = json.loads(descriptor.stdout).get("digest", "")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("Invalid build manifest digest")
    run_oras("pull", f"{repo}@{digest}", "-o", directory)
    manifest = load_manifest(Path(directory) / "manifest.json", config.namespace)
    if manifest["revision"] != config.revision:
        raise ValueError("Build manifest revision does not match deployment revision")
    if os.environ.get("DEPLOY_MODE") == "current":
        with tempfile.TemporaryDirectory(prefix="current-state-") as state_dir:
            run_oras("pull", f"{repo}:production-state", "-o", state_dir)
            state = json.loads((Path(state_dir) / "production-state.json").read_text())
            if (state.get("status") != "verified"
                    or (state.get("current") or {}).get("manifest_digest") != digest):
                raise ValueError("Current build manifest does not match verified production state")
    return manifest, digest


def find_changed_services(config, manifest, directory):
    if os.environ.get("MANIFEST_BOOTSTRAP", "").lower() == "true":
        return list(IMAGE_VARIABLES)

    repo = config.manifest_repo
    run_oras("pull", f"{repo}:production-state", "-o", directory)
    state = json.loads((Path(directory) / "production-state.json").read_text())
    previous = state.get("current") or {}
    previous_digest = previous.get("manifest_digest", "")
    if state.get("status") != "verified" or not re.fullmatch(r"sha256:[0-9a-f]{64}", previous_digest):
        raise ValueError("Invalid previous verified production state")
    with tempfile.TemporaryDirectory(prefix="baseline-manifest-") as baseline_dir:
        run_oras("pull", f"{repo}@{previous_digest}", "-o", baseline_dir)
        baseline = load_manifest(Path(baseline_dir) / "manifest.json", config.namespace)
    if baseline["revision"] != previous.get("revision"):
        raise ValueError("Previous production state revision mismatch")
    return [service for service in IMAGE_VARIABLES
            if baseline["images"][service] != manifest["images"][service]]


def run_deployment(config, directory):
    """Mark the release unverified, deploy it, and save context for later steps."""
    log("Initiating deployment")
    if os.environ.get("DEPLOY_MODE") == "current":
        run_oras("pull", f"{config.manifest_repo}:deployment-status", "-o", directory)
        status = json.loads((Path(directory) / "deployment-status.json").read_text())
        if status.get("status") != "verified" or status.get("revision") != config.revision:
            raise ValueError("Current deployment requires manual revision before redeployment")
    log("Fetching build manifest and determining deployment scope")
    manifest, digest = fetch_build_manifest(config, directory)
    changed = find_changed_services(config, manifest, directory)
    kind = "full" if len(changed) == len(IMAGE_VARIABLES) else "partial"
    summary(f"## Deployment scope\n\n{kind.capitalize()} image change; changed services: {', '.join(changed) or 'none'}. "
            "Portainer still applies the full Compose stack.")
    log("Initiating deployment-status push")
    publish_status(config.manifest_repo, config.revision, "manual-revision-required", changed, directory)
    log("Initiating Portainer stack deployment")
    deploy(config.client, config.endpoint, config.stack_name,
           f"https://github.com/{config.github_repo}", config.revision, manifest,
           current_only=os.environ.get("DEPLOY_MODE") == "current")

    context = {"revision": config.revision, "registry": config.namespace,
               "digest": digest, "manifest": manifest, "changed": changed, "verified": False}
    config.context_path.write_text(json.dumps(context))
    output("deployed", "true")
    log("Deployment phase completed")


def run_verification(config, directory):
    """Check containers and service endpoints before authorizing state publication."""
    log("Initiating verification step")
    context = load_context(config)
    container_failures = check_containers(config.client, config.endpoint, config.stack_name, context["manifest"])
    health_failures = [service for service, (port, path) in HEALTH_CHECKS.items()
                       if not check_health(config.services_host, service, port, path)]
    failures = sorted(set(container_failures + health_failures))
    if failures:
        publish_status(config.manifest_repo, config.revision, "manual-revision-required",
                       context["changed"], directory, failures)
        summary("## Manual revision required\n\nUnverified services: " + ", ".join(failures)
                + ". Inspect and redeploy manually; production-state was not updated.")
        output("verified", "false")
        return

    context["verified"] = True
    config.context_path.write_text(json.dumps(context))
    output("verified", "true")
    log("Verification completed successfully")


def run_publication(config, directory):
    """Publish production state only after the verification phase has passed."""
    log("Initiating production-state publication")
    context = load_context(config)
    if context.get("verified") is not True:
        raise ValueError("Deployment has not passed verification")
    publish_state(config.manifest_repo, config.revision, context["digest"], directory)
    publish_status(config.manifest_repo, config.revision, "verified", context["changed"], directory)
    summary(f"## Deployment verified\n\nRevision `{config.revision}` passed stack, container and service checks.")


def main():
    args = parse_args()
    log(f"Starting {args.phase} phase; validating configuration")
    config = load_config()
    phases = {"deploy": run_deployment, "verify": run_verification, "publish": run_publication}
    with tempfile.TemporaryDirectory(prefix="deploy-manifest-") as directory:
        phases[args.phase](config, directory)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        print(f"Deployment failed: {exc}", file=sys.stderr)
        sys.exit(1)
