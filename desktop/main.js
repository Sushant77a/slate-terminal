const { app, BrowserWindow, dialog, ipcMain, Menu } = require("electron");
const path = require("node:path");
const pty = require("@lydell/node-pty");
const { loadFolders, saveFolders } = require("./folders");
const { shell, isDirectory, reportedDirectory, currentDirectory } = require("./shell");

const sessions = new Map();
let window;
let nextId = 0;
let foldersFile;
const mac = process.platform === "darwin";

function stop(id) {
  const session = sessions.get(id);
  if (!session) return;
  sessions.delete(id);
  session.pty.kill();
}

function confirmClose() {
  return dialog.showMessageBoxSync(window, {
    type: "warning", title: "Slate Terminal",
    message: "Close running commands?",
    detail: "Closing the terminal will end the running commands.",
    buttons: ["Cancel", "Close"], defaultId: 0, cancelId: 0,
  }) === 1;
}

function busy(session) {
  const name = path.basename(session.pty.process || "").toLowerCase();
  return !name || name !== path.basename(session.executable).toLowerCase();
}

function registerHandlers() {
  ipcMain.handle("create", async (_, source, folder) => {
    const previous = sessions.get(source);
    if (folder && !loadFolders(foldersFile).includes(folder)) throw new Error("Unknown saved folder.");
    const directory = folder || (previous ? await currentDirectory(previous) : app.getPath("home"));
    if (!isDirectory(directory)) throw new Error("Folder unavailable: " + directory);
    const { executable, args } = shell();
    const id = ++nextId;
    const child = pty.spawn(executable, args, {
      cwd: directory, cols: 80, rows: 24, name: "xterm-256color",
      env: { ...process.env, TERM: "xterm-256color", COLORTERM: "truecolor" },
    });
    sessions.set(id, { pty: child, directory, executable });
    child.onData(data => {
      if (sessions.has(id) && !window.isDestroyed()) window.webContents.send("data", id, data);
    });
    child.onExit(() => {
      if (sessions.delete(id) && !window.isDestroyed()) window.webContents.send("exit", id);
    });
    return { id, directory, name: path.basename(directory) || directory };
  });
  ipcMain.on("input", (_, id, data) => {
    if (typeof data === "string") sessions.get(id)?.pty.write(data);
  });
  ipcMain.on("resize", (_, id, cols, rows) => {
    if ([cols, rows].every(n => Number.isInteger(n) && n > 0 && n < 4096)) {
      sessions.get(id)?.pty.resize(cols, rows);
    }
  });
  ipcMain.on("directory", (_, id, uri) => {
    const session = sessions.get(id);
    const directory = reportedDirectory(uri);
    if (session && directory) session.directory = directory;
  });
  ipcMain.handle("close", (_, id) => {
    const session = sessions.get(id);
    if (!session || (busy(session) && !confirmClose())) return false;
    stop(id);
    return true;
  });
  ipcMain.handle("folders", () => loadFolders(foldersFile));
  ipcMain.handle("save-folder", async (_, id) => {
    let directory;
    if (id === null) {
      const result = await dialog.showOpenDialog(window, { properties: ["openDirectory"] });
      if (result.canceled) return;
      directory = result.filePaths[0];
    } else {
      const session = sessions.get(id);
      if (!session) return;
      directory = await currentDirectory(session);
    }
    if (!isDirectory(directory)) throw new Error("Folder unavailable: " + directory);
    const folders = loadFolders(foldersFile);
    if (!folders.includes(directory)) saveFolders(foldersFile, [...folders, directory]);
  });
  ipcMain.handle("remove-folder", (_, folder) => {
    saveFolders(foldersFile, loadFolders(foldersFile).filter(path => path !== folder));
  });
}

function showWindow() {
  window = new BrowserWindow({
    title: "Slate Terminal", backgroundColor: "#151922",
    width: 1160, height: 700, minWidth: 430, minHeight: 300,
    icon: path.join(__dirname, "slate.png"),
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true, nodeIntegration: false, sandbox: true,
    },
  });
  window.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  window.webContents.on("will-navigate", event => event.preventDefault());
  window.webContents.on("render-process-gone", () => {
    for (const id of sessions.keys()) stop(id);
  });
  window.on("close", event => {
    if ([...sessions.values()].some(busy) && !confirmClose()) {
      event.preventDefault();
      return;
    }
    for (const id of sessions.keys()) stop(id);
  });
  window.on("closed", () => { window = null; });
  window.loadFile("index.html");
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (!window) return showWindow();
    if (window.isMinimized()) window.restore();
    window.focus();
  });
  app.whenReady().then(() => {
    app.setAppUserModelId("local.slate.Terminal");
    foldersFile = path.join(app.getPath("appData"), "slate-terminal", "folders.json");
    if (mac) {
      Menu.setApplicationMenu(Menu.buildFromTemplate([
        { role: "appMenu" },
        { role: "editMenu" },
        { role: "windowMenu" },
      ]));
    } else {
      Menu.setApplicationMenu(null);
    }
    registerHandlers();
    showWindow();
    app.on("activate", () => { if (!window) showWindow(); });
  });
  app.on("window-all-closed", () => { if (!mac) app.quit(); });
}
