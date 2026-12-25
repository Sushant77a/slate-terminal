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
    const term = new Terminal({cursorBlink: true, fontSize: size, fontFamily: "monospace",
      scrollback: 20000, theme: {background:"#151922", foreground:"#e5ebf7", cursor:"#85e6ce"}});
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
create();
