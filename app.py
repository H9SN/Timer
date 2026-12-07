import webview
import os
import sys
import traceback
import logging


def get_base_path():
    if getattr(sys, 'frozen', False):
        if hasattr(sys, '_MEIPASS'):
            return sys._MEIPASS
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_log_path():
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, 'fox_error.log')


LOG_PATH = get_log_path()


def setup_logging():
    try:
        logging.basicConfig(
            filename=LOG_PATH, level=logging.DEBUG,
            format='%(asctime)s [%(levelname)s] %(message)s', force=True,
        )
    except Exception:
        pass


def show_error(msg):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, str(msg), "FOX CLOCK - Error", 0x10)
    except Exception:
        pass


def pick_gui():
    try:
        import platform
        if int(platform.version().split('.')[0]) < 10:
            return 'mshtml'
    except Exception:
        pass
    return None


# ============ TASKBAR CONTROLLER ============
class TaskbarController:
    ABM_SETSTATE = 0x0000000A
    ABM_GETSTATE = 0x00000004
    ABS_AUTOHIDE = 0x00000001
    ABS_ALWAYSONTOP = 0x00000002

    def __init__(self):
        self.original_state = None
        self.tray_hwnd = None
        self.available = False
        try:
            import ctypes
            from ctypes import wintypes
            self.ctypes = ctypes
            self.wintypes = wintypes

            class APPBARDATA(ctypes.Structure):
                _fields_ = [
                    ("cbSize", wintypes.DWORD),
                    ("hWnd", wintypes.HWND),
                    ("uCallbackMessage", wintypes.UINT),
                    ("uEdge", wintypes.UINT),
                    ("rc", wintypes.RECT),
                    ("lParam", ctypes.c_long),
                ]
            self.APPBARDATA = APPBARDATA
            user32 = ctypes.windll.user32
            self.shell32 = ctypes.windll.shell32
            self.tray_hwnd = user32.FindWindowW("Shell_TrayWnd", None)
            if self.tray_hwnd:
                self.available = True
                self.original_state = self._get_state()
                logging.info("Taskbar found, original state: 0x%X",
                             self.original_state or 0)
        except Exception as e:
            logging.error("TaskbarController init failed: %s", e)

    def _get_state(self):
        abd = self.APPBARDATA()
        abd.cbSize = self.ctypes.sizeof(self.APPBARDATA)
        self.shell32.SHAppBarMessage(self.ABM_GETSTATE, self.ctypes.byref(abd))
        return abd.lParam

    def _set_state(self, state):
        abd = self.APPBARDATA()
        abd.cbSize = self.ctypes.sizeof(self.APPBARDATA)
        abd.hWnd = self.tray_hwnd
        abd.lParam = state
        self.shell32.SHAppBarMessage(self.ABM_SETSTATE, self.ctypes.byref(abd))

    def enable_autohide(self):
        if not self.available:
            return False
        try:
            self._set_state(self.ABS_AUTOHIDE)
            logging.info("Taskbar auto-hide ON")
            return True
        except Exception as e:
            logging.error("enable_autohide failed: %s", e)
            return False

    def restore(self):
        if not self.available or self.original_state is None:
            return False
        try:
            self._set_state(self.original_state)
            logging.info("Taskbar restored to 0x%X", self.original_state)
            return True
        except Exception as e:
            logging.error("restore failed: %s", e)
            return False


# ============ API ============
class Api:
    def __init__(self):
        self.is_fullscreen = False
        self.taskbar = TaskbarController()

    def toggle_fullscreen(self):
        try:
            window = webview.windows[0]
            if self.is_fullscreen:
                self.taskbar.restore()
                window.toggle_fullscreen()
                self.is_fullscreen = False
                logging.info("Exited fullscreen")
            else:
                window.toggle_fullscreen()
                self.taskbar.enable_autohide()
                self.is_fullscreen = True
                logging.info("Entered fullscreen")
            return {"fullscreen": self.is_fullscreen}
        except Exception as e:
            logging.error("toggle_fullscreen failed: %s", e)
            return {"fullscreen": self.is_fullscreen, "error": str(e)}


# ============ MAIN ============
def main():
    setup_logging()
    logging.info("FOX CLOCK starting (windowed mode)")

    base = get_base_path()
    html_path = os.path.join(base, 'index.html')
    logging.info("HTML: %s (exists=%s)", html_path, os.path.exists(html_path))

    if not os.path.exists(html_path):
        show_error("index.html not found!\n\n" + html_path)
        return

    api = Api()
    gui = pick_gui()

    try:
        webview.create_window(
            title='FOX CLOCK',
            url=html_path,
            width=900,
            height=350,
            resizable=True,
            fullscreen=False,
            text_select=False,
            js_api=api,
        )
        webview.start(gui=gui)
    except Exception as e:
        logging.error("webview failed: %s", e)
        logging.error(traceback.format_exc())
        show_error("Failed to open window:\n\n" + str(e))
    finally:
        try:
            api.taskbar.restore()
        except Exception:
            pass


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        try:
            logging.error("Fatal: %s", e)
            logging.error(traceback.format_exc())
        except Exception:
            pass
        show_error("FOX CLOCK crashed:\n\n" + str(e))
