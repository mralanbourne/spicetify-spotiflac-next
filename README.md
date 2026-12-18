# SpotiFLAC Next Launcher

Open the exact track or full album from Spotify Desktop in [SpotiFLAC Next](https://github.com/spotbye/SpotiFLAC-Next) (SpotBye). This community extension sends a Spotify URL. It never clicks Download.

## Quick start

In Marketplace choose **Extensions → Newest**, then search for **SpotiFLAC Next Launcher**. Install it and reload Spotify. For one-click opening, get the [desktop helper](https://github.com/mralanbourne/spicetify-spotiflac-next/releases/latest) for your system or run the included Python source.

1. Extract the ZIP. Start **SpotiFLAC-Bridge.exe** on Windows or **SpotiFLAC-Bridge** on macOS and Linux. Keep its terminal open while using Spotify. The helper is unsigned. If your system blocks it, use the Python instructions below.
2. Launch SpotBye, complete its setup and return to Spotify.
3. Click the waveform next to a track. Click the larger waveform on an album page to open the full album. If a browser permission prompt appears, local network access is needed to reach the helper.
4. Check [local bridge status](http://127.0.0.1:47291/health) if the link is copied instead. A running helper reports `"ok": true`.

## Manual installation and copy mode

1. Install **SpotiFLAC Next Launcher** in Spicetify Marketplace. Alternatively place `spotiflac-next.js` in your Spicetify Extensions directory, then run `spicetify config extensions spotiflac-next.js` and `spicetify apply`. Choose one installation method.
2. Click the waveform beside a song, in the player, or in the album toolbar. The context menu works too. **Shift-click** always copies the URL.
3. For direct opening, download this [repository](https://github.com/mralanbourne/spicetify-spotiflac-next/archive/refs/heads/main.zip), extract it and run the local bridge below. Without it, a click copies the URL for pasting into SpotBye. This also happens on a detected handoff failure, replacing your current clipboard.

## Direct opening

Install SpotBye separately, finish setup, and open it once. Run the bridge as your normal desktop user with Python 3.10+ from the extracted directory. No pip dependencies. Leave the terminal open or use your desktop's login items. Marketplace installs only the JavaScript.

| Desktop | Command | Requirements and test status |
| --- | --- | --- |
| Linux, Niri | `python3 bridge.py` | Tested locally with Niri, wlrctl, systemd user services and existing write access to /dev/uinput. Virtual keyboard access is powerful. Avoid running as root or making the device world-writable. |
| Linux, X11 | `python3 bridge.py` | Experimental. Requires xdotool and a window manager supporting window activation. |
| Windows | `py -3 bridge.py` | Experimental. Requires Windows PowerShell, an interactive desktop and a Start menu entry or SPOTIFLAC_APP. Windows may block foreground activation. |
| macOS | `python3 bridge.py` | Experimental. Requires a compatible app bundle, System Events and Accessibility permission for the launcher. Set SPOTIFLAC_MOD=ctrl if the app uses Control+L instead of Command+L. |
| Other desktops, including other Wayland compositors | `python3 bridge.py` | Set SPOTIFLAC_HANDLER to an executable that accepts one Spotify URL. Otherwise use copy mode. |

The [integration tests](https://github.com/mralanbourne/spicetify-spotiflac-next/actions) use simulated Spotify rows in Chromium. Windows and X11 use native test windows. macOS compiles the AppleScript and tests a separate URL receiver. These tests do not include the proprietary SpotBye client. Actual app availability, process names and shortcuts may vary. Direct opening focuses SpotBye and simulates keyboard input. Keep it in the foreground until the URL appears. A successful response means input was sent. The bridge cannot verify the result inside SpotBye.

### Optional Niri autostart

From the repository folder run

```sh
install -Dm755 bridge.py ~/.local/bin/spotiflac-bridge
install -Dm644 spotiflac-bridge.service ~/.config/systemd/user/spotiflac-bridge.service
systemctl --user daemon-reload
systemctl --user enable --now spotiflac-bridge.service
```

Check `http://127.0.0.1:47291/health` for service availability. To stop autostart run `systemctl --user disable --now spotiflac-bridge.service`.

## Updates and troubleshooting

The extension and bridge live outside SpotBye. The launcher resolves the app each time it needs to start it. Linux checks desktop entries, PATH and executable AppImages in ~/Applications. Set SPOTIFLAC_APP to an absolute executable path (app bundle on macOS) to override discovery. Restart the bridge after changing environment variables.

If a future version supports native URL arguments, SPOTIFLAC_HANDLER can point to that executable or a wrapper. It takes precedence on every platform. App updates that change keyboard shortcuts, window identifiers or Spotify markup can still require adjustments. Update the bridge separately by replacing the file and restarting the bridge. After Spotify updates, restore Spicetify according to its [installation guide](https://spicetify.app/docs/getting-started/).

The bridge listens on IPv4 loopback only. It accepts canonical track and album URLs, checks browser origins, and requires no Spotify credentials. Other local processes can invoke it. Stop it when unused. Run `python3 -m unittest` for offline checks.

Independent community project. No affiliation with Spotify, Spicetify or SpotBye.
