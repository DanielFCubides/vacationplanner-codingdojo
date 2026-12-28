#!/usr/bin/env python3
"""Publish changed images and an immutable build mapping for a main commit."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SERVICES = {
    "auth-service": "auth_service",
    "vacation-planner": "vacation_stay_scrapper",
    "flight-service": "flight_service",
    "fe-client": "fe-client",
}
SHA = re.compile(r"^[0-9a-f]{40}$")


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def load_manifest(path, namespace):
    data = json.loads(path.read_text())
    if data.get("schema_version") != 1 or data.get("registry") != namespace or not SHA.fullmatch(data.get("revision", "")):
        raise ValueError("Invalid baseline build manifest")
    images = data.get("images")
    if not isinstance(images, dict) or set(images) != set(SERVICES) or any(not re.fullmatch(r"sha-[0-9a-f]{40}", str(tag)) for tag in images.values()):
        raise ValueError("Invalid baseline image tags")
    return data


def descriptor(reference, missing_ok=False):
    result = subprocess.run(["oras", "manifest", "fetch", "--descriptor", reference],
                            capture_output=True, text=True)
    if result.returncode:
        error = result.stderr
        not_found = f'failed to find "{reference}": {reference}: not found'
        if missing_ok and (re.search(r"MANIFEST_UNKNOWN|manifest unknown", error, re.I)
                           or not_found in error):
            return None
        raise ValueError(f"Cannot resolve registry reference {reference}: {error.strip()}")
    digest = json.loads(result.stdout).get("digest", "")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError(f"Invalid descriptor for {reference}")
    return digest


def create_plan(repo, namespace, revision, root):
    bootstrap = os.environ.get("MANIFEST_BOOTSTRAP", "false").lower()
    if bootstrap not in ("true", "false", ""):
        raise ValueError("MANIFEST_BOOTSTRAP must be true or false")
    baseline = None
    if bootstrap != "true":
        status_digest = descriptor(f"{repo}:deployment-status", missing_ok=True)
        state_digest = descriptor(f"{repo}:production-state", missing_ok=True)
        if (status_digest is None) != (state_digest is None):
            raise ValueError("Incomplete deployment state; manual investigation required")
        if state_digest:
            run("oras", "pull", f"{repo}@{status_digest}", "-o", str(root))
            status = json.loads((root / "deployment-status.json").read_text())
            run("oras", "pull", f"{repo}@{state_digest}", "-o", str(root))
            state = json.loads((root / "production-state.json").read_text())
            current = state.get("current") or {}
            digest = current.get("manifest_digest", "")
            if (status.get("status") != "verified" or state.get("status") != "verified"
                    or status.get("revision") != current.get("revision")
                    or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest)):
                raise ValueError("Unverified or invalid deployment state")
            run("oras", "pull", f"{repo}@{digest}", "-o", str(root))
            baseline = load_manifest(root / "manifest.json", namespace)
            if current.get("revision") != baseline["revision"]:
                raise ValueError("Production state and build manifest revision do not match")
            run("git", "merge-base", "--is-ancestor", baseline["revision"], revision)
    if baseline:
        changed = run("git", "diff", "--name-only", "-z", baseline["revision"], revision,
                      stdout=subprocess.PIPE).stdout.decode().split("\0")
        shared = any(path and not any(path.startswith(folder + "/") for folder in SERVICES.values()) for path in changed)
        selected = [service for service, folder in SERVICES.items()
                    if shared or any(path.startswith(folder + "/") for path in changed)]
        images = dict(baseline["images"])
    else:
        selected, images = list(SERVICES), {}
    return {"revision": revision, "registry": namespace, "selected": selected, "images": images}


def validate_plan(plan, namespace, revision):
    selected, images = plan.get("selected"), plan.get("images")
    if (plan.get("revision") != revision or plan.get("registry") != namespace
            or not isinstance(selected, list) or len(set(selected)) != len(selected)
            or any(s not in SERVICES for s in selected) or not isinstance(images, dict)
            or any(s not in SERVICES or not re.fullmatch(r"sha-[0-9a-f]{40}", str(tag))
                   for s, tag in images.items())
            or set(SERVICES) - set(selected) - set(images)):
        raise ValueError("Invalid build plan")


def record_reference(repo, service, revision):
    return f"{repo}:image-{service}-{revision}"


def verified_record(repo, namespace, revision, service, root):
    reference = record_reference(repo, service, revision)
    digest = descriptor(reference, missing_ok=True)
    if digest is None:
        return False
    with tempfile.TemporaryDirectory(dir=root) as directory:
        run("oras", "pull", f"{repo}@{digest}", "-o", directory)
        record = json.loads((Path(directory) / "image-record.json").read_text())
    image = f"docker.io/{namespace}/{service}:sha-{revision}"
    if (record.get("revision") != revision or record.get("service") != service
            or record.get("image") != image
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", record.get("digest", ""))
            or descriptor(image) != record["digest"]):
        raise ValueError(f"Invalid or mismatched success record for {service}")
    return True


def build_service(repo, namespace, revision, plan, service, root):
    if service not in plan["selected"]:
        print(f"{service} unchanged; using deployed image")
        return
    if verified_record(repo, namespace, revision, service, root):
        print(f"{service} already built and verified")
        return
    image = f"docker.io/{namespace}/{service}:sha-{revision}"
    if descriptor(image, missing_ok=True) is not None:
        raise ValueError(f"{service} image exists without a success record; inspect before retrying")
    metadata = root / "metadata.json"
    command = ["docker", "buildx", "build", "--push", "--platform", "linux/amd64,linux/arm64",
               "--target", "prod", "--metadata-file", str(metadata), "-t", image]
    if service == "fe-client":
        for name in ("VITE_AUTH_BACKEND_URL", "VITE_KEYCLOAK_URL", "VITE_KEYCLOAK_REALM",
                     "VITE_KEYCLOAK_CLIENT_ID", "VITE_KEYCLOAK_REDIRECT_URI"):
            value = os.environ.get(name, "")
            if not value.strip() or any(char in value for char in "\r\n\0"):
                raise ValueError(f"Missing or invalid public frontend build variable: {name}")
            if name in ("VITE_AUTH_BACKEND_URL", "VITE_KEYCLOAK_URL", "VITE_KEYCLOAK_REDIRECT_URI") and not value.startswith(("https://", "http://")):
                raise ValueError(f"{name} must be a public HTTP(S) URL")
            command.extend(["--build-arg", f"{name}={value}"])
        command.extend(["--build-arg", f"VITE_KEYCLOAK_SCOPES={os.environ.get('VITE_KEYCLOAK_SCOPES', '')}"])
    command.append(SERVICES[service])
    run(*command)
    digest = json.loads(metadata.read_text()).get("containerimage.digest", "")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest) or descriptor(image) != digest:
        raise ValueError(f"Published image digest mismatch for {service}")
    record = {"revision": revision, "service": service, "image": image, "digest": digest}
    (root / "image-record.json").write_text(json.dumps(record, sort_keys=True) + "\n")
    run("oras", "push", record_reference(repo, service, revision), "--artifact-type",
        "application/vnd.vacation-planner.image-record.v1+json", "image-record.json:application/json", cwd=root)


def publish_manifest(repo, namespace, revision, plan, root):
    images = dict(plan["images"])
    for service in plan["selected"]:
        if not verified_record(repo, namespace, revision, service, root):
            raise ValueError(f"Missing success record for {service}")
        images[service] = f"sha-{revision}"
    manifest = {"schema_version": 1, "revision": revision, "registry": namespace, "images": images}
    reference = f"{repo}:build-{revision}"
    existing = descriptor(reference, missing_ok=True)
    if existing:
        with tempfile.TemporaryDirectory(dir=root) as directory:
            run("oras", "pull", f"{repo}@{existing}", "-o", directory)
            if load_manifest(Path(directory) / "manifest.json", namespace) != manifest:
                raise ValueError("Existing build manifest does not match the build plan")
        print(f"Verified existing build manifest build-{revision}")
        return
    (root / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    run("oras", "push", reference, "--artifact-type",
        "application/vnd.vacation-planner.manifest.v1+json", "manifest.json:application/json", cwd=root)
    print(f"Published build manifest build-{revision}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("plan", "build", "publish"))
    parser.add_argument("--service", choices=SERVICES)
    args = parser.parse_args()
    namespace = os.environ.get("DOCKER_HUB_REGISTRY_SEBAS", "")
    revision = os.environ.get("GITHUB_SHA", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", namespace) or not SHA.fullmatch(revision):
        raise ValueError("Invalid registry or revision")
    repo = f"docker.io/{namespace}/vacation-planner-manifests"
    with tempfile.TemporaryDirectory(prefix="image-manifest-") as directory:
        root = Path(directory)
        if args.phase == "plan":
            plan = create_plan(repo, namespace, revision, root)
            print("Build plan:", ", ".join(plan["selected"]) or "no image changes")
            Path(os.environ["PLAN_PATH"]).write_text(json.dumps(plan, sort_keys=True) + "\n")
        else:
            path = Path(os.environ["PLAN_PATH"])
            try:
                plan = json.loads(path.read_text())
            except (OSError, json.JSONDecodeError) as exc:
                raise ValueError("Build plan artifact is missing or invalid") from exc
            validate_plan(plan, namespace, revision)
            if args.phase == "build":
                if not args.service:
                    parser.error("build requires --service")
                build_service(repo, namespace, revision, plan, args.service, root)
            else:
                publish_manifest(repo, namespace, revision, plan, root)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        print(f"Image publishing failed: {exc}", file=sys.stderr)
        sys.exit(1)
