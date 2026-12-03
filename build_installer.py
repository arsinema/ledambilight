"""Сборка Windows-установщика через Inno Setup.

Требуется ISCC.exe (Inno Setup 6). Скрипт ищет его в стандартных местах,
включая per-user установку в %LOCALAPPDATA%\\Programs\\InnoSetup6.

    python build_installer.py
    python build_installer.py --source H:\\ledapp_final\\release_160\\dist\\LEDAmbilight

Перед сборкой должен быть готов onedir-дистрибутив:

    python build_exe.py --portable
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from ledapp import __version__ as APP_VERSION  # noqa: E402

ISS = ROOT / "installer" / "LEDAmbilight.iss"
DEFAULT_SOURCE = ROOT / "dist" / "LEDAmbilight"


def find_iscc():
    candidates = [
        os.environ.get("INNO_SETUP_ISCC"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\InnoSetup6\ISCC.exe"),
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup\ISCC.exe",
    ]
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    return None


def main():
    parser = argparse.ArgumentParser(description="Собрать установщик LED Ambilight")
    parser.add_argument(
        "--source",
        default=str(DEFAULT_SOURCE),
        help="папка onedir-сборки (по умолчанию dist\\LEDAmbilight)",
    )
    args = parser.parse_args()
    iscc = find_iscc()
    if iscc is None:
        print("ISCC.exe не найден. Установи Inno Setup 6:")
        print("  winget install JRSoftware.InnoSetup --scope user")
        return 1
    if not ISS.is_file():
        print(f"Нет файла сценария: {ISS}")
        return 1
    source = Path(args.source).resolve()
    portable = source / "LEDAmbilight.exe"
    if not portable.is_file():
        print(f"Нет {portable}. Сначала: python build_exe.py --portable")
        return 1
    print(f"ISCC: {iscc}")
    print(f"Источник: {source}")
    print(f"Версия: {APP_VERSION}")
    result = subprocess.run(
        [iscc, f"/DMySourceDir={source}", f"/DMyAppVersion={APP_VERSION}", str(ISS)],
        cwd=str(ROOT),
    )
    if result.returncode != 0:
        return result.returncode
    # Ищем именно установщик этой версии: sorted(...)[-1] при 2.0.9/2.0.10
    # выбирал старый файл из неудаляемого dist\installer.
    setup = ROOT / "dist" / "installer" / f"LEDAmbilight-{APP_VERSION}-setup.exe"
    if not setup.is_file():
        print(f"Установщик не создан: {setup}")
        return 1
    print(f"Готово: {setup} ({setup.stat().st_size / (1024 * 1024):.1f} МБ)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
