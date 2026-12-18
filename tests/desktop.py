"""Check the exact Marketplace entry point against a desktop DOM fixture."""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

manifest = json.loads(Path("manifest.json").read_text())
for key in ("main", "readme", "preview"):
    assert Path(manifest[key]).is_file()
track = "4cOdK2wGLETKBW3PvgPWqT"
album = "4aawyAB9vmqN3uQ7FjRGTy"
base = "https://open.spotify.com/"
origin = "https://xpui.app.spotify.com"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("TEST_CHROME") or None)
    page = browser.new_page()
    page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=origin)
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route(origin + "/**", lambda route: route.fulfill(
        content_type="text/html", body=f"""
        <main><div data-testid="action-bar-row"></div>
        <div data-testid="tracklist-row" draggable="true"><a href="/track/{track}">Song</a><div></div></div>
        <div data-testid="tracklist-row"><a href="/episode/{track}">Episode</a><div></div></div>
        <div class="main-nowPlayingWidget-nowPlaying"></div>
        <div class="main-card-card"><a href="/album/{album}">Album</a></div>
        <textarea style="margin:100px;height:80px;width:550px"></textarea></main>"""))
    page.goto(origin + "/")
    page.on("request", lambda r: requests.append(r.url))
    page.evaluate("""([track,album]) => {
      window.Spicetify = {
        Platform:{History:{location:{pathname:'/album/'+album},listen(fn){window.navigate=fn}}},
        Player:{data:{item:{uri:'spotify:track:'+track}},addEventListener(){}},
        ContextMenu:{Item:class{constructor(l,send,can){window.send=send;window.can=can}register(){}}},
        showNotification:console.log
      };
      document.querySelector('textarea').ondrop=e=>window.uri=e.dataTransfer.getData('text/uri-list');
    }""", [track, album])
    for _ in range(2):
        page.add_script_tag(path=manifest["main"])
    page.wait_for_selector(".sfn-row")
    assert page.locator(".sfn-row").count() == 1
    for cls, path in [("row", "track/" + track), ("page", "album/" + album),
                      ("player", "track/" + track), ("card", "album/" + album)]:
        button = page.locator(".sfn-" + cls)
        button.click()
        page.wait_for_function("async url => (await navigator.clipboard.readText()) === url", arg=base + path)
        field = page.locator("textarea")
        field.fill("")
        button.drag_to(field)
        assert field.input_value() == page.evaluate("window.uri") == base + path
        print("Clipboard and drag OK", cls, path)
    page.evaluate("""id => {
      Spicetify.Platform.ClipboardAPI={copy: u => window.copied=u};
      document.querySelector('[data-testid=tracklist-row] a').href='/track/'+id;
      Spicetify.Platform.History.location.pathname='/collection/tracks';
      navigate();
    }""", album)
    page.locator(".sfn-row").click()
    assert page.evaluate("window.copied") == base + "track/" + album
    page.wait_for_selector(".sfn-page", state="detached")
    assert page.evaluate("id=>can(['spotify:album:'+id])", album)
    assert not page.evaluate("id=>can(['spotify:episode:'+id])", track)
    page.evaluate("id=>send(['spotify:album:'+id])", album)
    assert page.evaluate("window.copied") == base + "album/" + album
    # Spotify can expose a clipboard adapter that rejects an operation.
    # A user-initiated activation must still work via Chromium's clipboard.
    page.evaluate("""() => {
      Spicetify.Platform.ClipboardAPI.copy = async () => { throw Error('unavailable') };
      window.rowClicks = 0;
      document.querySelector('[data-testid=tracklist-row]').onclick = () => window.rowClicks++;
    }""")
    page.locator(".sfn-row").focus()
    page.keyboard.press("Enter")
    page.wait_for_function("async url => (await navigator.clipboard.readText()) === url", arg=base + "track/" + album)
    assert page.evaluate("window.rowClicks") == 0
    # React-backed album rows can lack a title anchor altogether.
    page.evaluate("""id => {
      const row = document.querySelector('[data-testid=tracklist-row]');
      row.querySelector('a').remove();
      row.__reactFiber$test = {memoizedProps: {track: {uri: 'spotify:track:' + id}}};
    }""", track)
    page.locator(".sfn-row").click()
    page.wait_for_function("async url => (await navigator.clipboard.readText()) === url", arg=base + "track/" + track)
    print("Keyboard, clipboard fallback and React row OK")
    assert not errors, errors
    assert not requests, requests
    browser.close()
