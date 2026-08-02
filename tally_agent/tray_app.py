import os
import sys
import io
import time
import threading
import datetime
import winreg

if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

from PIL import Image, ImageDraw
import pystray
from plyer import notification

# Ensure agent directory is in path
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)


from config import (
    APP_NAME, APP_VERSION, OFFLINE_CHECK_INTERVAL,
    SYNC_INTERVAL_SECONDS, POST_OPEN_WARMUP_DELAY, AUTO_SYNC_ENABLED
)

from sync_engine import is_tally_running, run_agent_sync

class TallySyncTrayApp:
    def __init__(self):
        self.icon = None
        self.running = True
        self.is_syncing = False
        self.last_sync_time = None
        self.last_sync_status = "Not synced yet"
        self.tally_was_online = False
        self.current_state = "OFFLINE" # "OFFLINE", "SYNCING", "SYNCED"

        # Pre-generate status icons
        self.icons = {
            "OFFLINE": self._create_circle_icon("#EF4444"), # Red
            "SYNCING": self._create_circle_icon("#F59E0B"), # Yellow
            "SYNCED": self._create_circle_icon("#10B981")   # Green
        }

    def _create_circle_icon(self, color_hex: str, size: int = 64) -> Image.Image:
        """Generates a smooth colored status circle icon for system tray."""
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        # Outer border ring
        draw.ellipse((4, 4, size - 4, size - 4), fill="#1E293B")
        # Inner colored circle
        draw.ellipse((10, 10, size - 10, size - 10), fill=color_hex)
        return img

    def send_toast(self, title: str, message: str):
        """Displays a native system notification."""
        try:
            if self.icon and hasattr(self.icon, "notify"):
                self.icon.notify(message, title)
                return
        except Exception:
            pass

        try:
            notification.notify(
                title=title,
                message=message,
                app_name=APP_NAME,
                timeout=3
            )
        except Exception as e:
            print(f"[Toast Error] {e}")


    def update_tray_state(self, state: str, tooltip_msg: str = None):
        """Updates the system tray icon color and tooltip text."""
        self.current_state = state
        if self.icon:
            self.icon.icon = self.icons.get(state, self.icons["OFFLINE"])
            if tooltip_msg:
                self.icon.title = f"{APP_NAME}: {tooltip_msg}"

    def run_sync_task(self, is_manual: bool = False):
        """Runs the sync process in a thread to prevent blocking the UI."""
        if self.is_syncing:
            return

        self.is_syncing = True
        self.update_tray_state("SYNCING", "Syncing data from Tally...")

        if is_manual:
            self.send_toast("TallySync", "Manual synchronization started...")

        def _worker():
            try:
                res = run_agent_sync()
                if res.get("success"):
                    self.last_sync_time = datetime.datetime.now()
                    time_str = self.last_sync_time.strftime("%I:%M %p")
                    self.last_sync_status = f"Synced at {time_str}"
                    self.update_tray_state("SYNCED", f"Synced ({time_str})")
                    self.send_toast("TallySync Success", f"All companies synchronized with cloud at {time_str}.")
                else:
                    reason = res.get("reason", "Unknown error")
                    self.last_sync_status = f"Failed: {reason}"
                    self.update_tray_state("OFFLINE", f"Sync failed: {reason}")
                    self.send_toast("TallySync Warning", f"Sync failed: {reason}")
            except Exception as e:
                self.last_sync_status = f"Error: {e}"
                self.update_tray_state("OFFLINE", f"Error: {e}")
                self.send_toast("TallySync Error", f"Unexpected error: {e}")
            finally:
                self.is_syncing = False

        threading.Thread(target=_worker, daemon=True).start()

    def watcher_loop(self):
        """Background thread that monitors Tally Prime state on localhost:9000."""
        print("[Watcher Thread] Started monitoring Tally Prime on port 9000...")
        last_auto_sync_time = 0

        while self.running:
            try:
                tally_online = is_tally_running()

                if tally_online:
                    if not self.tally_was_online:
                        # Tally was just opened
                        print("[Watcher] Tally Prime detected OPEN!")
                        self.tally_was_online = True
                        if AUTO_SYNC_ENABLED:
                            self.send_toast("Tally Prime Detected", "Tally is active. Initializing cloud sync...")
                            time.sleep(POST_OPEN_WARMUP_DELAY)
                            self.run_sync_task(is_manual=False)
                        last_auto_sync_time = time.time()
                    else:
                        # Tally stays open — check if 10-minute sync interval elapsed
                        if AUTO_SYNC_ENABLED and (time.time() - last_auto_sync_time >= SYNC_INTERVAL_SECONDS):
                            print("[Watcher] Periodic sync interval reached. Triggering re-sync...")
                            self.run_sync_task(is_manual=False)
                            last_auto_sync_time = time.time()
                        elif not self.is_syncing and self.current_state != "SYNCED":
                            self.update_tray_state("SYNCED", f"Active ({self.last_sync_status})")

                else:
                    if self.tally_was_online:
                        # Tally was just closed
                        print("[Watcher] Tally Prime detected CLOSED.")
                        self.tally_was_online = False
                        self.update_tray_state("OFFLINE", "Tally closed")
                        self.send_toast("Tally Prime Closed", f"Tally closed. {self.last_sync_status}")
                    elif not self.is_syncing:
                        self.update_tray_state("OFFLINE", "Tally closed (waiting for Tally Prime)")

            except Exception as e:
                print(f"[Watcher Error] {e}")

            time.sleep(OFFLINE_CHECK_INTERVAL)

    def is_autostart_enabled(self) -> bool:
        """Checks Windows Registry to see if auto-start on boot is enabled."""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0, winreg.KEY_READ
            )
            val, _ = winreg.QueryValueEx(key, APP_NAME)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            return False
        except Exception:
            return False

    def toggle_autostart(self, icon, item):
        """Enables or disables auto-start on Windows boot via registry."""
        currently_enabled = self.is_autostart_enabled()
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_SET_VALUE
        )
        try:
            if currently_enabled:
                winreg.DeleteValue(key, APP_NAME)
                self.send_toast(APP_NAME, "Auto-start on Windows boot disabled.")
            else:
                exe_path = os.path.abspath(sys.argv[0])
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{exe_path}"')
                self.send_toast(APP_NAME, "Auto-start on Windows boot enabled!")
        except Exception as e:
            print(f"[Autostart Error] {e}")
        finally:
            winreg.CloseKey(key)

    def create_menu(self):
        """Constructs the right-click context menu for system tray icon."""
        return pystray.Menu(
            pystray.MenuItem(f"{APP_NAME} v{APP_VERSION}", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda text: f"Status: {self.last_sync_status}", None, enabled=False),
            pystray.MenuItem("Sync Now", lambda icon, item: self.run_sync_task(is_manual=True)),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Start with Windows",
                self.toggle_autostart,
                checked=lambda item: self.is_autostart_enabled()
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Exit", self.on_exit)
        )

    def on_exit(self, icon, item):
        """Clean shutdown handler."""
        print("[TallySync App] Shutting down...")
        self.running = False
        if self.icon:
            self.icon.stop()

    def start(self):
        """Launches the system tray app and starts background watcher thread."""
        print(f"Starting {APP_NAME} v{APP_VERSION} System Tray Agent...")

        # Start watcher thread
        watcher_thread = threading.Thread(target=self.watcher_loop, daemon=True)
        watcher_thread.start()

        # Create tray icon
        self.icon = pystray.Icon(
            APP_NAME,
            self.icons["OFFLINE"],
            title=f"{APP_NAME}: Waiting for Tally Prime...",
            menu=self.create_menu()
        )

        # Run pystray main loop (blocking main thread)
        self.icon.run()

if __name__ == "__main__":
    try:
        app = TallySyncTrayApp()
        app.start()
    except Exception as e:
        import traceback
        err_path = os.path.join(AGENT_DIR, "error.log")
        with open(err_path, "w") as f:
            traceback.print_exc(file=f)

