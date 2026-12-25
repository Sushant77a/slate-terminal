# Third-party software

Slate's CC0 dedication covers original work in this repository. Third-party software retains its own terms.

## Windows and macOS

Keep the following files with redistributed desktop builds. Paths under `app/` are relative to `resources/app/` on Windows or `Contents/Resources/app/` inside the macOS app.

- [Electron](https://github.com/electron/electron) uses MIT. The archive includes `LICENSE` and `LICENSES.chromium.html` for Electron, Chromium and their dependencies.
- [xterm.js](https://github.com/xtermjs/xterm.js) and its Fit and Search addons use MIT. See `app/node_modules/@xterm/{xterm,addon-fit,addon-search}/LICENSE`.
- [node-pty](https://github.com/microsoft/node-pty) via [@lydell/node-pty](https://github.com/lydell/node-pty) uses MIT. Keep the license files in `app/node_modules/@lydell/node-pty/` and the corresponding platform package. They include notices for Christopher Jeffrey, Daniel Imms and Microsoft.

The build tools and exact dependency versions are listed in [the lockfile](desktop/package-lock.json). The packaged apps use production dependencies.

## Linux

The Linux source archive contains Slate and its installer. The installer uses system packages or downloads Fedora RPMs. Their licenses are available in the packages and under `/usr/share/licenses` or `.runtime/usr/share/licenses`.

- [GTK](https://gitlab.gnome.org/GNOME/gtk), [libadwaita](https://gitlab.gnome.org/GNOME/libadwaita) and [PyGObject](https://gitlab.gnome.org/GNOME/pygobject) use LGPL terms for their libraries.
- [VTE](https://gitlab.gnome.org/GNOME/vte) uses LGPL 3.0 or later for the terminal library, with additional notices including MIT and X11. The Fedora VTE package also includes components under GPL 3.0 or later and CC BY 4.0.
- [simdutf](https://github.com/simdutf/simdutf) carries Apache 2.0 and BSD 3-Clause terms in Fedora.
- [Hack](https://github.com/source-foundry/Hack) is a system font with MIT and Bitstream Vera terms.

If you redistribute the libraries themselves, retain their notices and meet the applicable source and replacement requirements. The [LGPL](https://www.gnu.org/licenses/lgpl-3.0.html) describes those requirements.
