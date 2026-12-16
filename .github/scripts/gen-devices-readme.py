#!/usr/bin/env python3
"""Regenerates README.md device table in-place using Python stdlib only (zero PAT / zero PyGithub)."""
import json, re, urllib.request
from pathlib import Path

RELEASE_CFG_URL = "https://raw.githubusercontent.com/Project-Elixir/docs/json/config/release.json"
RAW_SVG_BASE = "https://raw.githubusercontent.com/Project-Elixir/docs/json/assets/svg"
START_COMMENT = "<!--START_SECTION:devices-->"
END_COMMENT = "<!--END_SECTION:devices-->"
RE_PATTERN = f"{START_COMMENT}[\s\S]+{END_COMMENT}"
JSON_DIR = Path("builds")
README_PATH = Path("README.md")


def fetch_release_cfg() -> dict:
    try:
        with urllib.request.urlopen(RELEASE_CFG_URL, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return {"branch": "cb", "download_url": "https://projectelixiros.com/download", "android_version": "17"}


def classify(device_name: str, codename: str) -> str:
    u = device_name.upper()
    if codename.lower() == "gsi" or "GENERIC SYSTEM IMAGE" in u:
        return "Generic System Image (GSI)"
    if any(k in u for k in ("XIAOMI", "REDMI", "POCO", "MI ")):
        return "Xiaomi (Redmi / Poco / Mi)"
    if "PIXEL" in u or "GOOGLE" in u:
        return "Google Pixel"
    if "ONEPLUS" in u:
        return "OnePlus"
    if "SAMSUNG" in u or "GALAXY" in u:
        return "Samsung (Exynos)"
    if "NOTHING" in u:
        return "Nothing"
    if "MOTO" in u:
        return "Motorola"
    return "Other Devices"


def build_devices_table(rel: dict) -> str:
    br = rel.get("branch", "cb")
    dl = rel.get("download_url", "https://projectelixiros.com/download")
    b_wiki = f"{RAW_SVG_BASE}/badge_wiki.svg"
    b_chg = f"{RAW_SVG_BASE}/badge_changelog.svg"
    b_dl = f"{RAW_SVG_BASE}/badge_download.svg"

    groups: dict[str, list[tuple[str, str]]] = {}
    for jf in sorted(JSON_DIR.glob("*.json")):
        info = json.loads(jf.read_text(encoding="utf-8"))
        if info.get("is_active") is False:
            continue
        code = str(info.get("device") or jf.stem).strip()
        name = str(info.get("device_name") or code).strip()
        groups.setdefault(classify(name, code), []).append((name, code))

    out: list[str] = []
    for grp, items in groups.items():
        out.append(f"#### {grp}\n")
        out.append("| Device | Codename | Quick Links |")
        out.append("| :--- | :--- | :--- |")
        for name, code in sorted(items):
            w_url = f"https://github.com/ProjectElixir-Devices/Wiki/blob/{br}/{code}.md"
            c_url = f"https://github.com/ProjectElixir-Devices/Changelogs/blob/{br}/{code}.md"
            badges = (
                f'<a href="{w_url}"><img src="{b_wiki}" alt="Wiki" height="24" /></a> '
                f'<a href="{c_url}"><img src="{b_chg}" alt="Changelog" height="24" /></a> '
                f'<a href="{dl}"><img src="{b_dl}" alt="Download" height="24" /></a>'
            )
            out.append(f"| **{name}** | `{code}` | {badges} |")
        out.append("")
    return "\n".join(out).strip()


def main() -> None:
    if not README_PATH.exists():
        print("README.md not found; skipping.")
        return
    rel = fetch_release_cfg()
    readme = README_PATH.read_text(encoding="utf-8")
    table_md = build_devices_table(rel)
    new_readme = re.sub(RE_PATTERN, f"{START_COMMENT}\n\n{table_md}\n\n{END_COMMENT}", readme)
    if new_readme != readme:
        README_PATH.write_text(new_readme, encoding="utf-8")
        print("Updated README.md successfully.")
    else:
        print("Nothing to change in README.md.")


if __name__ == "__main__":
    main()
