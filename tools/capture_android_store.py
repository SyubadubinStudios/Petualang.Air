"""Capture Google Play screenshots from the debug build running on a USB-connected Android device.

    python tools/capture_android_store.py docs/play-store/graphics/screenshots/phone --density 420
    python tools/capture_android_store.py docs/play-store/graphics/screenshots/tablet-10 --density 280

The script stages a mid-campaign QA save (every biome unlocked, so the shots show all six waters),
forces a 1920x1080 framebuffer (Play wants 16:9) at the given density (420 gives the phone layout,
280 a 10" tablet layout), drives the real game over the WebView DevTools socket, and saves
`adb screencap` PNGs: real pixels from the device, never mockups. Display size, density and the
app's previous save and the screen timeout are restored afterwards. Needs the debug APK installed (WebView debugging is on
only in debuggable builds) and Python's websocket-client.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import websocket

PACKAGE = "studio.syubadubin.petualangair.debug"
SAVE = "files/PetualangAir/save.json"
ADB = str(Path(os.environ.get("ANDROID_HOME") or Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk") / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb"))
if not Path(ADB).exists():
    ADB = "adb"

QA_SAVE = {
    "Koin": 865, "Level": 4, "Ketahanan": 92, "Bioma": 0, "Version": 2, "Stamina": 84, "Unlocked": 5, "Reputation": 46,
    "Inventory": {"Fish": 4, "Trash": 3, "Pearl": 2, "coconut": 2, "coffee": 1},
    "Counters": {"SungaiGunung:Coin": 6, "SungaiGunung:Trash": 6, "HutanGambut:Fish": 5, "HutanGambut:Artifact": 1,
                 "DanauVulkanik:Artifact": 2, "DanauVulkanik:Trash": 5, "KotaKanal:Trash": 12, "KotaKanal:Artifact": 1,
                 "LautKarang:Pearl": 5, "LautKarang:Trash": 4},
    "Completed": ["river-route", "river-clean", "swamp-fish", "swamp-memory", "lake-memory", "city-clean", "reef-pearl"],
    "Equipment": ["net", "lamp", "compass"], "Journal": [0, 1, 2], "Batik": False, "Muted": True, "Volume": 0.35,
    "Quality": "high", "FieldOfView": 58, "Exposure": 1.1, "MusicVolume": 0.65, "EffectsVolume": 0.8,
    "CameraSensitivity": 1, "ReducedMotion": False, "InvertY": False, "ShowHud": True,
}

# (file name, biome index, camera offset from the raft, orbit target height). None = title screen.
SCENES = [
    ("01-menu-utama", None, None, None),
    ("02-sungai-pegunungan", 0, (-4.6, 2.7, -6.2), 1.1),
    ("03-hutan-gambut", 1, (5.2, 2.6, -5.6), 1.1),
    ("04-danau-vulkanik", 2, (-5.4, 3.0, -5.6), 1.2),
    ("05-kota-kanal", 3, (5.0, 2.9, -6.0), 1.2),
    ("06-laut-karang", 4, (-5.2, 2.6, -5.8), 1.1),
    ("07-samudra-lepas", 5, (5.6, 3.1, -5.8), 1.2),
    ("08-pasar-dan-bengkel", "market", None, None),
]


def adb(*args, check=True, **kwargs):
    result = subprocess.run([ADB, *args], capture_output=True, **kwargs)
    if check and result.returncode != 0:
        raise RuntimeError(f"adb {' '.join(args)}: {result.stderr.decode(errors='replace')}")
    return result


def shell(command):
    return adb("shell", command).stdout.decode(errors="replace").strip()


class Page:
    def __init__(self):
        sockets = shell("cat /proc/net/unix")
        names = sorted(set(re.findall(r"@(webview_devtools_remote_\d+)", sockets)))
        if not names:
            raise RuntimeError("No debuggable WebView found; is the debug build running?")
        adb("forward", "tcp:9333", f"localabstract:{names[-1]}")
        pages = [p for p in json.load(urllib.request.urlopen("http://127.0.0.1:9333/json")) if p["type"] == "page"]
        self.ws = websocket.create_connection(pages[0]["webSocketDebuggerUrl"], timeout=60, suppress_origin=True)
        self.seq = 0

    def ev(self, expression):
        self.seq += 1
        self.ws.send(json.dumps({"id": self.seq, "method": "Runtime.evaluate",
                                 "params": {"expression": expression, "awaitPromise": True, "returnByValue": True, "userGesture": True}}))
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == self.seq:
                result = message.get("result", {})
                if "exceptionDetails" in result:
                    raise RuntimeError(result["exceptionDetails"])
                return result.get("result", {}).get("value")

    def wait(self, expression, timeout=60):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.ev(expression):
                    return
            except (RuntimeError, OSError):
                pass
            time.sleep(0.5)
        raise TimeoutError(expression)


def screencap(path: Path):
    data = adb("exec-out", "screencap", "-p").stdout
    path.write_bytes(data)
    from PIL import Image
    with Image.open(path) as image:
        size = image.size
    if size != (1920, 1080):
        raise RuntimeError(f"{path.name}: expected 1920x1080, got {size}")
    print(f"Captured {path.name} {size[0]}x{size[1]}", flush=True)


def capture(out: Path, density: int):
    page = Page()
    page.wait("!!document.querySelector('.title-primary') && !!window.PetualangEngine?.scene")
    time.sleep(4)
    for name, scene, offset, height in SCENES:
        if scene is None:
            screencap(out / f"{name}.png")
            page.ev("document.querySelector('.title-primary').click()")
            page.wait("!document.querySelector('.main-menu')")
            time.sleep(1)
            continue
        if scene == "market":
            # Dock first so the market is open for trading, as a player would see it.
            page.ev("document.querySelectorAll('.btn-biome')[0].click()")
            time.sleep(5)  # let the "Memasuki ..." toast clear
            page.ev("PetualangEngine.returnToDock()")
            time.sleep(1)
            page.ev("[...document.querySelectorAll('.controls-hint button')][0].click()")
            page.wait("!!document.querySelector('.market-summary')")
            time.sleep(1.5)
            screencap(out / f"{name}.png")
            page.ev("document.querySelector('.close-button').click()")
            continue
        page.ev(f"document.querySelectorAll('.btn-biome')[{scene}].click()")
        page.wait(f"document.querySelectorAll('.btn-biome')[{scene}].classList.contains('active')")
        time.sleep(2.5)
        # Paddle forward for a moment so the scene is mid-voyage, then frame the raft from a 3/4 view.
        page.ev("PetualangEngine.returnToDock()")
        page.ev("(() => { const e = PetualangEngine; for (let i = 0; i < 90; i++) e.simulate(1/60, {forward: 1, turn: .15, boost: false, cameraX: 0, cameraY: 0}); })()")
        page.ev(f"(() => {{ const e = PetualangEngine, r = e.raftState;"
                f" e.controls.target.set(r.x, {height}, r.z);"
                f" e.camera.position.set(r.x + ({offset[0]}), {offset[1]}, r.z + ({offset[2]})); e.controls.update(); }})()")
        time.sleep(2.5)
        screencap(out / f"{name}.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--density", type=int, default=420)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    backup = adb("exec-out", "run-as", PACKAGE, "cat", SAVE, check=False)
    had_save = backup.returncode == 0 and backup.stdout.startswith(b"{")
    staging = Path(os.environ.get("TEMP", "/tmp")) / "petualang-store-save.json"
    staging.write_text(json.dumps(QA_SAVE), encoding="utf-8")
    adb("shell", "am", "force-stop", PACKAGE)
    adb("push", str(staging), "/data/local/tmp/petualang-store-save.json")
    shell(f"run-as {PACKAGE} sh -c 'mkdir -p files/PetualangAir && cp /data/local/tmp/petualang-store-save.json {SAVE}'")
    timeout = shell("settings get system screen_off_timeout")
    try:
        shell("wm size 1080x1920")
        shell(f"wm density {args.density}")
        shell("settings put system screen_off_timeout 600000")
        shell("input keyevent KEYCODE_WAKEUP")
        adb("shell", "monkey", "-p", PACKAGE, "-c", "android.intent.category.LAUNCHER", "1")
        time.sleep(3)
        capture(args.out, args.density)
    finally:
        adb("shell", "am", "force-stop", PACKAGE)
        shell("wm size reset")
        shell("wm density reset")
        if timeout.isdigit():
            shell(f"settings put system screen_off_timeout {timeout}")
        if had_save:
            restore = Path(os.environ.get("TEMP", "/tmp")) / "petualang-restore-save.json"
            restore.write_bytes(backup.stdout)
            adb("push", str(restore), "/data/local/tmp/petualang-store-save.json")
            shell(f"run-as {PACKAGE} cp /data/local/tmp/petualang-store-save.json {SAVE}")
        shell("rm -f /data/local/tmp/petualang-store-save.json")


if __name__ == "__main__":
    sys.exit(main())
