"""Проверка обновлений через GitHub Releases.

Запрос лёгкий: один GET к api.github.com, без токена и без отправки чего-либо,
кроме версии приложения в User-Agent. Если сети нет — просто возвращаем None,
приложение продолжает работать.
"""

import json
import logging
import re
import shutil
import subprocess
from dataclasses import dataclass

from . import __version__

log = logging.getLogger(__name__)

REPO = "arsinema/ledambilight"
LATEST_API = f"https://api.github.com/repos/{REPO}/releases/latest"
FALLBACK_URL = f"https://github.com/{REPO}/releases/latest"
TIMEOUT = 6.0

# urllib.request и WinHTTP тянут в процесс ssl/http.client или native DLL.
# Проверка обновлений — один HTTPS GET; запускаем системный curl.exe и
# разбираем JSON. Сам Python-процесс остаётся легче на ~6-8 МБ.
CURL = shutil.which("curl.exe") or shutil.which("curl")


def _http_get_json(url, timeout=TIMEOUT, user_agent="LEDAmbilight"):
    """HTTPS GET через curl; None при любой сетевой/HTTP-ошибке."""
    if not CURL:
        return None
    command = [
        CURL, "-sS", "-L", "--max-time", str(max(1, int(timeout))),
        "-H", "Accept: application/vnd.github+json",
        "-H", f"User-Agent: {user_agent}",
        url,
    ]
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        result = subprocess.run(
            command, capture_output=True, timeout=timeout + 2,
            creationflags=flags, check=False,
        )
        if result.returncode != 0 or not result.stdout:
            return None
        return json.loads(result.stdout.decode("utf-8", errors="replace"))
    except Exception as exc:
        log.info("Проверка обновлений не удалась: %s", exc)
        return None


@dataclass(frozen=True)
class ReleaseAsset:
    name: str
    url: str
    size: int = 0
    sha256: str = ""


@dataclass(frozen=True)
class UpdateInfo:
    current: str
    latest: str
    available: bool
    url: str
    notes: str = ""
    assets: tuple = ()


def version_tuple(value):
    """'v1.2.3-beta' -> (1, 2, 3, 0, 0, 'beta').

    Стабильная версия считается новее того же номера с суффиксом:
    (1,4,0,0,1) > (1,4,0,0,0,'beta'). Тег без ведущей версии
    ('nightly-2026') не притворяется версией 2026.0.0.
    """
    text = str(value or "").strip()
    match = re.match(r"^v?(\d+(?:\.\d+){0,3})(?:-([0-9A-Za-z.-]+))?", text)
    if not match:
        return (0, 0, 0, 0, 0, "")
    numbers = [int(part) for part in match.group(1).split(".")]
    while len(numbers) < 4:
        numbers.append(0)
    suffix = (match.group(2) or "").lower()
    return tuple(numbers) + ((1, "") if not suffix else (0, suffix))


def is_newer(latest, current):
    """Сравнение версий по числам, а не по строкам ('1.10' > '1.9')."""
    return version_tuple(latest) > version_tuple(current)


def check_for_update(current=None, timeout=TIMEOUT):
    """Возвращает UpdateInfo или None, если проверить не удалось."""
    current = current or __version__
    payload = _http_get_json(
        LATEST_API, timeout=timeout, user_agent=f"LEDAmbilight/{current}"
    )
    if not isinstance(payload, dict):
        return None

    tag = str(payload.get("tag_name") or "").strip()
    latest = tag[1:] if tag[:1].lower() == "v" else tag
    if not latest:
        log.warning("GitHub не вернул tag_name в последнем релизе")
        return None

    assets = []
    for item in payload.get("assets") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        url = str(item.get("browser_download_url") or "").strip()
        if not name or not url:
            continue
        digest = str(item.get("digest") or "")
        sha256 = digest.split(":", 1)[1].lower() if digest.lower().startswith("sha256:") else ""
        try:
            size = int(item.get("size") or 0)
        except (TypeError, ValueError):
            size = 0
        assets.append(ReleaseAsset(name=name, url=url, size=size, sha256=sha256))

    return UpdateInfo(
        current=current,
        latest=latest,
        available=is_newer(latest, current),
        url=payload.get("html_url") or FALLBACK_URL,
        notes=payload.get("body") or "",
        assets=tuple(assets),
    )
