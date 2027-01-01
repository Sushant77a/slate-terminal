const FOCUS_FAVORITES = ["mocha", "dracula", "solarized"];
const THEMES = {
  mocha: { name: "Catppuccin", subtitle: "Low-glare dark · #1e1e2e", background: "#1e1e2e", foreground: "#cdd6f4", accent: "#89b4fa" },
  dracula: { name: "Dracula", subtitle: "Ergonomic charcoal · #282a36", background: "#282a36", foreground: "#f8f8f2", accent: "#bd93f9" },
  solarized: { name: "Solarized Light", subtitle: "Daytime cream · #fdf6e3", background: "#fdf6e3", foreground: "#586e75", accent: "#268bd2" },
  slate: { name: "Slate", background: "#151922", foreground: "#e5ebf7", accent: "#85e6ce" },
  forest: { name: "Forest", background: "#121b17", foreground: "#e2efe8", accent: "#6ee7b7" },
  nord: { name: "Nord", background: "#2e3440", foreground: "#eceff4", accent: "#88c0d0" },
  ember: { name: "Ember", background: "#1b1512", foreground: "#f5ebe0", accent: "#f59e0b" },
  rose: { name: "Rose Pine", background: "#191724", foreground: "#e0def4", accent: "#ebbcba" },
};
let themeState = (() => {
  try {
    const saved = JSON.parse(localStorage.getItem("slate-theme") || "{}");
    return { id: THEMES[saved.id] ? saved.id : "slate", custom: saved.custom || {} };
  } catch { return { id: "slate", custom: {} }; }
})();
const hexRgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const rgbHex = rgb => "#" + rgb.map(c => Math.max(0, Math.min(255, Math.round(c))).toString(16).padStart(2, "0")).join("");
const blend = (a, b, t) => { const A = hexRgb(a), B = hexRgb(b); return rgbHex(A.map((v, i) => v + (B[i] - v) * t)); };
const luma = h => { const [r, g, b] = hexRgb(h).map(c => c / 255); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
function currentTheme() {
  const base = THEMES[themeState.id] || THEMES.slate;
  const bg = themeState.custom.background || base.background;
  const fg = themeState.custom.foreground || base.foreground;
  const accent = themeState.custom.accent || base.accent;
  const light = luma(bg) > 0.5;
  return {
    background: bg, foreground: fg, accent, light,
    bar: blend(bg, fg, light ? 0.06 : 0.07),
    hover: blend(bg, fg, light ? 0.13 : 0.15),
    border: blend(bg, fg, light ? 0.16 : 0.14),
    muted: blend(fg, bg, 0.3),
    accentFg: luma(accent) > 0.45 ? "#102a28" : "#ffffff",
  };
}
function applyTheme(save = true) {
  const t = currentTheme();
  const root = document.documentElement;
  root.style.colorScheme = t.light ? "light" : "dark";
  root.style.setProperty("--base", t.background);
  root.style.setProperty("--bar", t.bar);
  root.style.setProperty("--hover", t.hover);
  root.style.setProperty("--border", t.border);
  root.style.setProperty("--text", t.foreground);
  root.style.setProperty("--muted", t.muted);
  root.style.setProperty("--mint", t.accent);
  root.style.setProperty("--accent-fg", t.accentFg);
  for (const tab of tabs.values()) {
    tab.term.options.theme = { background: t.background, foreground: t.foreground, cursor: t.accent };
  }
  $("color-bg").value = t.background;
  $("color-fg").value = t.foreground;
  $("color-accent").value = t.accent;
  $("reset-colors").disabled = !Object.keys(themeState.custom).length;
  for (const btn of document.querySelectorAll(".theme-btn")) {
    btn.classList.toggle("selected", btn.dataset.theme === themeState.id);
  }
  if (save) localStorage.setItem("slate-theme", JSON.stringify(themeState));
}
function buildThemeMenu() {
  const makeBtn = (id, showSub) => {
    const p = THEMES[id];
    const btn = document.createElement("button");
    btn.className = "theme-btn";
    btn.dataset.theme = id;
    const sw = document.createElement("span");
    sw.className = "swatch";
    sw.style.background = `linear-gradient(135deg, ${p.background} 50%, ${p.accent} 50%)`;
    const label = document.createElement("span");
    label.textContent = p.name;
    if (showSub && p.subtitle) {
      const sub = document.createElement("small");
      sub.textContent = p.subtitle;
      label.append(sub);
    }
    btn.append(sw, label);
    btn.onclick = () => { themeState = { id, custom: {} }; applyTheme(); };
    return btn;
  };
  for (const id of FOCUS_FAVORITES) $("focus-themes").append(makeBtn(id, true));
  for (const id of Object.keys(THEMES)) {
    if (!FOCUS_FAVORITES.includes(id)) $("more-themes").append(makeBtn(id, false));
  }
  $("color-bg").oninput = e => { themeState.custom.background = e.target.value; applyTheme(); };
  $("color-fg").oninput = e => { themeState.custom.foreground = e.target.value; applyTheme(); };
  $("color-accent").oninput = e => { themeState.custom.accent = e.target.value; applyTheme(); };
  $("reset-colors").onclick = () => { themeState.custom = {}; applyTheme(); };
}
const tabs = new Map();
let active;
let size = 14;
const $ = id => document.getElementById(id);
const error = message => { $("error").textContent = message; $("error").hidden = false; };
function select(id) {
  const selected = tabs.get(id);
  if (!selected) return;
  active = id;
  const group = selected.group;
  group.active = id;
  for (const [key, tab] of tabs) {
    tab.pane.hidden = tab.group !== group;
    tab.button.classList.toggle("active", tab.group === group);
    tab.pane.classList.toggle("focused", key === id);
    tab.pane.classList.toggle("wide", group.ids.length === 3 && key === group.ids[2]);
  }
  $("terminals").dataset.count = group.ids.length;
  $("split").disabled = group.ids.length >= 4;
  group.title.textContent = group.customTitle || selected.name;
  group.title.title = selected.directory;
  for (const key of group.ids) tabs.get(key).fit.fit();
  selected.term.focus();
}
function renameTab() {
  const group = tabs.get(active)?.group;
  if (!group || $("rename").open) return;
  const dialog = $("rename");
  dialog.returnValue = "";
  $("tabName").value = group.customTitle || "";
  dialog.onclose = () => {
    if (dialog.returnValue === "save") {
      group.customTitle = $("tabName").value.trim();
      group.title.textContent = group.customTitle || tabs.get(group.active)?.name;
    }
    tabs.get(active)?.term.focus();
  };
  dialog.showModal();
}

async function create(folder, group) {
  try {
    if (group && group.ids.length >= 4) return;
    const info = await slate.create(active, folder);
    if (group && (!group.ids.length || group.ids.length >= 4)) {
      await slate.close(info.id);
      return;
    }
    const pane = document.createElement("div");
    pane.className = "pane";
    $("terminals").append(pane);
    const t = currentTheme();
    const term = new Terminal({cursorBlink: true, fontSize: size, fontFamily: "monospace",
      scrollback: 20000, theme: {background: t.background, foreground: t.foreground, cursor: t.accent}});
    const fit = new FitAddon.FitAddon();
    const search = new SearchAddon.SearchAddon();
    term.loadAddon(fit); term.loadAddon(search); term.open(pane);
    if (!group) {
      const button = document.createElement("div");
      button.className = "tab";
      const title = document.createElement("button");
      group = {button, title, ids: []};
      title.onclick = () => select(group.active);
      title.ondblclick = renameTab;
      const close = document.createElement("button");
      close.className = "close";
      close.textContent = "×";
      close.title = "Close tab";
      close.onclick = async () => {
        for (const id of [...group.ids]) {
          if (!await closePane(id)) break;
        }
      };
      button.append(title, close);
      $("tabs").append(button);
    }
    group.ids.push(info.id);
    tabs.set(info.id, {...info, pane, term, fit, search, group, button: group.button});
    pane.addEventListener("pointerdown", () => {
      if (active !== info.id) select(info.id);
    });
    term.onData(data => slate.input(info.id, data));
    term.onResize(({cols, rows}) => slate.resize(info.id, cols, rows));
    term.parser.registerOscHandler(7, uri => { slate.directory(info.id, uri); return true; });
    term.attachCustomKeyEventHandler(event => {
      if (event.type !== "keydown") return true;
      const modifier = slate.mac ? event.metaKey : event.ctrlKey;
      if (!modifier) return true;
      const key = event.key.toLowerCase();
      if (event.shiftKey && key === "c" && term.hasSelection()) { navigator.clipboard.writeText(term.getSelection()); return false; }
      if (event.shiftKey && key === "v") { navigator.clipboard.readText().then(text => slate.input(info.id, text)); return false; }
      return true;
    });
    select(info.id);
  } catch (e) { error(e.message); }
}
async function closePane(id) {
  if (!await slate.close(id)) return false;
  remove(id);
  return true;
}
function remove(id) {
  const tab = tabs.get(id);
  if (!tab) return;
  const group = tab.group;
  tab.term.dispose();
  tab.pane.remove();
  tabs.delete(id);
  group.ids = group.ids.filter(key => key !== id);
  if (!group.ids.length) group.button.remove();
  if (group.active === id) group.active = group.ids.at(-1);
  if (!tabs.size) return window.close();
  if (active === id) select(group.active ?? [...tabs.values()].at(-1).group.active);
  else if (tabs.get(active).group === group) select(active);
}
$("split").onclick = () => {
  if (tabs.has(active)) create(undefined, tabs.get(active).group);
};
slate.onData((id, data) => tabs.get(id)?.term.write(data));
slate.onExit(remove);
$("new").onclick = () => create();
$("larger").onclick = () => zoom(1);
$("smaller").onclick = () => zoom(-1);
function zoom(delta) { size = delta ? Math.max(9, Math.min(30, size + delta)) : 14; for (const t of tabs.values()) { t.term.options.fontSize = size; if (!t.pane.hidden) t.fit.fit(); } }
$("find").onclick = () => { $("search").hidden = false; $("query").focus(); };
$("dismiss").onclick = () => { $("search").hidden = true; tabs.get(active)?.term.focus(); };
function find(next) { const t=tabs.get(active); if (!t) return; const found = next ? t.search.findNext($("query").value) : t.search.findPrevious($("query").value); $("query").classList.toggle("missing", Boolean($("query").value) && !found); }
$("query").oninput = () => find(true);
$("next").onclick = () => find(true);
$("previous").onclick = () => find(false);
$("query").onkeydown = e => { if(e.key==="Escape") $("dismiss").click(); if(e.key==="Enter") find(!e.shiftKey); };
$("folders").onclick = async () => {
  try {
    const folders = await slate.folders(); $("saved").replaceChildren();
    for (const path of folders) {
      const row=document.createElement("div"); row.className="folder";
      const open=document.createElement("button");
      const title=document.createElement("span"); title.textContent=path.split(/[\\/]/).filter(Boolean).at(-1) || path;
      const detail=document.createElement("small"); detail.textContent=path; open.append(title,detail);
      open.onclick=()=>{ $("bookmarks").hidePopover(); create(path); };
      const del=document.createElement("button"); del.className="remove"; del.textContent="×"; del.title="Remove saved folder";
      del.onclick=async()=>{ try { await slate.removeFolder(path); row.remove(); } catch(e){error(e.message);} };
      row.append(open,del); $("saved").append(row);
    }
  } catch(e) { error(e.message); }
};
$("save").onclick=async()=>{ try { await slate.saveFolder(active); $("bookmarks").hidePopover(); } catch(e){error(e.message);} };
$("choose").onclick=async()=>{ $("bookmarks").hidePopover(); try { await slate.saveFolder(null); } catch(e){error(e.message);} };
$("terminals").oncontextmenu=e=>{e.preventDefault(); $("context").style.left=e.clientX+"px"; $("context").style.top=e.clientY+"px"; $("context").showPopover();};
$("copy").onclick=()=>{const t=tabs.get(active)?.term;if(t?.hasSelection())navigator.clipboard.writeText(t.getSelection());$("context").hidePopover();};
$("paste").onclick=async()=>{try{slate.input(active,await navigator.clipboard.readText());}catch(e){error(e.message);}$("context").hidePopover();};
$("select").onclick=()=>{tabs.get(active)?.term.selectAll();$("context").hidePopover();};
window.addEventListener("resize", () => { for (const tab of tabs.values()) if (!tab.pane.hidden) tab.fit.fit(); });
window.addEventListener("keydown",e=>{
 const mod=slate.mac?e.metaKey:e.ctrlKey, key=e.key.toLowerCase();
 if(e.key === "F2"){e.preventDefault();renameTab();return;}
 if(!mod)return;
 if(e.shiftKey&&key==="t"){e.preventDefault();create();}
 else if(e.shiftKey&&key==="w"){e.preventDefault();closePane(active);}
 else if(e.shiftKey&&key==="d"){e.preventDefault();$("split").click();}
 else if(e.shiftKey&&key==="p"){
   e.preventDefault();
   const ids = tabs.get(active)?.group.ids;
   if (ids) select(ids[(ids.indexOf(active)+1)%ids.length]);
 }
 else if(e.shiftKey&&key==="f"){e.preventDefault();$("find").click();}
 else if(e.shiftKey&&key==="o"){e.preventDefault();$("folders").click();}
 else if(key==="+"||key==="="){e.preventDefault();zoom(1);}
 else if(key==="-"){e.preventDefault();zoom(-1);}
 else if(key==="0"){e.preventDefault();zoom(0);}
});
buildThemeMenu();
applyTheme(false);
create();
