"""The marker overlay is generated from marker/provider-pins.v1.json and must stay in step with it."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "bind_marker.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", "-S", str(TOOL), *args], capture_output=True,
                          text=True, encoding="utf-8", check=False)


def test_overlay_matches_the_pins_offline() -> None:
    result = run("--check")
    assert result.returncode == 0, result.stdout + result.stderr


def test_changed_pin_is_reported_as_drift(tmp_path: Path) -> None:
    shutil.copytree(ROOT / "marker", tmp_path / "marker")
    recipe = tmp_path / "manifests" / "bundles" / "marker"
    recipe.mkdir(parents=True)
    shutil.copy(ROOT / "manifests" / "bundles" / "marker" / "bundle.v1.json", recipe)
    pins_path = tmp_path / "marker" / "provider-pins.v1.json"
    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    pins["providers"][0]["commit"] = "0" * 40
    pins_path.write_text(json.dumps(pins, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    result = run("--check", "--root", str(tmp_path))
    assert result.returncode == 1
    assert "marker/component-bindings.json" in result.stdout
