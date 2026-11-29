#!/usr/bin/env python3
"""Main application entry point for a GTK 4.0 GNOME desktop application."""

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, Gio


class MyApp(Adw.Application):
    """The main application class."""

    def __init__(self):
        super().__init__(
            application_id="com.example.gtk4app",
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )

        # Connect signals
        self.connect("activate", lambda *w: self.on_activate())
        self.connect("startup", lambda *w: self.on_startup())
        self.connect("shutdown", lambda *w: self.on_shutdown())

    def on_startup(self):
        """Called on application startup - build actions and menus."""
        # About action
        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self.on_about_activate)
        self.add_action(about_action)

        # Preferences action
        prefs_action = Gio.SimpleAction.new("preferences", None)
        prefs_action.connect("activate", self.on_preferences_activate)
        self.add_action(prefs_action)

    def on_activate(self):
        """Called when application is activated - create the main window."""
        win = self.props.active_window
        if not win:
            win = MyWindow(application=self)
            win.present()

    def on_about_activate(self, widget, data=None):
        """Show the about dialog."""
        about_dialog = Adw.AboutDialog()
        about_dialog.set_application_name("GTK4 Demo App")
        about_dialog.set_version("1.0.0")
        about_dialog.set_authors(["Your Name"])
        about_dialog.set_website("https://example.com", "Website")
        about_dialog.present()

    def on_preferences_activate(self, widget, data=None):
        """Open preferences dialog using GSettings."""
        # Create a simple preferences window
        prefs_window = Adw.PreferencesWindow()
        prefs_window.set_application(self)
        prefs_window.set_title("Einstellungen")
        prefs_window.present()

    def on_shutdown(self):
        """Called on application shutdown."""
        pass


class MyWindow(Gtk.Window):
    """The main application window."""

    def __init__(self, application):
        super().__init__(application=application, title="GTK4 Demo")
        self.set_default_size(800, 600)

        # Set up the main content area using libadwaita
        self.setup_ui()

    def setup_ui(self):
        """Set up the user interface."""
        # Main vertical box
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(12)
        box.set_margin_end(12)
        self.set_child(box)

        # Header bar
        header_bar = Adw.HeaderBar()
        header_bar.set_title_widget(Gtk.Label(label="GTK 4 Demo"))
        self.set_titlebar(header_bar)

        # Toolbar
        toolbar = Gtk.ToolBar()
        toolbar.set_toolbar_style(Gtk.ToolbarStyle.BOTH_HORIZONTAL)
        box.append(toolbar)

        # File menu action via toolbar
        new_action = Gio.SimpleAction.new("new", None)
        new_action.connect("activate", self.on_new_activate)
        self.add_action(new_action)

        new_tool_button = Gtk.ToolButton.newfrom_resource("/actions/new", None)
        new_tool_button.set_action_name("app.new")
        toolbar.insert(tool_item=new_tool_button, before=None)

        # Content label
        label = Gtk.Label()
        label.set_label(
            "Willkommen bei GTK 4.0!\n\n"
            "Dies ist ein Grundgerüst für GNOME Desktop Anwendungen.\n"
            "Verwenden Sie libadwaita für native Widgets und adaptive Layouts."
        )
        label.set_wrap(True)
        label.set_xalign(0.5)
        label.set_yalign(0.5)
        box.append(label)

        # Status bar
        status_bar = Gtk.StatusBar()
        box.append(status_bar)

    def on_new_activate(self, widget, data=None):
        """Handle new file action."""
        label = Gtk.Label(label="Neues Dokument")
        self.append(label)


def main():
    """Main entry point."""
    app = MyApp()
    app.run()


if __name__ == "__main__":
    main()