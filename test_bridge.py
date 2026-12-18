import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bridge


class Launcher(unittest.TestCase):
    def test_links(self):
        for kind in ("track", "album"):
            link = "https://open.spotify.com/" + kind + "/" + "A" * 22
            self.assertTrue(bridge.LINK.fullmatch(link))
            for bad in (link + "\n", link[:-1], link.replace(kind, "episode"),
                        link.replace("spotify.com", "example.com"), link + "?x=1"):
                self.assertFalse(bridge.LINK.fullmatch(bad))

    def test_identity(self):
        for name in ("SpotBye", "io.example.spotbye", "SpotiFLAC-Next"):
            self.assertTrue(bridge.is_spotbye(name))
        for name in ("Spotify", None, "SpotBye Editor"):
            self.assertFalse(bridge.is_spotbye(name))

    @unittest.skipIf(os.name == "nt", "Linux app discovery")
    def test_appimage_update(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"HOME": tmp, "PATH": "",
                "XDG_DATA_HOME": tmp, "SPOTIFLAC_APP": ""}), patch.object(bridge.shutil, "which", return_value=None):
            apps = Path(tmp) / "Applications"
            apps.mkdir()
            for name in ("SpotiFLAC-Next.AppImage", "SpotBye-3.1.0.AppImage"):
                app = apps / name
                app.touch(mode=0o755)
                self.assertEqual(bridge.executable(), str(app))
                app.unlink()

    def test_routes(self):
        url = "https://open.spotify.com/album/" + "a" * 22
        for platform, env, adapter in [
            ("win32", {}, "subprocess.run"), ("darwin", {}, "run"),
            ("linux", {"NIRI_SOCKET": "socket"}, "open_niri"),
            ("linux", {"DISPLAY": ":0"}, "open_x11"),
            ("linux", {"SPOTIFLAC_HANDLER": "handler"}, "subprocess.Popen")
        ]:
            with patch.dict(os.environ, env, clear=True), patch.object(bridge.sys, "platform", platform), \
                    patch("bridge.subprocess.run") as launch, patch("bridge." + adapter) as call:
                launch.return_value.returncode = 0
                bridge.open_link(url)
                self.assertIn(url, str(call.call_args))


if __name__ == "__main__":
    unittest.main()
