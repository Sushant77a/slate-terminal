const tabs = new Map();
let active;
let size = 14;
const $ = id => document.getElementById(id);
const error = message => { $("error").textContent = message; $("error").hidden = false; };
function select(id) {
  active = id;
  for (const [key, tab] of tabs) {
    tab.pane.hidden = key !== id;
    tab.button.classList.toggle("active", key === id);
  }
  const tab = tabs.get(id);
  if (tab) { tab.fit.fit(); tab.term.focus(); }
}
async function create(folder) {
  try {
    const info = await slate.create(active, folder);
    const pane = document.createElement("div");
    pane.className = "pane";
    $("terminals").append(pane);
    const term = new Terminal({cursorBlink: true, fontSize: size, fontFamily: "monospace",
      scrollback: 20000, theme: {background:"#151922", foreground:"#e5ebf7", cursor:"#85e6ce"}});
    const fit = new FitAddon.FitAddon();
    const search = new SearchAddon.SearchAddon();
    term.loadAddon(fit); term.loadAddon(search); term.open(pane);
    const button = document.createElement("div"); button.className = "tab";
    const title = document.createElement("button"); title.textContent = info.name; title.title = info.directory;
    title.onclick = () => select(info.id);
    const close = document.createElement("button"); close.className = "close"; close.textContent = "×"; close.title = "Close tab";
    close.onclick = async () => { if (await slate.close(info.id)) remove(info.id); };
    button.append(title, close); $("tabs").append(button);
    tabs.set(info.id, {pane, term, fit, search, button});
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
function remove(id) {
  const tab = tabs.get(id); if (!tab) return;
  tab.term.dispose(); tab.pane.remove(); tab.button.remove(); tabs.delete(id);
  if (active === id) select([...tabs.keys()].at(-1));
  if (!tabs.size) window.close();
}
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
window.addEventListener("resize",()=>tabs.get(active)?.fit.fit());
window.addEventListener("keydown",e=>{
 const mod=slate.mac?e.metaKey:e.ctrlKey, key=e.key.toLowerCase();
 if(!mod)return;
 if(e.shiftKey&&key==="t"){e.preventDefault();create();}
 else if(e.shiftKey&&key==="w"){e.preventDefault();tabs.get(active)?.button.querySelector(".close").click();}
 else if(e.shiftKey&&key==="f"){e.preventDefault();$("find").click();}
 else if(e.shiftKey&&key==="o"){e.preventDefault();$("folders").click();}
 else if(key==="+"||key==="="){e.preventDefault();zoom(1);}
 else if(key==="-"){e.preventDefault();zoom(-1);}
 else if(key==="0"){e.preventDefault();zoom(0);}
});
create();
