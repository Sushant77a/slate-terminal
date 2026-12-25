import { packager } from "@electron/packager";
import { createRequire } from "node:module";
import { readFile, writeFile, mkdtemp, cp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
const require = createRequire(import.meta.url);
const icons = require("png2icons");
const targets = process.argv.slice(2);
if (targets.length !== 2 || !["win32","darwin","linux"].includes(targets[0]) || !["x64","arm64"].includes(targets[1])) {
  console.error("Usage: npm run package -- <win32|darwin|linux> <x64|arm64>"); process.exit(1);
}
const [platform, arch] = targets;
const staging = await mkdtemp(path.join(tmpdir(), "slate-package-"));
try {
  for (const name of ["package.json","package-lock.json","main.js","preload.js","shell.js","folders.js","index.html","renderer.js","terminal.css","slate.png"]) await cp(name,path.join(staging,name));
  execFileSync("npm",["ci","--omit=dev","--os="+platform,"--cpu="+arch,"--no-audit","--no-fund"],{cwd:staging,stdio:"inherit"});
  for (const notice of ["LICENSE", "THIRD_PARTY_NOTICES.md"]) {
    await cp(path.join("..", notice), path.join(staging, notice));
  }
  const logo=await readFile("../slate-logo.png");
  const icon=platform==="win32"?icons.createICO(logo,icons.BICUBIC,0,false,true):icons.createICNS(logo,icons.BICUBIC,0);
  const iconPath=path.join(staging,platform==="win32"?"icon.ico":"icon.icns");
  await writeFile(iconPath,icon);
  const output=await packager({dir:staging,out:path.resolve("../dist"),name:"Slate Terminal",platform,arch,
    electronVersion:"45.7.0",overwrite:true,prune:false,asar:false,icon:platform==="linux"?path.resolve("slate.png"):iconPath,
    appBundleId:"local.slate.Terminal",executableName:"Slate Terminal"});
  console.log(output.join("\n"));
} finally { await rm(staging,{recursive:true,force:true}); }
