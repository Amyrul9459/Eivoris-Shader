#!/usr/bin/env python3
"""Validate EIVORIS material coverage and the compiled Android material-bin pack."""
from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "src/eivoris/pack_config.toml"
INVENTORY = ROOT / "src/eivoris/material_coverage.json"


def fail(message: str) -> None:
    raise SystemExit(f"[EIVORIS validation failed] {message}")


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: validate_material_pack.py <compiled.mcpack>")

    pack = Path(sys.argv[1])
    if not pack.is_file():
        fail(f"pack not found: {pack}")

    config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    configured = config.get("materials", [])
    documented = [entry["name"] for entry in inventory.get("materials", [])]

    if not configured:
        fail("pack_config.toml contains no materials")
    if len(configured) != len(set(configured)):
        fail("duplicate material names in pack_config.toml")
    if set(configured) != set(documented):
        fail(
            "material inventory and pack_config.toml differ; "
            f"config-only={sorted(set(configured)-set(documented))}, "
            f"inventory-only={sorted(set(documented)-set(configured))}"
        )

    version = config.get("version")
    if not isinstance(version, list) or not all(isinstance(v, int) for v in version):
        fail("pack_config.toml version must be an integer array")
    expected_version = [int(v) for v in version]

    with ZipFile(pack) as archive:
        names = archive.namelist()
        if "manifest.json" not in names:
            fail("manifest.json missing")
        manifest = json.loads(archive.read("manifest.json"))
        header = manifest.get("header", {})
        if not header.get("uuid"):
            fail("manifest header UUID missing")
        actual_version = header.get("version")
        if actual_version != expected_version:
            fail(
                f"manifest version {actual_version!r} does not match "
                f"pack_config version {expected_version!r}"
            )

        bins = [name for name in names if name.endswith(".material.bin")]
        if len(bins) != len(configured):
            fail(
                f"expected {len(configured)} material binaries for configured "
                f"materials, found {len(bins)}"
            )

        missing = [
            material for material in configured
            if not any(
                Path(name).name.lower().startswith(material.lower() + ".")
                or Path(name).stem.lower() == material.lower()
                for name in bins
            )
        ]
        if missing:
            fail(f"compiled material binaries missing: {', '.join(missing)}")

    print(f"Validated pack: {pack.name}")
    print(f"Version: {'.'.join(map(str, expected_version))}")
    print(f"Material binaries: {len(bins)}/{len(configured)}")
    for name in sorted(configured):
        print(f"  OK  {name}")


if __name__ == "__main__":
    main()
