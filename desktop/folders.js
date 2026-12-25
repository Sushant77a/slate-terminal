const fs = require("node:fs");
const path = require("node:path");

function loadFolders(file) {
  try {
    const folders = JSON.parse(fs.readFileSync(file, "utf8"));
    if (!Array.isArray(folders) || !folders.every(item => typeof item === "string" && path.isAbsolute(item))) {
      throw new Error("Expected a list of absolute folder paths.");
    }
    return [...new Set(folders)];
  } catch (error) {
    if (error.code === "ENOENT") return [];
    throw error;
  }
}

function saveFolders(file, folders) {
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
  const temporary = file + "." + process.pid + ".tmp";
  fs.writeFileSync(temporary, JSON.stringify(folders, null, 2) + "\n", { mode: 0o600 });
  fs.renameSync(temporary, file);
}

module.exports = { loadFolders, saveFolders };
