"""Install an APK on a USB-connected test device and approve the "install via USB" prompt.

Some vendor ROMs (Huawei EMUI, Xiaomi MIUI, Oppo/Vivo) show a confirmation dialog for every
`adb install`. This helper watches the screen through uiautomator while the install runs and taps
the confirm button, so repeated test deploys need no hands on the device. Only for development
devices you own; it never touches Play-installed builds.

    python tools/android_deploy.py android/app/build/outputs/apk/debug/app-debug.apk [--launch]
"""
import argparse
import os
import re
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
from pathlib import Path

PACKAGE_ID = "studio.syubadubin.petualangair"
# Confirm buttons on the stock, EMUI, MIUI and ColorOS installers (English and Indonesian).
CONFIRM = re.compile(r"^(install|instal|pasang|continue( installation)?|lanjutkan( (pemasangan|instalasi))?|"
                     r"allow|izinkan|ok|oke|yes|ya|install anyway|tetap (pasang|instal))$", re.IGNORECASE)
INSTALLER_PACKAGES = re.compile(r"packageinstaller|securitycenter|com\.huawei|com\.hihonor|safecenter|permission", re.IGNORECASE)


def adb_path() -> str:
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or str(Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk")
    candidate = Path(sdk) / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb")
    return str(candidate) if candidate.exists() else "adb"


ADB = adb_path()


def adb(*args: str, timeout: float = 60) -> subprocess.CompletedProcess:
    return subprocess.run([ADB, *args], capture_output=True, timeout=timeout)


def screen_nodes():
    result = adb("exec-out", "uiautomator", "dump", "/dev/tty", timeout=20)
    text = result.stdout.decode("utf-8", "replace")
    start, end = text.find("<?xml"), text.rfind("</hierarchy>")
    if start < 0 or end < 0:
        return []
    try:
        return list(ET.fromstring(text[start:end + len("</hierarchy>")]).iter("node"))
    except ET.ParseError:
        return []


def tap_confirm() -> str | None:
    for node in screen_nodes():
        label = (node.get("text") or node.get("content-desc") or "").strip()
        if not label or not CONFIRM.match(label) or not INSTALLER_PACKAGES.search(node.get("package", "")):
            continue
        if node.get("enabled") == "false":
            continue
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", node.get("bounds", "[0,0][0,0]")))
        adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
        return f"{label} ({node.get('package')})"
    return None


def install(apk: Path) -> bool:
    outcome: dict = {}

    def run():
        outcome["result"] = adb("install", "-r", "-d", str(apk), timeout=600)

    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    while worker.is_alive():
        tapped = tap_confirm()
        if tapped:
            print(f"Approved device prompt: {tapped}")
            time.sleep(1.5)
        worker.join(timeout=1)
    result = outcome["result"]
    output = (result.stdout + result.stderr).decode("utf-8", "replace").strip()
    print(output)
    return result.returncode == 0 and "Success" in output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("apk", type=Path)
    parser.add_argument("--launch", action="store_true", help="start the game after installing")
    parser.add_argument("--package", default=None, help="application id to launch (default: read from the APK name)")
    args = parser.parse_args()
    if not args.apk.exists():
        print(f"APK not found: {args.apk}", file=sys.stderr)
        return 2
    devices = [line for line in adb("devices").stdout.decode().splitlines()[1:] if line.strip().endswith("device")]
    if not devices:
        print("No authorized device. Enable USB debugging and accept the RSA prompt on the device.", file=sys.stderr)
        return 2
    adb("shell", "input", "keyevent", "KEYCODE_WAKEUP")
    if not install(args.apk):
        return 1
    if args.launch:
        package = args.package or (PACKAGE_ID + ".debug" if "debug" in args.apk.name else PACKAGE_ID)
        adb("shell", "monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1")
        print(f"Launched {package}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
