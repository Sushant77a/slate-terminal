const { execFile } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const { promisify } = require("node:util");
const { fileURLToPath } = require("node:url");

const run = promisify(execFile);

function shell() {
  if (process.platform === "win32") {
    const executable = path.join(process.env.SystemRoot, "System32", "WindowsPowerShell", "v1.0", "powershell.exe");
    // Keep the user's prompt and report directory changes for this session only.
    const prompt = [
      "$global:SlatePrompt = $function:prompt",
      "function global:prompt {",
      "  if ($PWD.Provider.Name -eq 'FileSystem') {",
      "    $uri = [uri]::new($PWD.ProviderPath).AbsoluteUri",
      "    [Console]::Write([char]27 + ']7;' + $uri + [char]7)",
      "  }",
      "  & $global:SlatePrompt",
      "}"
    ].join("\n");
    return { executable, args: ["-NoLogo", "-NoExit", "-Command", prompt] };
  }
  const executable = process.env.SHELL || (process.platform === "darwin" ? "/bin/zsh" : "/bin/bash");
  return { executable, args: process.platform === "darwin" ? ["-l"] : [] };
}

function isDirectory(value) {
  return typeof value === "string" && path.isAbsolute(value) &&
    fs.statSync(value, { throwIfNoEntry: false })?.isDirectory();
}

function reportedDirectory(uri) {
  try {
    const url = new URL(uri);
    if (url.protocol !== "file:" || (url.hostname && url.hostname !== "localhost" && url.hostname !== require("node:os").hostname())) return;
    url.hostname = "";
    const directory = fileURLToPath(url);
    if (isDirectory(directory)) return directory;
  } catch {
    // Ignore malformed or remote directory reports.
  }
}

async function currentDirectory(session) {
  const { pid } = session.pty;
  try {
    if (process.platform === "linux") return await fs.promises.readlink("/proc/" + pid + "/cwd");
    if (process.platform === "darwin") {
      const { stdout } = await run("/usr/sbin/lsof", ["-a", "-p", String(pid), "-d", "cwd", "-Fn"], { timeout: 1500 });
      const line = stdout.split("\n").find(value => value.startsWith("n/"));
      if (line) return line.slice(1);
    }
  } catch {
    // The shell can exit during a directory lookup.
  }
  return session.directory;
}

module.exports = { shell, isDirectory, reportedDirectory, currentDirectory };
