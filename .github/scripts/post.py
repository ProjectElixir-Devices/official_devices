#!/usr/bin/env python3
"""Hardened Project Elixir Rom Poster Bot (Python Stdlib Only — Zero Third-Party Packages)."""
import datetime, html, json, os, re, time, urllib.request
from pathlib import Path

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()
STICKER_ID = os.getenv("STICKER_ID", "").strip()
BANNER_URL = os.getenv("BANNER_URL_U", "").strip()
NOTES = os.getenv("NOTES", "").strip()
DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"

JSON_DIR = Path("builds")
IDS_FILE = Path(".github/scripts/file_ids.txt")


def tg_api(method: str, payload: dict) -> dict:
    if DRY_RUN:
        print(f"[DRY_RUN] {method}: chat_id={payload.get('chat_id')}")
        return {"ok": True}
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{BOT_TOKEN}/{method}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_elixir_version(info: dict) -> str:
    ev = str(info.get("elixir_version") or "").strip()
    if ev:
        return ev
    m = re.search(r"^ProjectElixir_([0-9]{1,2}\.[0-9]+)_.+(?:zip|img|xz)$", str(info.get("filename") or ""))
    return m.group(1) if m else "7.0"


def load_valid_builds() -> list[dict]:
    builds = []
    for jf in sorted(JSON_DIR.glob("*.json")):
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not str(data.get("id") or "").strip() or not str(data.get("url") or "").strip():
            continue
        builds.append(data)
    return builds


def build_caption(info: dict) -> str:
    android_ver = html.escape(str(info.get("version") or "17"))
    elixir_ver = html.escape(get_elixir_version(info))
    device_name = html.escape(str(info.get("device_name") or info.get("device") or ""))
    codename = html.escape(str(info.get("device") or ""))
    maintainer = html.escape(str(info.get("tg_username") or "TeamElixir").lstrip("@"))
    md5 = html.escape(str(info.get("filehash") or ""))
    dt = datetime.datetime.fromtimestamp(int(info.get("datetime") or 0), tz=datetime.timezone.utc)
    dt_str = dt.strftime("%Y-%m-%d %H:%M:%S UTC")

    lines = [
        f"<b>Project Elixir OFFICIAL - Android {android_ver} Update</b>\n",
        f"<b>Device:</b> <code>{device_name} ({codename})</code>",
        f"<b>Maintainer:</b> <a href='https://t.me/{maintainer}'>{maintainer}</a>",
        f"<b>Rom Version:</b> <code>{elixir_ver}</code>",
        f"<b>Build Date:</b> <code>{dt_str}</code>\n",
        "<b>Source Changelogs:</b> <a href='https://projectelixiros.com/changelog'>Here</a>",
        f"<b>Device Changelogs:</b> <a href='https://github.com/ProjectElixir-Devices/Changelogs/blob/cb/{codename}.md'>Here</a>\n",
        f"<b>Installation Guide:</b> <a href='https://github.com/ProjectElixir-Devices/Wiki/blob/cb/{codename}.md'>Here</a>",
        "<b>Screenshots:</b> <a href='https://projectelixiros.com/gallery'>Here</a>",
        f"<b>MD5:</b> <code>{md5}</code>",
    ]
    if NOTES:
        lines.append("\n<b>Notes:</b>")
        for nline in NOTES.splitlines():
            if nline.strip():
                lines.append(f"<b>•</b> <code>{html.escape(nline.strip())}</code>")
    lines.append(
        "\n<b>Do consider donating if you want to appreciate our work</b>\n"
        "<b>UPI:</b> <code>dwarmachine24@oksbi</code>\n"
        "<b>PayPal:</b> https://www.paypal.me/uglykid24\n"
        "<b>Patreon:</b> https://www.patreon.com/join/uglykid24\n"
        "<b>BMC:</b> https://www.buymeacoffee.com/uglykid"
    )
    return "\n".join(lines)


def build_keyboard(info: dict) -> dict:
    xda = str(info.get("xda_thread") or "").strip()
    row = [
        {"text": "Channel", "url": "https://t.me/Elixir_Updates"},
        {"text": "Support", "url": "https://t.me/Elixir_Discussion"},
        {"text": "Download", "url": "https://projectelixiros.com/download"},
    ]
    if xda.startswith("https://"):
        row.insert(1, {"text": "XDA", "url": xda})
    return {"inline_keyboard": [row]}


def main() -> None:
    builds = load_valid_builds()
    if not builds:
        print("No publishable builds found (all entries are placeholders). Nothing to post.")
        return

    old_ids = set(IDS_FILE.read_text(encoding="utf-8").splitlines()) if IDS_FILE.exists() else set()
    new_builds = [b for b in builds if str(b["id"]).strip() not in old_ids]
    if not new_builds:
        print("All publishable builds already posted. Nothing to do.")
        return

    if not DRY_RUN and (not BOT_TOKEN or not CHAT_ID):
        raise RuntimeError("Missing BOT_TOKEN or CHAT_ID secret")

    desc_lines = ["Data for following device(s) were changed:"]
    for info in new_builds:
        if STICKER_ID:
            tg_api("sendSticker", {"chat_id": CHAT_ID, "sticker": STICKER_ID})
        caption = build_caption(info)
        kb = build_keyboard(info)
        if BANNER_URL:
            tg_api("sendPhoto", {"chat_id": CHAT_ID, "photo": BANNER_URL, "caption": caption, "parse_mode": "HTML", "reply_markup": kb})
        else:
            tg_api("sendMessage", {"chat_id": CHAT_ID, "text": caption, "parse_mode": "HTML", "reply_markup": kb, "disable_web_page_preview": True})
        desc_lines.append(f"- {info.get('device_name', '')} ({info.get('device', '')})")
        time.sleep(2)

    if not DRY_RUN:
        all_ids = sorted(old_ids | {str(b["id"]).strip() for b in builds})
        IDS_FILE.write_text("\n".join(i for i in all_ids if i) + "\n", encoding="utf-8")
        Path("commit_mesg.txt").write_text("Elixir: Update new IDs and push OTA [BOT]\n\n" + "\n".join(desc_lines) + "\n", encoding="utf-8")
    print(f"Posted {len(new_builds)} update(s) cleanly.")


if __name__ == "__main__":
    main()
