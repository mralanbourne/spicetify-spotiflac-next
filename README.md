# SpotiFLAC Next Launcher for SpotBye

Copy an exact Spotify track or full album link from Spotify Desktop. The same extension works on Windows, macOS and Linux. It runs inside Spicetify and makes no network requests of its own.

## Install from Marketplace

1. Open **Marketplace → Extensions** in Spicetify. Sort by **Newest** or **Last Updated**, then search for **SpotiFLAC Next Launcher** by **mralanbourne**. If it is missing, load more results.
2. Select **Install** and reload Spotify.
3. Click the waveform beside a song or in the player. To copy an entire album, use the larger waveform on its album page. You can also right-click a track or album and choose **Copy link for SpotBye**.
4. Paste into the SpotBye search field with **Ctrl+V** on Windows or Linux, or **⌘V** on macOS, then press **Enter**.

You can also drag the waveform onto a field that accepts dropped links. The extension supplies both plain text and a URI list. Whether a drop is accepted depends on the destination app and desktop.

## What to expect

The button replaces the clipboard with a canonical Spotify URL. No separate program, local server, access token or keyboard automation is required. SpotBye 3.0.8 on our Linux test system does not expose a registered URL handler for an automatic handoff. You open SpotBye and submit the link yourself. No download starts automatically.

If you used the older Python bridge, stop it and remove it from autostart. On Linux systems using that user service, run `systemctl --user disable --now spotiflac-bridge.service`. Use only one installation of the extension to avoid loading stale copies.

## Manual installation

As an alternative to Marketplace, put `spotiflac-next.js` in your Spicetify Extensions directory, then run `spicetify config extensions spotiflac-next.js` followed by `spicetify apply`.

## Verification

[Desktop tests](https://github.com/mralanbourne/spicetify-spotiflac-next/actions) use Chromium with a Spotify interface fixture. They check clipboard contents, drag payloads, recycled rows, navigation, and unsupported items. They do not install Spotify or SpotBye on the runners.

Independent community project. No affiliation with Spotify, Spicetify or SpotBye.
