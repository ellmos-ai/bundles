#!/usr/bin/env python3
"""Rebuild the marker overlay (marker/*.json) from the versioned source pins.

The marker recipe names its components by module version only. The exact public
commit of each component, the SHA-256 of its provider manifest and the derived
catalog, bindings and provenance live in ``marker/``. They are generated from one
input, ``marker/provider-pins.v1.json``; nothing in ``marker/`` is edited by hand.

    python tools/bind_marker.py            # write the overlay from the pins (offline)
    python tools/bind_marker.py --check    # exit 1 when the overlay differs (offline)
    python tools/bind_marker.py --fetch    # refresh manifests + hashes in the pins from GitHub
    python tools/bind_marker.py --fetch --check   # compare the pins with GitHub, write nothing

To move a pin: change ``commit`` of a provider (and ``scope`` if needed) in the pins
file, run ``--fetch`` (network), then run the tool without options. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PINS = "marker/provider-pins.v1.json"
RECIPE = "manifests/bundles/marker/bundle.v1.json"
RAW = "https://raw.githubusercontent.com/"
GUI_ID = "ellmos-system-gui"  # bound through its release archive, not a provider commit
VISIBLE = {"public", "public-candidate"}


def canonical_hash(value: dict[str, Any]) -> str:
    """Same algorithm as the export tool: sorted keys, compact separators, no own content_hash."""
    unsigned = {k: v for k, v in value.items() if k != "content_hash"}
    payload = json.dumps(unsigned, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def dump(value: dict[str, Any], *, seal: bool = False) -> bytes:
    if seal:
        value["content_hash"] = canonical_hash(value)
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def build(root: Path) -> dict[str, bytes]:
    """Return overlay file name -> bytes. Pure function of the pins and the recipe hash."""
    pins = read_json(root / PINS)
    recipe = read_json(root / RECIPE)
    rows = pins["providers"]
    hosts = [row["id"] for row in rows if "runtime.host" in row["manifest"]["provides"]]
    if hosts != ["mile201"]:
        raise SystemExit(f"error: exactly one runtime.host (mile201) expected, found {hosts}")

    files: dict[str, bytes] = {"skills-crosswalk.json": dump({"skills": []})}
    registry = pins["skills_registry"]
    files["registry-bindings.json"] = dump({
        "schema": "ellmos.component-registry-bindings.v1",
        "sources": {
            "registry:skills-components": {"uri": registry["uri"], "sha256": registry["sha256"]},
            "crosswalk:skills": {"uri": "repo://marker/skills-crosswalk.json",
                                 "sha256": sha256(files["skills-crosswalk.json"])},
        },
    }, seal=True)

    modules: list[dict[str, Any]] = []
    bindings: dict[str, Any] = {}
    evidence: list[dict[str, Any]] = []
    for row in rows:
        module, raw = row["id"], row["manifest"]
        if raw["id"] != module or raw["visibility"] not in VISIBLE:
            raise SystemExit(f"error: {module}: manifest id or visibility does not fit the pin")
        modules.append({**raw,
                        "source_of_truth": {"type": "git-repository", "path": ".", "repository": row["repository"]},
                        "commit_sha": row["commit"]})
        evidence.append({"id": module, "repository": row["repository"], "commit": row["commit"],
                         "source_availability": row["scope"], "provider_manifest_sha256": row["manifest_sha256"],
                         "provider_declared_source": raw["source_of_truth"]})
        if module == GUI_ID:
            continue
        capability = row["required_capability"] or raw["provides"][0]
        if capability not in raw["provides"]:
            raise SystemExit(f"error: {module}: required capability {capability} is not provided")
        bindings[f"module:{module}"] = {
            "component_type": "module", "catalog_id": module, "repository": row["repository"],
            "commit": row["commit"], "placement_id": module, "required_provides": [capability],
            "provider_manifest": row["manifest_path"]}

    files["modules.catalog.json"] = dump({"modules": modules})
    files["component-bindings.json"] = dump({
        "schema": "ellmos.open-ocean-component-bindings.v1", "id": "marker-local-provider-bindings",
        "version": "1.0.0", "authority": {"kind": "integration-overlay", "runtime_authority": False},
        "bindings": bindings}, seal=True)
    files["system.v1.json"] = dump({
        "schema": "ellmos.system.v1", "id": "marker", "authority": {"runtime_authority": False},
        "bundle_refs": [{"ref": "marker", "content_hash": recipe["content_hash"]}]})
    files["source-provenance.json"] = dump({
        "status": pins["status"],
        "github_publication_pending": pins["github_publication_pending"],
        "skills_registry": registry,
        "gui_release": pins["gui_release"],
        "providers": evidence,
        "inputs_sha256": {name: sha256(files[name]) for name in
                          ("system.v1.json", "modules.catalog.json", "component-bindings.json")},
    })
    return files


def get(url: str) -> bytes:
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            return response.read()
    except OSError as exc:  # HTTPError and URLError are both OSError
        raise SystemExit(f"error: cannot read {url}: {exc}") from exc


def refreshed(root: Path) -> dict[str, Any]:
    """The pins with manifest bodies and hashes re-read from GitHub at the pinned commits."""
    pins = read_json(root / PINS)
    for row in pins["providers"]:
        path = row["repository"].removeprefix("https://github.com/")
        data = get(f"{RAW}{path}/{row['commit']}/{row['manifest_path']}")
        row["manifest_sha256"], row["manifest"] = sha256(data), json.loads(data)
    registry = pins["skills_registry"]
    owner_repo, _, rest = registry["uri"].removeprefix("repo://").partition("@")
    commit, _, file_path = rest.partition("/")
    data = get(f"{RAW}{owner_repo}/{commit}/{file_path}")
    registry["sha256"] = sha256(data)
    registry["git_blob"] = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    return pins


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="report drift instead of writing; exit 1 on drift")
    parser.add_argument("--fetch", action="store_true", help="refresh manifests and hashes in the pins from GitHub")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (default: this checkout)")
    args = parser.parse_args(argv)
    root = args.root

    if args.fetch:
        new = dump(refreshed(root))
        old = (root / PINS).read_bytes()
        if args.check:
            print("pins match GitHub" if new == old else f"drift: {PINS} differs from GitHub")
            return 0 if new == old else 1
        (root / PINS).write_bytes(new)
        print(f"{PINS} {'unchanged' if new == old else 'updated'}")
        return 0

    files = build(root)
    drift = [name for name, data in files.items()
             if not (root / "marker" / name).is_file() or (root / "marker" / name).read_bytes() != data]
    if args.check:
        print("marker overlay current" if not drift else "drift: " + ", ".join(f"marker/{n}" for n in drift))
        return 1 if drift else 0
    for name in drift:
        (root / "marker" / name).write_bytes(files[name])
    print(f"marker overlay written ({len(drift)} changed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
