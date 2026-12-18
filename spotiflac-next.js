// NAME: SpotiFLAC Next Launcher
// AUTHOR: mralanbourne
// DESCRIPTION: Copy or drag exact Spotify track and album links for SpotBye.

(function start() {
  const S = window.Spicetify;
  if (!S?.Platform?.History || !S.Player || !S.showNotification || !document.body)
    return setTimeout(start, 250);
  if (document.getElementById("sfn-style")) return;

  const style = document.createElement("style");
  style.id = "sfn-style";
  style.textContent = `
    button.sfn {
      display:inline-flex; align-items:center; justify-content:center;
      flex:none; width:28px; height:28px; margin-inline:3px; padding:0;
      background:transparent; color:var(--spice-subtext,#b3b3b3);
      border:0; border-radius:50%; cursor:pointer;
      transition:color .14s,background .14s;
    }
    button.sfn svg {width:18px;height:18px;pointer-events:none}
    button.sfn-page {width:40px;height:40px;border:1px solid #ffffff52}
    button.sfn-page svg {width:24px;height:24px}
    button.sfn-card {position:absolute;top:14px;right:12px;z-index:4;
      color:white;background:#101014db;box-shadow:0 2px 6px #0005}
    button.sfn:is(:hover,:focus-visible,:disabled) {color:#ff728f;background:#491d2c}
    button.sfn:focus-visible {outline:2px solid currentColor;outline-offset:2px}
    button.sfn[draggable=true] {user-select:none; -webkit-user-drag:element}
  `;
  document.head.append(style);

  function link(value) {
    const m = typeof value === "string" && value.match(
      /^(?:spotify:|(?:https:\/\/open\.spotify\.com)?\/)(track|album)[:/]([A-Za-z0-9]{22})(?:[/?#]|$)/
    );
    return m ? "https://open.spotify.com/" + m[1] + "/" + m[2] : null;
  }

  function rowLink(row) {
    const direct = row.querySelector('a[href*="/track/"]')?.getAttribute("href");
    if (direct) return link(direct);
    if (row.querySelector('a[href*="/episode/"],a[href*="/audiobook/"]')) return null;
    // Album rows can omit the title link. Read the current React tree when
    // Spotify reuses a row while scrolling.
    const key = Object.keys(row).find(k => k.startsWith("__reactFiber$"));
    let fiber = row[key];
    if (fiber?.alternate) {
      let root = fiber;
      while (root.return) root = root.return;
      if (root.stateNode?.current === root.alternate) fiber = fiber.alternate;
    }
    for (let i=0; fiber && i<14; i++, fiber=fiber.return) {
      const p = fiber.memoizedProps;
      if (!p) continue;
      for (const obj of [p.track,p.item?.track,p.item?.data,p.item,p.data,p.rowData,p]) {
        const uri = obj?.uri || obj?.trackUri;
        if (/^spotify:(episode|local|chapter):/.test(uri)) return null;
        if (uri?.startsWith?.("spotify:track:")) return link(uri);
      }
    }
    return null;
  }

  const de = (S.Locale?.getLocale?.() || navigator.language || "").startsWith("de");
  const tr = (german, english) => de ? german : english;
  const copyLabel = tr("Link für SpotBye kopieren", "Copy link for SpotBye");

  async function copyLink(url) {
    if (!url) return S.showNotification(tr("Spotify-Link nicht verfügbar.", "Spotify link unavailable."), true);
    const album = url.includes("/album/");
    try {
      const clipboard = S.Platform.ClipboardAPI;
      if (typeof clipboard?.copy === "function") {
        try {
          await clipboard.copy(url);
        } catch {
          await navigator.clipboard.writeText(url);
        }
      } else {
        await navigator.clipboard.writeText(url);
      }
    } catch {
      return S.showNotification(tr("Link konnte nicht kopiert werden.", "Couldn't copy the link."), true);
    }
    S.showNotification(tr(
      (album ? "Albumlink" : "Titellink") + " kopiert. In SpotBye einfügen und Enter drücken.",
      (album ? "Album" : "Track") + " link copied. Paste in SpotBye and press Enter."
    ));
  }

  function mount(host, kind, resolve) {
    if (!host) return;
    const prev = host.querySelector(":scope > .sfn-" + kind);
    const url = resolve();
    if (!url) return prev?.remove();
    const album = url.includes("/album/");
    const label = tr((album ? "Albumlink" : "Titellink") + " für SpotBye kopieren oder ziehen",
                     "Copy or drag " + (album ? "album" : "track") + " link for SpotBye");
    if (prev?.title === label) return;
    prev?.remove();
    const btn = document.createElement("button");
    btn.type = "button";
    btn.draggable = true;
    btn.addEventListener("dragstart", event => {
      event.stopPropagation();
      const url = resolve();
      if (!url || !event.dataTransfer) return event.preventDefault();
      event.dataTransfer.clearData();
      event.dataTransfer.effectAllowed = "copy";
      event.dataTransfer.setData("text/plain", url);
      event.dataTransfer.setData("text/uri-list", url);
    });
    btn.addEventListener("dragend", event => event.stopPropagation());
    btn.className = "sfn sfn-" + kind;
    btn.title = label;
    btn.setAttribute("aria-label", label);
    btn.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M2 11v4m4-8v12m4-16v18m4-9v5m2-14h6v6m0-6-6 6"/></svg>';
    for (const event of ["mousedown","pointerdown","mouseup","dblclick","keydown","keyup"])
      btn.addEventListener(event, e => { if (!e.key || e.key === " " || e.key === "Enter") e.stopPropagation(); });
    btn.addEventListener("click", e => {
      e.preventDefault();
      e.stopPropagation();
      copyLink(resolve());
    });
    if (kind === "row") host.prepend(btn);
    else host.append(btn);
  }

  const page = () => link(S.Platform.History.location.pathname);
  const playing = () => link(S.Player.data?.item?.uri);
  function refresh() {
    for (const row of document.querySelectorAll('.main-trackList-trackListRow,[data-testid="tracklist-row"]')) {
      const end = row.querySelector(".main-trackList-rowSectionEnd") || row.lastElementChild;
      mount(end, "row", () => rowLink(row));
    }
    mount(document.querySelector(".main-nowPlayingWidget-nowPlaying"), "player", playing);
    const bar = document.querySelector('main .main-actionBar-ActionBarRow, main [data-testid="action-bar-row"]');
    document.querySelectorAll(".sfn-page").forEach(b => {if (b.parentElement !== bar) b.remove();});
    mount(bar, "page", page);
    for (const card of document.querySelectorAll('.main-card-card,[data-encore-id="card"]')) {
      if (card.parentElement.closest('.main-card-card,[data-encore-id="card"]')) continue;
      mount(card, "card", () => link(card.querySelector('a[href*="/album/"],a[href*="/track/"]')?.getAttribute("href")));
    }
  }
  let timer;
  function schedule() {
    if (timer) return;
    timer = setTimeout(() => { timer = null; refresh(); }, 90);
  }
  new MutationObserver(schedule).observe(document.body, {
    childList:true, subtree:true, attributes:true, attributeFilter:["href","data-uri","aria-rowindex"]
  });
  S.Platform.History.listen(schedule);
  S.Player.addEventListener("songchange", schedule);
  schedule();
  if (S.ContextMenu?.Item) new S.ContextMenu.Item(
    copyLabel, uris => copyLink(link(uris[0])),
    uris => uris.length === 1 && !!link(uris[0]), "copy"
  ).register();
})();
