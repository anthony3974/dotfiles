#!/usr/bin/env python3
"""Pop-up calendar for polybar's date module.

Run once to open it next to the mouse. A click anywhere outside it, Escape,
Super or running it again closes it.

It works like a menu: an override-redirect window (i3 leaves it alone) that
grabs the mouse and keyboard, so it sees the clicks made elsewhere.
"""
import os
import re
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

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


def themed_css():
    """CSS with the green swapped for `primary` from the bar's config.ini."""
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "config.ini")
    with open(path, encoding="utf-8") as f:
        found = re.search(r"^primary\s*=\s*(#[0-9A-Fa-f]{6})", f.read(), re.M)
    return CSS.replace(b"#7EF074", found[1].encode()) if found else CSS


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
        provider.load_from_data(themed_css())
        screen = Gdk.Screen.get_default()
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_USER)

        win = Gtk.Window(type=Gtk.WindowType.POPUP, title="Calendar")
        self.add_window(win)

        cal = Gtk.Calendar()
        cal.set_display_options(Gtk.CalendarDisplayOptions.SHOW_HEADING
                                | Gtk.CalendarDisplayOptions.SHOW_DAY_NAMES)
        win.add(cal)
        win.connect("key-press-event", self.on_key)
        win.connect("button-press-event", self.on_click)
        win.connect("grab-broken-event", lambda *_: self.quit())
        self.window = win

        cal.show()
        x, y = self.position(cal)
        win.move(x, y)
        win.show()
        self.tries = 0
        if not self.grab():
            GLib.timeout_add(50, lambda: not self.grab())

    def grab(self):
        """Grab input. Can fail briefly while the bar still holds the click."""
        window = self.window.get_window()
        seat = window.get_display().get_default_seat()
        status = seat.grab(window, Gdk.SeatCapabilities.ALL, True,
                           None, None, None)
        if status == Gdk.GrabStatus.SUCCESS:
            return True
        self.tries += 1
        if self.tries > 40:  # never leave a popup that can't be dismissed
            self.quit()
            return True
        return False

    def on_click(self, window, event):
        _, left, top = window.get_window().get_origin()
        size = window.get_allocation()
        if not (left <= event.x_root < left + size.width
                and top <= event.y_root < top + size.height):
            self.quit()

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
        # Super closes too, so i3 shortcuts work straight away
        if event.keyval in (Gdk.KEY_Escape, Gdk.KEY_Super_L, Gdk.KEY_Super_R):
            self.quit()


if __name__ == "__main__":
    sys.exit(Calendar().run(None))
