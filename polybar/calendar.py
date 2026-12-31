#!/usr/bin/env python3
"""Pop-up calendar for polybar's date module.

Run once to open it next to the mouse, run again (click the date again) or
press Escape to close it.
"""
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, Gtk  # noqa: E402

GAP = 30  # keeps the popup clear of the bar

CSS = b"""
window { background: #000000; border: 1px solid #4264C2; }
calendar {
    background: #000000;
    color: #E6E6DA;
    border: none;
    padding: 6px;
    font-family: monospace;
    font-size: 13pt;
}
calendar.header { color: #7EF074; border: none; }
calendar.button { color: #7EF074; background: transparent; }
calendar.highlight { color: #7EF074; }
calendar:selected { background: #4264C2; color: #ffffff; border-radius: 3px; }
calendar:indeterminate { color: #707880; }
"""


class Calendar(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="local.polybar.calendar",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.window = None

    # A second launch activates the running instance, which closes it.
    def do_activate(self):
        if self.window:
            self.quit()
            return

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        screen = Gdk.Screen.get_default()
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_USER)

        win = Gtk.ApplicationWindow(application=self, title="Calendar")
        win.set_decorated(False)
        win.set_resizable(False)
        win.set_type_hint(Gdk.WindowTypeHint.DIALOG)  # i3 floats dialogs
        win.set_skip_taskbar_hint(True)
        win.set_keep_above(True)
        win.stick()

        cal = Gtk.Calendar()
        cal.set_display_options(Gtk.CalendarDisplayOptions.SHOW_HEADING
                                | Gtk.CalendarDisplayOptions.SHOW_DAY_NAMES)
        win.add(cal)
        win.connect("key-press-event", self.on_key)
        self.window = win

        cal.show()
        x, y = self.position(cal)
        win.move(x, y)
        win.show()
        win.move(x, y)
        win.present()

    def position(self, child):
        """Below the mouse for a top bar, above it for a bottom bar."""
        display = Gdk.Display.get_default()
        _, px, py = display.get_default_seat().get_pointer().get_position()
        area = display.get_monitor_at_point(px, py).get_geometry()
        size = child.get_preferred_size()[1]
        width, height = size.width + 2, size.height + 2  # window border
        x = max(area.x, min(px - width // 2, area.x + area.width - width))
        if py < area.y + area.height // 2:
            y = area.y + GAP
        else:
            y = area.y + area.height - height - GAP
        return x, y

    def on_key(self, _window, event):
        if event.keyval == Gdk.KEY_Escape:
            self.quit()


if __name__ == "__main__":
    sys.exit(Calendar().run(None))
