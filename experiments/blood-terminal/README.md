# Blood terminal prototype

This is a parked experiment to see whether Blood could eventually power Slate Terminal. It is not part of Slate's build or release, and it does not replace the GTK/VTE Fedora app or the Electron desktop app.

## Snapshot

- Based on Anomaly's `bterm` app from Blood `v0.0.23`.
- The patch adds Slate-style saved folders, tab actions and split shortcuts, with a small toolbar restyle.
- The prototype ran on Fedora. Its UI did not meet the bar for Slate, so it is kept here for another look after Blood has matured.
- The patch was tested against the v0.0.23 source snapshot. It may need changes for later Blood versions.

## Try it later

Get Blood `v0.0.23` source and its toolchain using the official Blood instructions. From the extracted source root:

```sh
git apply /path/to/slate-terminal/experiments/blood-terminal/slate-bterm.patch
blood build --dev bterm.main -o /tmp/slate-bterm
```

The build also needs the native graphics and system development libraries required by Blood's `bterm` app. The original local Fedora preview used a separately prepared native SDK and wgpu-native runtime; those generated files are intentionally not checked in.

## License

The patch modifies Blood source code and is covered by Blood's MIT license. See [BLOOD_LICENSE](BLOOD_LICENSE). Slate's own code and license are separate.
