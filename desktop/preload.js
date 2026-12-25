const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("slate", {
  mac: process.platform === "darwin",
  create: (source, directory) => ipcRenderer.invoke("create", source, directory),
  input: (id, text) => ipcRenderer.send("input", id, text),
  resize: (id, cols, rows) => ipcRenderer.send("resize", id, cols, rows),
  directory: (id, uri) => ipcRenderer.send("directory", id, uri),
  close: id => ipcRenderer.invoke("close", id),
  folders: () => ipcRenderer.invoke("folders"),
  saveFolder: id => ipcRenderer.invoke("save-folder", id),
  removeFolder: path => ipcRenderer.invoke("remove-folder", path),
  onData: callback => ipcRenderer.on("data", (_, id, data) => callback(id, data)),
  onExit: callback => ipcRenderer.on("exit", (_, id) => callback(id)),
});
