"""Test local auth against a recorded race/booking Git snapshot, without merging.

Run with the project's venv Python. All extracted code, databases and reports
stay under the ignored .tmp/dev02-03 directory. No remote writes are made.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import uuid


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--business-ref", default="origin/feature/race-booking")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    business_sha = subprocess.check_output(
        ["git", "rev-parse", "--verify", f"{args.business_ref}^{{commit}}"], cwd=root, text=True,
    ).strip()
    artifact_root = root / ".tmp" / "dev02-03"
    snapshot = artifact_root / f"integration-{uuid.uuid4().hex}"
    snapshot.mkdir(parents=True)
    archive = subprocess.check_output(["git", "archive", "--format=tar", business_sha], cwd=root)
    with tarfile.open(fileobj=io.BytesIO(archive)) as contents:
        for member in contents.getmembers():
            destination = (snapshot / member.name).resolve()
            if not destination.is_relative_to(snapshot.resolve()):
                raise ValueError("Archive member is outside the integration snapshot.")
            if member.isdir():
                destination.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(contents.extractfile(member).read())
            else:
                raise ValueError("Only regular files and directories are supported.")
    overlay = [
        "app/auth.py", "app/templates/base.html", "app/static/css/style.css",
        "requirements.txt", "requirements-dev.txt", "tests/conftest.py", "tests/test_auth.py",
    ]
    overlay.extend(str(path.relative_to(root)).replace("\\", "/")
                   for path in sorted((root / "app/templates/auth").glob("*.html")))
    for relative in overlay:
        destination = snapshot / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, destination)
    shutil.copy2(root / "scripts/auth_integration_cases.py", snapshot / "tests/test_auth_integration.py")
    manifest = {
        "business_ref": args.business_ref,
        "business_sha": business_sha,
        "local_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
        "overlay_sha256": {path: hashlib.sha256((root / path).read_bytes()).hexdigest() for path in overlay},
        "snapshot": str(snapshot.relative_to(root)),
    }
    (snapshot / "integration-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    command = [sys.executable, "-m", "pytest", "-q", "--junitxml=integration-results.xml"]
    result = subprocess.run(command, cwd=snapshot, env=env, capture_output=True, text=True, encoding="utf-8")
    (snapshot / "integration-output.txt").write_text(result.stdout + result.stderr, encoding="utf-8")
    (artifact_root / "latest-integration.json").write_text(
        json.dumps({**manifest, "exit_code": result.returncode}, indent=2), encoding="utf-8",
    )
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    print(f"Integration evidence: {snapshot.relative_to(root)}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
