#!/usr/bin/python3
"""Slate Terminal, a GTK shell window for Fedora."""
import json
import os
import sys
from pathlib import Path

import gi
from gi.repository import GLib, GObject

APP_ID = "local.slate.Terminal"
# GTK reads the program name when it initializes the X11 window class.
GLib.set_prgname(APP_ID)

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Vte", "3.91")
from gi.repository import Adw, Gdk, Gio, Gtk, Pango, Vte

FOLDERS_FILE = Path(GLib.get_user_config_dir()) / "slate-terminal" / "folders.json"
THEME_FILE = Path(GLib.get_user_config_dir()) / "slate-terminal" / "theme.json"
PCRE2_MULTILINE = 0x00000400
DEFAULT_PALETTE = (
    "#343d51", "#ff8898", "#85e6ce", "#f3cc89",
    "#8db7ff", "#cb9ef3", "#82d9f5", "#d6ddec",
    "#7986a3", "#ff9fab", "#aaf3d9", "#ffe4ac",
    "#b0cbff", "#dfb9ff", "#9ceafa", "#f8faff",
)
LIGHT_PALETTE = (
    "#2e3440", "#c83e4d", "#0f8a6c", "#b7791f",
    "#2563eb", "#7c3aed", "#0891b2", "#475569",
    "#64748b", "#e11d48", "#059669", "#d97706",
    "#3b82f6", "#8b5cf6", "#06b6d4", "#1e293b",
)
FOCUS_FAVORITES = ("mocha", "dracula", "solarized")
THEMES = {
    "mocha": {
        "name": "Catppuccin",
        "subtitle": "Low-glare dark · #1e1e2e",
        "background": "#1e1e2e",
        "foreground": "#cdd6f4",
        "accent": "#89b4fa",
        "palette": (
            "#45475a", "#f38ba8", "#a6e3a1", "#f9e2af",
            "#89b4fa", "#f5c2e7", "#94e2d5", "#bac2de",
            "#585b70", "#f38ba8", "#a6e3a1", "#f9e2af",
            "#89b4fa", "#f5c2e7", "#94e2d5", "#a6adc8",
        ),
    },
    "dracula": {
        "name": "Dracula",
        "subtitle": "Ergonomic charcoal · #282a36",
        "background": "#282a36",
        "foreground": "#f8f8f2",
        "accent": "#bd93f9",
        "palette": (
            "#21222c", "#ff5555", "#50fa7b", "#f1fa8c",
            "#bd93f9", "#ff79c6", "#8be9fd", "#f8f8f2",
            "#6272a4", "#ff6e6e", "#69ff94", "#ffffa5",
            "#d6acff", "#ff92df", "#a4ffff", "#ffffff",
        ),
    },
    "solarized": {
        "name": "Solarized Light",
        "subtitle": "Daytime cream · #fdf6e3",
        "background": "#fdf6e3",
        "foreground": "#586e75",
        "accent": "#268bd2",
        "palette": (
            "#073642", "#dc322f", "#859900", "#b58900",
            "#268bd2", "#d33682", "#2aa198", "#eee8d5",
            "#002b36", "#cb4b16", "#586e75", "#657b83",
            "#839496", "#6c71c4", "#93a1a1", "#fdf6e3",
        ),
    },
    "slate": {
        "name": "Slate",
        "background": "#151922",
        "foreground": "#e5ebf7",
        "accent": "#85e6ce",
        "palette": DEFAULT_PALETTE,
    },
    "forest": {
        "name": "Forest",
        "background": "#121b17",
        "foreground": "#e2efe8",
        "accent": "#6ee7b7",
        "palette": DEFAULT_PALETTE,
    },
    "nord": {
        "name": "Nord",
        "background": "#2e3440",
        "foreground": "#eceff4",
        "accent": "#88c0d0",
        "palette": (
            "#3b4252", "#bf616a", "#a3be8c", "#ebcb8b",
            "#81a1c1", "#b48ead", "#88c0d0", "#e5e9f0",
            "#4c566a", "#bf616a", "#a3be8c", "#ebcb8b",
            "#81a1c1", "#b48ead", "#8fbcbb", "#eceff4",
        ),
    },
    "ember": {
        "name": "Ember",
        "background": "#1b1512",
        "foreground": "#f5ebe0",
        "accent": "#f59e0b",
        "palette": DEFAULT_PALETTE,
    },
    "rose": {
        "name": "Rose Pine",
        "background": "#191724",
        "foreground": "#e0def4",
        "accent": "#ebbcba",
        "palette": (
            "#26233a", "#eb6f92", "#9ccfd8", "#f6c177",
            "#31748f", "#c4a7e7", "#ebbcba", "#e0def4",
            "#6e6a86", "#eb6f92", "#9ccfd8", "#f6c177",
            "#31748f", "#c4a7e7", "#ebbcba", "#e0def4",
        ),
    },
}


def hex_to_rgb(value):
    text = value.lstrip("#")
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, round(c))) for c in rgb))


def blend(first, second, ratio):
    a, b = hex_to_rgb(first), hex_to_rgb(second)
    return rgb_to_hex(tuple(x + (y - x) * ratio for x, y in zip(a, b)))


def luminance(value):
    r, g, b = (c / 255 for c in hex_to_rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def rgba_to_hex(rgba):
    return "#{:02x}{:02x}{:02x}".format(
        round(rgba.red * 255), round(rgba.green * 255), round(rgba.blue * 255))


def valid_hex(value):
    return isinstance(value, str) and len(value) == 7 and value[0] == "#" and all(
        c in "0123456789abcdefABCDEF" for c in value[1:])


def resolve_theme(theme_id, custom):
    preset = THEMES.get(theme_id, THEMES["slate"])
    bg = custom.get("background") or preset["background"]
    fg = custom.get("foreground") or preset["foreground"]
    accent = custom.get("accent") or preset["accent"]
    light = luminance(bg) > 0.5
    bar = blend(bg, fg, 0.06 if light else 0.07)
    surface = blend(bg, fg, 0.13 if light else 0.15)
    hover = blend(bg, fg, 0.18 if light else 0.22)
    border = blend(bg, fg, 0.16 if light else 0.14)
    muted = blend(fg, bg, 0.30)
    slider = blend(bg, fg, 0.28)
    highlight = blend(bg, accent, 0.28)
    accent_fg = "#102a28" if luminance(accent) > 0.45 else "#ffffff"
    accent_hover = blend(accent, "#ffffff" if not light else "#000000", 0.22)
    accent_active = blend(accent, "#000000" if not light else "#ffffff", 0.18)
    palette = preset["palette"]
    if light and preset is not THEMES["solarized"]:
        palette = LIGHT_PALETTE
    return {
        "id": theme_id if theme_id in THEMES else "slate",
        "background": bg,
        "foreground": fg,
        "accent": accent,
        "light": light,
        "bar": bar,
        "surface": surface,
        "hover": hover,
        "border": border,
        "muted": muted,
        "slider": slider,
        "highlight": highlight,
        "accent_fg": accent_fg,
        "accent_hover": accent_hover,
        "accent_active": accent_active,
        "palette": palette,
    }


def theme_css(theme):
    return f"""
window.slate, .slate toolbarview, .slate tabview {{
    background: {theme["background"]};
    color: {theme["foreground"]};
}}
.slate .terminal-header {{
    background: {theme["bar"]};
    color: {theme["foreground"]};
    border-bottom: 1px solid {theme["border"]};
}}
.slate .terminal-tab {{ color: {theme["muted"]}; }}
.slate .terminal-tab.active {{
    background: {theme["surface"]};
    color: {theme["foreground"]};
    box-shadow: inset 0 -2px {theme["accent"]};
}}
.slate .terminal-tab button:hover {{ background: {theme["hover"]}; }}
.slate button.tool, .slate menubutton.tool > button {{ color: {theme["muted"]}; }}
.slate button.tool:hover, .slate menubutton.tool > button:hover {{
    background: {theme["surface"]};
    color: {theme["foreground"]};
}}
.slate menubutton.tool > button:checked {{
    background: {theme["surface"]};
    color: {theme["accent"]};
}}
.slate button.tool:active {{ background: {theme["hover"]}; }}
.slate .folders > contents {{
    background: {theme["bar"]};
    color: {theme["foreground"]};
}}
.slate .folders button:hover {{ background: {theme["surface"]}; }}
.slate .folders .caption {{ color: {theme["muted"]}; }}
.slate .theme-preset.selected {{
    background: {theme["surface"]};
    box-shadow: inset 0 0 0 1px {theme["accent"]};
}}
.slate button.add {{ background: {theme["accent"]}; color: {theme["accent_fg"]}; }}
.slate button.add:hover {{ background: {theme["accent_hover"]}; color: {theme["accent_fg"]}; }}
.slate button.add:active {{ background: {theme["accent_active"]}; }}
.slate vte-terminal {{ background: {theme["background"]}; }}
.slate scrollbar {{ background: {theme["background"]}; }}
.slate scrollbar slider {{ background: {theme["slider"]}; }}
.slate .find {{
    background: {theme["bar"]};
    border-bottom: 1px solid {theme["border"]};
}}
.slate .find entry {{
    background: {theme["background"]};
    color: {theme["foreground"]};
}}
.slate .find entry:focus-within {{ outline-color: {theme["accent"]}; }}
.slate .pane {{ border: 1px solid {theme["border"]}; }}
.slate .pane.focused {{ border-color: {theme["accent"]}; }}
.slate .pane:only-child {{ border-color: transparent; }}
"""


def color(value):
    rgba = Gdk.RGBA()
    rgba.parse(value)
    return rgba


def button(icon, tooltip, callback):
    widget = Gtk.Button(icon_name=icon, tooltip_text=tooltip, focus_on_click=False,
                        valign=Gtk.Align.CENTER)
    widget.add_css_class("tool")
    widget.connect("clicked", lambda _: callback())
    return widget


class Session(Gtk.Box):
    def __init__(self, tab, directory):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL)
        self.tab = tab
        window = tab.window
        self.window = window
        self.directory = directory
        self.pid = None
        self.terminal = term = Vte.Terminal(hexpand=True, vexpand=True)
        term.set_font(Pango.FontDescription.from_string("Hack 11"))
        term.set_font_scale(window.scale)
        self.apply_theme(window.get_application().active_theme())
        term.set_cursor_blink_mode(Vte.CursorBlinkMode.OFF)
        term.set_scrollback_lines(20000)
        term.set_scroll_on_output(False)
        term.set_scroll_on_keystroke(True)
        term.set_audible_bell(False)
        term.set_mouse_autohide(True)
        term.set_allow_hyperlink(True)
        term.set_enable_sixel(True)
        term.set_word_char_exceptions("-./_~:")
        term.connect("child-exited", self.exited)
        term.connect("termprops-changed", self.update_title)
        menu = Gio.Menu()
        menu.append("Copy", "win.copy")
        menu.append("Paste", "win.paste")
        menu.append("Select all", "win.select-all")
        menu.append("Find", "win.find")
        self.menu = Gtk.PopoverMenu.new_from_model(menu)
        self.menu.set_parent(term)
        click = Gtk.GestureClick(button=3)
        click.connect("pressed", self.show_menu)
        term.add_controller(click)
        self.append(term)
        self.append(Gtk.Scrollbar(orientation=Gtk.Orientation.VERTICAL,
                                  adjustment=term.get_vadjustment()))
        term.connect("notify::has-focus", self.focus_changed)
        self.add_css_class("pane")
        self.cancellable = Gio.Cancellable()
        shell = os.environ.get("SHELL") or "/bin/bash"
        term.spawn_async(Vte.PtyFlags.DEFAULT, str(directory), [shell], None,
                         GLib.SpawnFlags.DEFAULT, None, None, -1,
                         self.cancellable, self.spawned, None)

    def apply_theme(self, theme):
        term = self.terminal
        term.set_colors(color(theme["foreground"]), color(theme["background"]),
                        [color(c) for c in theme["palette"]])
        term.set_color_cursor(color(theme["accent"]))
        term.set_color_cursor_foreground(color(theme["background"]))
        term.set_color_highlight(color(theme["highlight"]))

    def show_menu(self, gesture, count, x, y):
        point = Gdk.Rectangle()
        point.x, point.y = int(x), int(y)
        point.width = point.height = 1
        self.menu.set_pointing_to(point)
        self.menu.popup()

    def spawned(self, term, pid, error, *_):
        if error:
            if not self.cancellable.is_cancelled():
                term.feed(("Could not start shell: " + error.message + "\r\n").encode())
            return
        self.pid = pid

    def cwd(self):
        if self.pid:
            try:
                return Path(os.readlink(f"/proc/{self.pid}/cwd"))
            except OSError:
                pass
        return self.directory

    def focus_changed(self, term, _):
        if term.has_focus():
            self.tab.activate_pane(self)

    def update_title(self, *_):
        if self.tab.active is not self:
            return
        path = self.cwd()
        title = "~" if path == Path.home() else path.name or "/"
        self.tab.page.set_title(self.tab.custom_title or title)
        self.tab.page.set_tooltip(str(path))

    def busy(self):
        if not self.pid:
            return False
        try:
            return os.tcgetpgrp(self.terminal.get_pty().get_fd()) != self.pid
        except (AttributeError, OSError):
            return False

    def dispose_session(self):
        self.cancellable.cancel()
        self.menu.unparent()
        if self.pid and self.terminal.get_pty():
            self.terminal.get_pty().close()

    def exited(self, term, status):
        self.pid = None
        if self.get_parent():
            self.tab.remove_pane(self)


class TerminalTab(Gtk.Grid):
    def __init__(self, window, directory):
        super().__init__(column_homogeneous=True, row_homogeneous=True,
                         column_spacing=2, row_spacing=2)
        self.window = window
        self.custom_title = ""
        self.panes = []
        self.active = None
        self.page = window.tabs.append(self)
        self.add_pane(directory)

    def cwd(self):
        return self.active.cwd()

    def busy(self):
        return any(pane.busy() for pane in self.panes)

    def add_pane(self, directory):
        if len(self.panes) >= 4:
            return
        pane = Session(self, directory)
        self.panes.append(pane)
        self.layout_panes()
        self.activate_pane(pane)
        pane.terminal.grab_focus()

    def layout_panes(self):
        for pane in self.panes:
            if pane.get_parent():
                self.remove(pane)
        count = len(self.panes)
        for index, pane in enumerate(self.panes):
            span = 2 if count == 3 and index == 2 else 1
            self.attach(pane, index % 2, index // 2, span, 1)

    def activate_pane(self, pane):
        if self.active is pane:
            return
        if self.active:
            self.active.remove_css_class("focused")
        self.active = pane
        pane.add_css_class("focused")
        pane.update_title()
        self.window.update_split()

    def remove_pane(self, pane):
        if pane not in self.panes:
            return
        if len(self.panes) == 1:
            self.window.tabs.close_page(self.page)
            return
        previous = self.active
        self.panes.remove(pane)
        self.remove(pane)
        pane.dispose_session()
        self.layout_panes()
        self.activate_pane(previous if previous in self.panes else self.panes[-1])
        if self.window.tabs.get_selected_page() == self.page:
            self.active.terminal.grab_focus()
        self.window.update_split()


class SavedFolders(Gtk.MenuButton):
    def __init__(self, window):
        super().__init__(icon_name="folder-symbolic", valign=Gtk.Align.CENTER,
                         tooltip_text="Saved folders (Ctrl+Shift+O)")
        self.window = window
        self.add_css_class("tool")
        popover = Gtk.Popover()
        popover.add_css_class("folders")
        self.set_popover(popover)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        content.set_size_request(310, -1)
        popover.set_child(content)
        heading = Gtk.Label(label="Saved folders", xalign=0)
        heading.add_css_class("heading")
        content.append(heading)
        self.rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                    propagate_natural_height=True, max_content_height=300)
        scroll.set_child(self.rows)
        content.append(scroll)
        content.append(Gtk.Separator())
        self.save_here = Gtk.Button(label="Save current folder")
        self.save_here.connect("clicked", lambda _: self.save(self.current_folder()))
        content.append(self.save_here)
        choose = Gtk.Button(label="Choose folder to save…")
        choose.connect("clicked", self.choose_folder)
        content.append(choose)
        popover.connect("show", self.refresh)

    def current_folder(self):
        return self.window.tabs.get_selected_page().get_child().cwd()

    def refresh(self, *_):
        while child := self.rows.get_first_child():
            self.rows.remove(child)
        self.save_here.set_sensitive(self.current_folder() not in self.window.get_application().folders)
        for path in self.window.get_application().folders:
            row = Gtk.Box(spacing=4)
            label = Gtk.Label(label=path.name or "/", xalign=0, ellipsize=Pango.EllipsizeMode.END)
            label.add_css_class("heading")
            description = Gtk.Label(label=str(path), xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE)
            description.add_css_class("dim-label")
            description.add_css_class("caption")
            text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            text.append(label)
            text.append(description)
            launch = Gtk.Button(child=text, hexpand=True, tooltip_text=f"Open {path} in a new tab")
            launch.add_css_class("flat")
            launch.connect("clicked", lambda _, folder=path: self.open(folder))
            row.append(launch)
            row.append(button("list-remove-symbolic", f"Remove {path} from saved folders",
                              lambda folder=path: self.remove(folder)))
            self.rows.append(row)

    def open(self, path):
        self.popdown()
        if path.is_dir():
            self.window.new_tab(path)
        else:
            self.window.folder_error("Folder unavailable", str(path))

    def choose_folder(self, _):
        self.popdown()
        dialog = Gtk.FileDialog(title="Save a folder", accept_label="Save folder",
                                initial_folder=Gio.File.new_for_path(str(self.current_folder())))
        dialog.select_folder(self.window, None, self.chosen)

    def chosen(self, dialog, result):
        try:
            path = dialog.select_folder_finish(result).get_path()
        except GLib.Error as error:
            if not error.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                self.window.folder_error("Could not select folder", error.message)
            return
        if path:
            self.save(Path(path))
        else:
            self.window.folder_error("Choose a local folder", "Slate needs a local path to start a shell.")

    def save(self, path):
        self.popdown()
        folders = self.window.get_application().folders
        if path not in folders:
            self.window.save_folders([*folders, path])

    def remove(self, path):
        self.window.save_folders([folder for folder in self.window.get_application().folders if folder != path])
        self.refresh()


class ThemePicker(Gtk.MenuButton):
    def __init__(self, window):
        super().__init__(icon_name="color-select-symbolic", valign=Gtk.Align.START,
                         tooltip_text="Colors & themes")
        self.window = window
        self._syncing = False
        self.preset_buttons = {}
        self.color_buttons = {}
        self.add_css_class("tool")
        popover = Gtk.Popover()
        popover.add_css_class("folders")
        self.set_popover(popover)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        content.set_size_request(270, -1)
        popover.set_child(content)

        heading = Gtk.Label(label="★ Focus Favorites", xalign=0)
        heading.add_css_class("heading")
        content.append(heading)

        fav_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        for theme_id in FOCUS_FAVORITES:
            preset = THEMES[theme_id]
            row = Gtk.Box(spacing=8, valign=Gtk.Align.CENTER)
            swatch = Gtk.DrawingArea(content_width=22, content_height=22, valign=Gtk.Align.CENTER)
            swatch.set_draw_func(self._draw_swatch, (preset["background"], preset["accent"]))
            row.append(swatch)
            text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
            title = Gtk.Label(label=preset["name"], xalign=0)
            title.add_css_class("heading")
            subtitle = Gtk.Label(label=preset["subtitle"], xalign=0)
            subtitle.add_css_class("caption")
            text.append(title)
            text.append(subtitle)
            row.append(text)
            btn = Gtk.Button(child=row, focus_on_click=False)
            btn.add_css_class("flat")
            btn.add_css_class("theme-preset")
            btn.connect("clicked", lambda _, tid=theme_id: self.pick_preset(tid))
            self.preset_buttons[theme_id] = btn
            fav_box.append(btn)
        content.append(fav_box)

        content.append(Gtk.Separator())
        more_heading = Gtk.Label(label="More themes", xalign=0)
        more_heading.add_css_class("caption")
        content.append(more_heading)

        grid = Gtk.Grid(column_homogeneous=True, column_spacing=6, row_spacing=6)
        others = [(tid, p) for tid, p in THEMES.items() if tid not in FOCUS_FAVORITES]
        for index, (theme_id, preset) in enumerate(others):
            row = Gtk.Box(spacing=6, valign=Gtk.Align.CENTER)
            swatch = Gtk.DrawingArea(content_width=18, content_height=18, valign=Gtk.Align.CENTER)
            swatch.set_draw_func(self._draw_swatch, (preset["background"], preset["accent"]))
            row.append(swatch)
            row.append(Gtk.Label(label=preset["name"], xalign=0, hexpand=True))
            btn = Gtk.Button(child=row, focus_on_click=False)
            btn.add_css_class("flat")
            btn.add_css_class("theme-preset")
            btn.connect("clicked", lambda _, tid=theme_id: self.pick_preset(tid))
            self.preset_buttons[theme_id] = btn
            grid.attach(btn, index % 2, index // 2, 1, 1)
        content.append(grid)

        content.append(Gtk.Separator())
        custom_heading = Gtk.Label(label="Custom", xalign=0)
        custom_heading.add_css_class("caption")
        content.append(custom_heading)

        for key, label_text in (("background", "Background"), ("foreground", "Text"), ("accent", "Accent")):
            row = Gtk.Box(spacing=8)
            row.append(Gtk.Label(label=label_text, xalign=0, hexpand=True))
            picker = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False))
            picker.connect("notify::rgba", lambda btn, _, k=key: self.pick_custom(k, btn))
            self.color_buttons[key] = picker
            row.append(picker)
            content.append(row)

        self.reset_button = Gtk.Button(label="Reset custom colors")
        self.reset_button.connect("clicked", lambda _: self.reset_custom())
        content.append(self.reset_button)
        popover.connect("show", self.refresh)

    @staticmethod
    def _draw_swatch(area, cr, width, height, colors):
        bg_hex, accent_hex = colors
        r, g, b = (c / 255 for c in hex_to_rgb(bg_hex))
        cr.arc(width / 2, height / 2, min(width, height) / 2 - 1, 0, 6.2831853)
        cr.set_source_rgb(r, g, b)
        cr.fill()
        ar, ag, ab = (c / 255 for c in hex_to_rgb(accent_hex))
        cr.arc(width / 2, height / 2, min(width, height) / 2 - 1, -0.785, 2.356)
        cr.set_source_rgb(ar, ag, ab)
        cr.fill()
        cr.arc(width / 2, height / 2, min(width, height) / 2 - 1, 0, 6.2831853)
        cr.set_source_rgba(1, 1, 1, 0.25)
        cr.set_line_width(1)
        cr.stroke()

    def refresh(self, *_):
        app = self.window.get_application()
        theme = app.active_theme()
        self._syncing = True
        try:
            for theme_id, btn in self.preset_buttons.items():
                if theme_id == app.theme_id:
                    btn.add_css_class("selected")
                else:
                    btn.remove_css_class("selected")
            for key, picker in self.color_buttons.items():
                picker.set_rgba(color(theme[key]))
            self.reset_button.set_sensitive(bool(app.custom_colors))
        finally:
            self._syncing = False

    def pick_preset(self, theme_id):
        self.window.get_application().apply_theme(theme_id=theme_id, custom={})
        self.refresh()

    def pick_custom(self, key, picker):
        if self._syncing:
            return
        app = self.window.get_application()
        custom = {**app.custom_colors, key: rgba_to_hex(picker.get_rgba())}
        app.apply_theme(custom=custom)
        self.reset_button.set_sensitive(True)

    def reset_custom(self):
        self.window.get_application().apply_theme(custom={})
        self.refresh()


class TerminalWindow(Adw.ApplicationWindow):
    def __init__(self, app, directory):
        super().__init__(application=app, title="Slate Terminal", icon_name=APP_ID,
                         default_width=1160, default_height=700)
        self.add_css_class("slate")
        self.scale = 1.0
        self.tabs = Adw.TabView()
        self.tabs.connect("notify::selected-page", self.switched)
        self.tabs.connect("close-page", self.close_page)
        self.tabs.connect("page-detached", self.detached)
        self.tabs.connect("page-attached", self.add_tab_button)
        self.tabs.connect("page-reordered", self.reorder_tab)
        self.connect("close-request", self.close_window)
        self.confirmed_close = False

        toolbar = Adw.ToolbarView()
        header = Gtk.Box(spacing=6)
        header.add_css_class("terminal-header")
        handle = Gtk.WindowHandle(child=header)
        toolbar.add_top_bar(handle)
        header.append(self.build_window_controls())
        self.strip = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                                 max_children_per_line=8, column_spacing=4, row_spacing=4,
                                 hexpand=True, valign=Gtk.Align.CENTER)
        self.strip.add_css_class("tabs")
        header.append(self.strip)
        bar = Gtk.Box(spacing=6, valign=Gtk.Align.START, margin_top=6)
        add = button("list-add-symbolic", "New tab (Ctrl+Shift+T)", self.new_tab)
        add.add_css_class("add")
        bar.append(add)
        self.saved_folders = SavedFolders(self)
        bar.append(self.saved_folders)
        self.split_button = button("view-dual-symbolic", "Split pane (Ctrl+Shift+D)", self.split)
        bar.append(self.split_button)
        header.append(bar)
        self.overview = Adw.TabOverview(view=self.tabs, child=toolbar)
        self.set_content(self.overview)
        self.overview.connect("create-tab", lambda _: self.new_tab())
        header.append(button("view-grid-symbolic", "All tabs (Ctrl+Shift+L)", self.toggle_overview))
        header.append(button("zoom-out-symbolic", "Zoom out (Ctrl+-)", lambda: self.zoom(-0.1)))
        header.append(button("zoom-in-symbolic", "Zoom in (Ctrl++)", lambda: self.zoom(0.1)))
        self.theme_picker = ThemePicker(self)
        header.append(self.theme_picker)
        header.append(button("edit-find-symbolic", "Find (Ctrl+Shift+F)", self.toggle_find))
        control = bar.get_next_sibling()
        while control:
            control.set_valign(Gtk.Align.START)
            control.set_margin_top(6)
            control = control.get_next_sibling()
        self.find = Gtk.Box(spacing=6, visible=False)
        self.find.add_css_class("find")
        self.query = Gtk.Entry(hexpand=True, placeholder_text="Find in terminal")
        self.query.connect("changed", self.search)
        self.query.connect("activate", lambda _: self.match(True))
        self.find.append(self.query)
        self.find.append(button("go-up-symbolic", "Previous match", lambda: self.match(False)))
        self.find.append(button("go-down-symbolic", "Next match", lambda: self.match(True)))
        self.find.append(button("window-close-symbolic", "Close search (Esc)", self.toggle_find))
        toolbar.add_top_bar(self.find)
        toolbar.set_content(self.tabs)

        shortcuts = {
            "rename": (self.rename_tab, "F2"),
            "split": (self.split, "<Ctrl><Shift>d"),
            "close-pane": (self.close_pane, "<Ctrl><Shift>w"),
            "next-pane": (self.next_pane, "<Ctrl><Shift>p"),
            "overview": (self.toggle_overview, "<Ctrl><Shift>l"),
            "new-tab": (self.new_tab, "<Ctrl><Shift>t"),
            "folders": (self.saved_folders.popup, "<Ctrl><Shift>o"),

            "copy": (lambda: self.term.copy_clipboard_format(Vte.Format.TEXT), "<Ctrl><Shift>c"),
            "paste": (lambda: self.term.paste_clipboard(), "<Ctrl><Shift>v"),
            "select-all": (lambda: self.term.select_all(), "<Ctrl><Shift>a"),
            "find": (self.toggle_find, "<Ctrl><Shift>f"),
            "zoom-in": (lambda: self.zoom(0.1), "<Ctrl>plus", "<Ctrl>equal", "<Ctrl>KP_Add"),
            "zoom-out": (lambda: self.zoom(-0.1), "<Ctrl>minus", "<Ctrl>KP_Subtract"),
            "zoom-reset": (lambda: self.zoom(0), "<Ctrl>0"),
            "fullscreen": (self.toggle_fullscreen, "F11"),
        }
        for name, (callback, *keys) in shortcuts.items():
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda _a, _p, fn=callback: fn())
            self.add_action(action)
            app.set_accels_for_action("win." + name, keys)
        keyboard = Gtk.EventControllerKey()
        keyboard.connect("key-pressed", self.key_pressed)
        self.query.add_controller(keyboard)
        self.new_tab(directory)

    @property
    def term(self):
        return self.tabs.get_selected_page().get_child().active.terminal

    def build_window_controls(self):
        controls = Gtk.Box(spacing=8, valign=Gtk.Align.START, margin_top=6)
        controls.add_css_class("traffic-lights")

        def dot(kind, glyph, tooltip, callback):
            label = Gtk.Label(label=glyph)
            btn = Gtk.Button(child=label, tooltip_text=tooltip,
                             focus_on_click=False, valign=Gtk.Align.CENTER)
            btn.add_css_class("traffic-dot")
            btn.add_css_class(kind)
            btn.connect("clicked", lambda _: callback())
            return btn

        controls.append(dot("close", "×", "Close", self.close))
        controls.append(dot("minimize", "−", "Minimize", self.minimize))
        self.maximize_button = dot("maximize", "+", "Maximize", self.toggle_maximize)
        controls.append(self.maximize_button)
        self.connect("notify::maximized", self.update_maximize_button)
        return controls

    def toggle_maximize(self):
        self.unmaximize() if self.is_maximized() else self.maximize()

    def update_maximize_button(self, *_):
        self.maximize_button.set_tooltip_text("Restore" if self.is_maximized() else "Maximize")

    def update_split(self):
        page = self.tabs.get_selected_page()
        if page:
            self.split_button.set_sensitive(len(page.get_child().panes) < 4)

    def split(self):
        tab = self.tabs.get_selected_page().get_child()
        tab.add_pane(tab.cwd())

    def next_pane(self):
        tab = self.tabs.get_selected_page().get_child()
        index = tab.panes.index(tab.active)
        tab.panes[(index + 1) % len(tab.panes)].terminal.grab_focus()

    def close_pane(self):
        tab = self.tabs.get_selected_page().get_child()
        pane = tab.active
        if pane.busy():
            self.confirm(lambda accepted: tab.remove_pane(pane) if accepted else None)
        else:
            tab.remove_pane(pane)

    def sessions(self):
        for position in range(self.tabs.get_n_pages()):
            yield self.tabs.get_nth_page(position).get_child()

    def folder_error(self, title, message):
        dialog = Adw.AlertDialog(heading=title, body=message)
        dialog.add_response("ok", "OK")
        dialog.present(self)

    def save_folders(self, folders):
        try:
            FOLDERS_FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            data = json.dumps([str(path) for path in folders], indent=2) + "\n"
            GLib.file_set_contents_full(str(FOLDERS_FILE), data.encode(),
                                        GLib.FileSetContentsFlags.CONSISTENT, 0o600)
        except (GLib.Error, OSError) as error:
            self.folder_error("Could not save folders", str(error))
            return
        self.get_application().folders = folders

    def new_tab(self, directory=None):
        if directory is None:
            directory = self.tabs.get_selected_page().get_child().cwd()
        session = TerminalTab(self, directory)
        self.tabs.set_selected_page(session.page)
        session.active.terminal.grab_focus()
        return session.page

    def toggle_overview(self):
        self.overview.set_open(not self.overview.get_open())

    def rename_tab(self):
        tab = self.tabs.get_selected_page().get_child()
        dialog = Adw.AlertDialog(heading="Rename tab", body="Leave blank to use the folder name.")
        entry = Gtk.Entry(text=tab.custom_title, activates_default=True, max_length=80)
        dialog.set_extra_child(entry)
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("save", "Save")
        dialog.set_default_response("save")
        dialog.set_close_response("cancel")
        dialog.set_response_appearance("save", Adw.ResponseAppearance.SUGGESTED)

        def finish(source, result):
            if source.choose_finish(result) == "save":
                tab.custom_title = entry.get_text().strip()
                tab.active.update_title()

        dialog.choose(self, None, finish)
        entry.grab_focus()

    def add_tab_button(self, tabs, page, position):
        row = Gtk.Box(spacing=2)
        row.add_css_class("terminal-tab")
        label = Gtk.Label(ellipsize=Pango.EllipsizeMode.END, width_chars=5)
        page.bind_property("title", label, "label", GObject.BindingFlags.SYNC_CREATE)
        page.bind_property("tooltip", row, "tooltip-text", GObject.BindingFlags.SYNC_CREATE)
        select = Gtk.Button(child=label, hexpand=True, focus_on_click=False)
        select.connect("clicked", lambda _: tabs.set_selected_page(page))
        rename = Gtk.GestureClick(button=1)
        rename.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)

        def on_double_click(gesture, count, x, y):
            if count == 2:
                gesture.set_state(Gtk.EventSequenceState.CLAIMED)
                tabs.set_selected_page(page)
                self.rename_tab()

        rename.connect("pressed", on_double_click)
        select.add_controller(rename)
        row.append(select)
        row.append(button("window-close-symbolic", "Close tab", lambda: tabs.close_page(page)))
        page.get_child().tab_button = row
        self.strip.insert(row, position)
        if page == tabs.get_selected_page():
            row.add_css_class("active")

    def reorder_tab(self, tabs, page, position):
        row = page.get_child().tab_button
        self.strip.remove(row.get_parent())
        self.strip.insert(row, position)

    def switched(self, *_):
        if not self.tabs.get_selected_page():
            return
        for session in self.sessions():
            if session == self.tabs.get_selected_page().get_child():
                session.tab_button.add_css_class("active")
            else:
                session.tab_button.remove_css_class("active")
        self.find.set_visible(False)
        self.query.set_text("")
        self.update_split()
        if self.tabs.get_selected_page().get_child().active:
            self.term.grab_focus()

    def detached(self, tabs, page, position):
        session = page.get_child()
        self.strip.remove(session.tab_button.get_parent())
        for pane in session.panes:
            pane.dispose_session()
        if not tabs.get_n_pages():
            self.close()

    def confirm(self, callback):
        dialog = Adw.AlertDialog(heading="Close running commands?",
                                 body="Closing the terminal will end the running commands.")
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("close", "Close")
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.set_response_appearance("close", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.choose(self, None, lambda d, result: callback(d.choose_finish(result) == "close"))

    def close_page(self, tabs, page):
        if page.get_child().busy():
            self.confirm(lambda accepted: tabs.close_page_finish(page, accepted))
        else:
            tabs.close_page_finish(page, True)
        return True

    def close_window(self, *_):
        if self.confirmed_close or not any(s.busy() for s in self.sessions()):
            return False

        def finish(accepted):
            if accepted:
                self.confirmed_close = True
                self.close()

        self.confirm(finish)
        return True

    def zoom(self, delta):
        self.scale = min(2.5, max(0.6, round(self.scale + delta, 1))) if delta else 1.0
        for session in self.sessions():
            for pane in session.panes:
                pane.terminal.set_font_scale(self.scale)

    def toggle_fullscreen(self):
        self.unfullscreen() if self.is_fullscreen() else self.fullscreen()

    def toggle_find(self):
        self.find.set_visible(not self.find.get_visible())
        if self.find.get_visible():
            self.query.grab_focus()
            self.query.select_region(0, -1)
        else:
            self.query.set_text("")
            self.term.grab_focus()

    def key_pressed(self, controller, key, code, modifiers):
        if key == Gdk.KEY_Escape:
            self.toggle_find()
            return True
        if key == Gdk.KEY_Return and modifiers & Gdk.ModifierType.SHIFT_MASK:
            self.match(False)
            return True
        return False

    def search(self, entry):
        text = entry.get_text()
        entry.remove_css_class("error")
        if not text:
            self.term.search_set_regex(None, 0)
            return
        pattern = GLib.regex_escape_string(text, -1)
        regex = Vte.Regex.new_for_search(pattern, -1, Vte.REGEX_FLAGS_DEFAULT | PCRE2_MULTILINE)
        self.term.search_set_regex(regex, 0)
        self.term.search_set_wrap_around(True)
        self.match(False)

    def match(self, forward):
        if self.query.get_text():
            found = self.term.search_find_next() if forward else self.term.search_find_previous()
            if found:
                self.query.remove_css_class("error")
            else:
                self.query.add_css_class("error")


class Slate(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.folders = []
        self.folder_read_error = None
        self.theme_id = "slate"
        self.custom_colors = {}
        self.theme_provider = None
        try:
            paths = json.loads(FOLDERS_FILE.read_text())
            if not isinstance(paths, list) or not all(isinstance(p, str) and Path(p).is_absolute() for p in paths):
                raise ValueError("Expected a list of absolute folder paths.")
            self.folders = list(dict.fromkeys(Path(p) for p in paths))
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as error:
            self.folder_read_error = str(error)
        try:
            saved = json.loads(THEME_FILE.read_text())
            if isinstance(saved, dict):
                if saved.get("theme") in THEMES:
                    self.theme_id = saved["theme"]
                custom = saved.get("custom")
                if isinstance(custom, dict):
                    self.custom_colors = {
                        k: v for k, v in custom.items()
                        if k in ("background", "foreground", "accent") and valid_hex(v)
                    }
        except (FileNotFoundError, OSError, ValueError):
            pass

    def active_theme(self):
        return resolve_theme(self.theme_id, self.custom_colors)

    def apply_theme(self, theme_id=None, custom=None, save=True):
        if theme_id is not None and theme_id in THEMES:
            self.theme_id = theme_id
        if custom is not None:
            self.custom_colors = {
                k: v for k, v in custom.items()
                if k in ("background", "foreground", "accent") and valid_hex(v)
            }
        theme = self.active_theme()
        self.get_style_manager().set_color_scheme(
            Adw.ColorScheme.FORCE_LIGHT if theme["light"] else Adw.ColorScheme.FORCE_DARK)
        if self.theme_provider:
            self.theme_provider.load_from_string(theme_css(theme))
        for window in self.get_windows():
            if isinstance(window, TerminalWindow):
                for session in window.sessions():
                    for pane in session.panes:
                        pane.apply_theme(theme)
        if save:
            try:
                THEME_FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                payload = {"theme": self.theme_id, "custom": self.custom_colors}
                data = json.dumps(payload, indent=2) + "\n"
                GLib.file_set_contents_full(str(THEME_FILE), data.encode(),
                                            GLib.FileSetContentsFlags.CONSISTENT, 0o600)
            except (GLib.Error, OSError):
                pass

    def do_startup(self):
        Adw.Application.do_startup(self)
        Gtk.Window.set_default_icon_name(APP_ID)
        css = Gtk.CssProvider()
        css.load_from_path(str(Path(__file__).with_name("slate.css")))
        display = Gdk.Display.get_default()
        Gtk.StyleContext.add_provider_for_display(
            display, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.theme_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(
            display, self.theme_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        self.apply_theme(save=False)

    def do_command_line(self, command):
        arguments = command.get_arguments()
        directory = Path(command.get_cwd() or Path.home())
        if len(arguments) > 1:
            directory = (directory / arguments[1]).resolve()
        if not directory.is_dir():
            return 1
        window = TerminalWindow(self, directory)
        window.present()
        if self.folder_read_error:
            window.folder_error("Could not read saved folders", self.folder_read_error)
        return 0


if __name__ == "__main__":
    sys.exit(Slate().run(sys.argv))
