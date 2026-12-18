"""Browser -> production bridge -> native test receiver, on disposable CI runners only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

if os.getenv("CI") != "true":
    sys.exit("Only run in a disposable desktop session.")
root = Path.cwd()
results = root / "received.txt"
results.write_text("")
env = dict(os.environ, SFN_RESULTS=str(results))
receiver = None
if sys.platform == "win32":
    env["SPOTIFLAC_APP"] = str(root / "SpotBye.exe")
elif sys.platform == "darwin":
    # Hosted macOS runners cannot grant Accessibility. Use the supported
    # native URL receiver mode and separately compile the keyboard adapter.
    handler = root / "handler.sh"
    handler.write_text('#!/bin/sh\necho "$1" >> "$SFN_RESULTS"\n')
    handler.chmod(0o700)
    env["SPOTIFLAC_HANDLER"] = str(handler)
else:
    env.pop("NIRI_SOCKET", None)
    env.pop("WAYLAND_DISPLAY", None)
    receiver = subprocess.Popen([sys.executable, "tests/linux.py"], env=env)

binary = root / "dist" / ("SpotiFLAC-Bridge.exe" if sys.platform == "win32" else "SpotiFLAC-Bridge")
command = [str(binary)] if os.getenv("TEST_PACKAGED") else [sys.executable, "bridge.py"]
print("Testing", command)
service = subprocess.Popen(command, env=env)
try:
    for _ in range(150):
        if service.poll() is not None:
            raise RuntimeError("bridge stopped")
        try:
            with urlopen("http://127.0.0.1:47291/health", timeout=1) as r:
                assert json.load(r)["ok"]
                break
        except OSError:
            time.sleep(.1)
    else:
        raise TimeoutError("bridge unavailable")
    manifest = json.loads(Path("manifest.json").read_text())
    assert Path(manifest["preview"]).is_file() and Path(manifest["readme"]).is_file()
    track = "4cOdK2wGLETKBW3PvgPWqT"
    album = "4aawyAB9vmqN3uQ7FjRGTy"
    base = "https://open.spotify.com/"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("TEST_CHROME") or None)
        page = browser.new_page()
        # Model the desktop client allowing local links, scoped to this disposable page.
        page.context.grant_permissions(["local-network-access"], origin="https://xpui.app.spotify.com")
        page.on("console", lambda msg: print(msg.text))
        page.on("pageerror", lambda err: print(err))
        page.route("https://xpui.app.spotify.com/**", lambda route: route.fulfill(
            content_type="text/html", body=f"""
            <main><div data-testid="action-bar-row"></div>
            <div data-testid="tracklist-row"><a href="/track/{track}">Song</a><div></div></div>
            <div class="main-nowPlayingWidget-nowPlaying"></div></main>"""))
        page.goto("https://xpui.app.spotify.com/")
        page.evaluate("""([track,album]) => {
          window.Spicetify = {
            Platform:{History:{location:{pathname:'/album/'+album},listen(){}},
              ClipboardAPI:{copy: url=>window.copied=url}},
            Player:{data:{item:{uri:'spotify:track:'+track}},addEventListener(){}},
            showNotification:console.log
          }
        }""", [track, album])
        for _ in range(2):
            page.add_script_tag(path=manifest["main"])
        page.locator(".sfn-player").click(modifiers=["Shift"])
        assert page.evaluate("window.copied") == base + "track/" + track
        expected = []
        for selector, path in [(".sfn-row", "track/" + track), (".sfn-page", "album/" + album)]:
            with page.expect_response(lambda r: r.url.endswith("/open") and r.request.method == "POST") as response:
                page.locator(selector).click()
            assert response.value.ok, response.value.text()
            expected.append(base + path)
            for _ in range(50):
                if results.read_text().splitlines() == expected:
                    break
                time.sleep(.1)
            assert results.read_text().splitlines() == expected, results.read_text()
            print("Received", expected[-1])
        browser.close()
finally:
    service.terminate()
    service.wait()
    if receiver:
        receiver.terminate()
        receiver.wait()
