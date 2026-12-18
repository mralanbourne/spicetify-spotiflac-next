#!/usr/bin/env python3
"""Spicetify -> SpotiFLAC Next (SpotBye) desktop bridge."""
import configparser
from pathlib import Path
import shlex
import shutil
import sys
import json
import os
import re
import struct
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOCK = threading.Lock()
LINK = re.compile(r"https://open\.spotify\.com/(track|album)/[a-zA-Z0-9]{22}")


def is_spotbye(app_id):
    # Match the final component of reverse-DNS desktop IDs as well.
    name = (app_id or "").rsplit(".", 1)[-1].lower()
    return re.sub(r"[-_ ]", "", name) in {"spotbye", "spotiflacnext"}


def executable():
    # Resolve at launch time. Never execute a shell command from a desktop file.
    if custom := os.getenv("SPOTIFLAC_APP"):
        return custom
    home = Path.home()
    local = Path(os.getenv("XDG_DATA_HOME") or home / ".local/share")
    roots = [local, Path("/usr/local/share"), Path("/usr/share")]
    for root in roots:
        for entry in sorted((root / "applications").glob("*.desktop")):
            if not is_spotbye(entry.stem):
                continue
            cfg = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                cfg.read(entry, encoding="utf-8")
                cmd = shlex.split(cfg["Desktop Entry"]["Exec"])[0]
                path = shutil.which(cmd)
                if path and re.fullmatch(r"(spotbye|spotiflac[-_ ]?next)(?:[-_ ]v?\d[\w.+-]*)?(?:\.appimage)?",
                                         Path(path).name, re.I):
                    return path
            except (OSError, configparser.Error, KeyError, ValueError, IndexError):
                continue
    for cmd in ("spotbye", "spotiflac-next"):
        if path := shutil.which(cmd):
            return path
    apps = home / "Applications"
    candidates = [p for p in apps.glob("*") if p.is_file() and os.access(p, os.X_OK)
                  and re.fullmatch(r"(spotbye|spotiflac[-_ ]?next)(?:[-_ ]v?\d[\w.+-]*)?\.appimage", p.name, re.I)]
    if candidates:
        return str(max(candidates, key=lambda p: p.stat().st_mtime_ns))
    raise RuntimeError("SpotiFLAC Next nicht gefunden. Bitte die App starten und erneut klicken.")


def niri(*args):
    return json.loads(subprocess.check_output(["niri", "msg", "-j", *args], timeout=2))


def window():
    return next((w for w in niri("windows") if is_spotbye(w.get("app_id"))), None)


def check_focus(target):
    win = niri("focused-window") or {}
    if win.get("id") != target or not is_spotbye(win.get("app_id")):
        raise RuntimeError("SpotiFLAC Next hat den Fokus verloren.")


def select_search(target):
    # wlrctl here supports text but rejects Ctrl combinations. Use a short-lived
    # Linux keyboard for Ctrl+L and Ctrl+A. No pointer or clipboard changes.
    import fcntl
    with open("/dev/uinput", "wb", buffering=0) as device:
        fcntl.ioctl(device, 0x40045564, 1)  # UI_SET_EVBIT, EV_KEY
        for key in range(1, 111):  # keyboard capabilities for libinput
            fcntl.ioctl(device, 0x40045565, key)
        device.write(struct.pack("80sHHHHI", b"SpotiFLAC Launcher", 3, 1, 1, 1, 0) + bytes(1024))
        fcntl.ioctl(device, 0x5501)  # UI_DEV_CREATE
        time.sleep(.30)
        for key in (38, 30):
            check_focus(target)
            for code, state in ((29, 1), (key, 1), (key, 0), (29, 0)):
                device.write(struct.pack("llHHi", 0, 0, 1, code, state) + bytes(24))
                time.sleep(.023)
            time.sleep(.10)


def open_niri(link):
    win = window()
    if not win:
        subprocess.run(["systemd-run", "--user", "--collect", "--quiet", executable()],
                       check=True, timeout=3)
        deadline = time.monotonic() + 14
        while not win and time.monotonic() < deadline:
            time.sleep(.2)
            win = window()
        if not win:
            raise RuntimeError("SpotiFLAC Next konnte nicht gestartet werden.")
        time.sleep(.9)
    target = win["id"]
    subprocess.run(["niri", "msg", "action", "focus-window", "--id", str(target)],
                   check=True, timeout=2)
    select_search(target)
    for text in (link, "\n"):
        check_focus(target)
        subprocess.run(["wlrctl", "keyboard", "type", text], check=True, timeout=3)
        time.sleep(.10)


def run(*args, timeout=5):
    return subprocess.check_output(args, timeout=timeout, text=True).strip()


def open_x11(link):
    def locate():
        try:
            return run("xdotool", "search", "--onlyvisible", "--class",
                       r"^(spotbye|spotiflac[ _-]?next)$").splitlines()[-1]
        except (IndexError, subprocess.CalledProcessError):
            return None

    target = locate()
    if not target:
        subprocess.Popen([executable()], start_new_session=True)
        for _ in range(60):
            time.sleep(.2)
            target = locate()
            if target:
                time.sleep(1)
                break
    if not target:
        raise RuntimeError("SpotiFLAC Next window not found.")
    run("xdotool", "windowactivate", "--sync", target)
    for args in [("key", "ctrl+l"), ("key", "ctrl+a"),
                 ("type", "--delay", "8", link), ("key", "Return")]:
        if run("xdotool", "getactivewindow") != target:
            raise RuntimeError("SpotiFLAC Next lost focus.")
        run("xdotool", *args)
        time.sleep(.15)


WINDOWS = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class Window {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr handle);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr handle, int mode);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr handle);
}
'@
function Find-SpotBye {
    Get-Process | Where-Object {
        $_.ProcessName -match '^(spotbye|spotiflac[ _-]?next)$' -and $_.MainWindowHandle -ne 0
    } | Select-Object -First 1
}
$p = Find-SpotBye
if (!$p) {
    if ($env:SPOTIFLAC_APP) {
        Start-Process -FilePath $env:SPOTIFLAC_APP
    } else {
        $app = Get-StartApps | Where-Object { $_.Name -match '^(spotbye|spotiflac[ _-]?next)$' } | Select-Object -First 1
        if (!$app) { throw 'Set SPOTIFLAC_APP to the executable path.' }
        Start-Process explorer.exe -ArgumentList ("shell:AppsFolder\" + $app.AppID)
    }
    for ($i=0; $i -lt 55 -and !$p; $i++) {
        Start-Sleep -Milliseconds 200
        $p = Find-SpotBye
    }
    if (!$p) { throw 'No window' }
    Start-Sleep -Seconds 1
}
$h = $p.MainWindowHandle
if ([Window]::IsIconic($h)) { [void][Window]::ShowWindowAsync($h, 9) }
[void][Window]::SetForegroundWindow($h)
$target = $env:SFN_LINK -creplace '([A-Z])', '+$1'
foreach ($keys in @('^l','^a','{HOME}','+{END}',$target,'{ENTER}')) {
    Start-Sleep -Milliseconds 200
    if ([Window]::GetForegroundWindow() -ne $h) { throw 'Focus lost' }
    [System.Windows.Forms.SendKeys]::SendWait($keys)
}
"""

MAC = """
on run argv
    set targetURL to item 1 of argv
    set shortcut to item 2 of argv
    repeat 60 times
        tell application "System Events"
            set matches to application processes whose name is in {"SpotBye", "SpotiFLAC Next", "SpotiFLAC-Next"}
            if (count of matches) > 0 then
                set targetApp to item 1 of matches
                if (count of windows of targetApp) > 0 then exit repeat
            end if
        end tell
        delay 0.2
    end repeat
    tell application "System Events"
        set frontmost of targetApp to true
        delay 0.8
        repeat with stepIndex from 1 to 4
            if not (frontmost of targetApp) then error "Focus lost"
            if stepIndex is 1 then
                if shortcut is "ctrl" then
                    keystroke "l" using control down
                else
                    keystroke "l" using command down
                end if
            else if stepIndex is 2 then
                keystroke "a" using command down
            else if stepIndex is 3 then
                keystroke targetURL
            else
                key code 36
            end if
            delay 0.2
        end repeat
    end tell
end run
"""


def open_link(link):
    # A configured native handler receives exactly one validated URL argument.
    if handler := os.getenv("SPOTIFLAC_HANDLER"):
        subprocess.Popen([handler, link], start_new_session=True)
    elif sys.platform == "win32":
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", WINDOWS],
                       env=dict(os.environ, SFN_LINK=link), check=True, timeout=21)
    elif sys.platform == "darwin":
        names = [os.getenv("SPOTIFLAC_APP")] if os.getenv("SPOTIFLAC_APP") else [
            "SpotBye", "SpotiFLAC Next", "SpotiFLAC-Next"]
        for name in names:
            if subprocess.run(["open", "-a", name], timeout=3).returncode == 0:
                break
        else:
            raise RuntimeError("SpotiFLAC Next.app not found.")
        run("osascript", "-e", MAC, link, os.getenv("SPOTIFLAC_MOD", "cmd"), timeout=18)
    elif os.getenv("NIRI_SOCKET"):
        open_niri(link)
    elif os.getenv("DISPLAY") and not os.getenv("WAYLAND_DISPLAY"):
        open_x11(link)
    else:
        raise RuntimeError("Set SPOTIFLAC_HANDLER for this desktop.")


class Handler(BaseHTTPRequestHandler):
    timeout = 4

    def allowed(self):
        return (self.headers.get("Host") == "127.0.0.1:47291" and
                self.headers.get("Origin") in (None, "https://xpui.app.spotify.com",
                                               "https://open.spotify.com", "spotify:app:xpui"))

    def reply(self, status, error=None):
        body = json.dumps({"ok": status == 200, "error": error}).encode()
        self.send_response(status)
        if self.allowed() and self.headers.get("Origin"):
            self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
            self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.reply(200 if self.allowed() else 403)

    def do_GET(self):
        self.reply(200 if self.path == "/health" else 404)

    def do_POST(self):
        if not self.allowed() or self.headers.get_content_type() != "application/json":
            return self.reply(403)
        if self.path != "/open":
            return self.reply(404)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 512:
                raise ValueError
            link = json.loads(self.rfile.read(size))["query"]
            if not LINK.fullmatch(link):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.reply(400, "Ungültiger Spotify-Link.")
        if not LOCK.acquire(False):
            return self.reply(409, "SpotiFLAC Next öffnet noch einen Link.")
        try:
            open_link(link)
        except RuntimeError as err:
            return self.reply(503, str(err))
        except Exception as err:
            self.log_error("%s", err)
            return self.reply(503, "Übergabe an SpotiFLAC Next fehlgeschlagen.")
        finally:
            LOCK.release()
        self.reply(200)


if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 47291), Handler)
    except OSError as err:
        print(f"Cannot start bridge. Is another copy running? {err}", file=sys.stderr)
        sys.exit(1)
    print("SpotiFLAC Next Launcher is ready at http://127.0.0.1:47291/health", flush=True)
    print("Open Spotify and click the waveform. Leave this window open. Ctrl+C stops the bridge.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
