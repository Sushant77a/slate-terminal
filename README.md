# Slate Terminal

Slate is a desktop terminal with tabs, saved folders and up to four independent shells per tab. It uses GTK and VTE on Linux and Electron, xterm.js and node-pty on Windows and macOS.

## Screenshots

**Four shells in one tab**

![Slate on Fedora with four independent terminals in a two-by-two grid](docs/split-panes.png)

**Search terminal output**

![Slate highlighting a match for Build in the terminal output](docs/search.png)

## Run from source

**Fedora 44** with Python 3, GTK 4, libadwaita and PyGObject

```sh
./install.sh
./slate
```

The installer adds Slate to your application menu and installs icons for your account. If VTE is missing, it downloads Fedora packages into the local `.runtime` directory. Keep the checkout in place so the launcher can find it. Pass a directory to `./slate` to start there.

On other Linux distributions, install GTK 4, libadwaita, PyGObject and the GTK 4 VTE bindings (`Vte-3.91`) using your package manager, then run `./slate`. Fedora is the tested distribution.

## Install the Fedora release

The first app release targets Fedora 44. Download and extract the release archive into a folder you plan to keep, then run the installer from that folder. The installer adds Slate to your application menu and fetches VTE runtime packages into the app folder if Fedora's system VTE is not available.

```sh
mkdir -p ~/Applications/slate-terminal
tar -xzf ~/Downloads/Slate-Terminal-0.1.0-Fedora.tar.gz \
  -C ~/Applications/slate-terminal --strip-components=1
cd ~/Applications/slate-terminal
./install.sh
```

Download: [Slate Terminal 0.1.0 for Fedora](https://github.com/Sushant77a/slate-terminal/releases/download/v0.1.0/Slate-Terminal-0.1.0-Fedora.tar.gz).

Keep the extracted folder in place because the application menu entry launches Slate from it. Windows and macOS packages are not part of this release.

**Windows and macOS** with Node.js 22.12 or later and npm

```sh
cd desktop
npm ci
npm start
```

Slate starts Windows PowerShell on Windows and the configured login shell on macOS. The shared desktop interface was tested on Fedora. Native Windows and macOS launch tests are pending.

## Keyboard shortcuts

Use Command in place of Ctrl on macOS.

| Action | Shortcut |
| --- | --- |
| New tab | Ctrl+Shift+T |
| Rename tab | F2 or double-click the tab title |
| Split into another shell | Ctrl+Shift+D |
| Focus next pane | Ctrl+Shift+P |
| Close active pane | Ctrl+Shift+W |
| Saved folders | Ctrl+Shift+O |
| Search terminal output | Ctrl+Shift+F |
| Zoom in, out or reset | Ctrl+Plus, Ctrl+Minus or Ctrl+0 |

Save a blank tab name to return to the folder label. New panes start in the active shell's directory. On Linux, Ctrl+Shift+L opens the searchable tab overview.

## Build desktop packages

From `desktop/`, run the command for the target you want. The output goes into `dist/` at the project root.

```sh
npm run package -- win32 x64
npm run package -- darwin arm64
npm run package -- darwin x64
```

These commands create unsigned app directories. Keep the entire Windows directory together when moving the executable. On macOS, keep the complete app bundle.

## License

Sushant Arora dedicates Slate's original code, documentation and artwork to the public domain under [CC0 1.0 Universal](LICENSE). You can use, modify, redistribute and sell them without attribution or a requirement to publish your changes.

Third-party dependencies retain their own licenses. See [third-party notices](THIRD_PARTY_NOTICES.md) when distributing a build.
