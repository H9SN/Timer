import webview
import os
import sys
import traceback
import logging


def get_base_path():
    """المسار الصحيح للملفات المضمنة داخل EXE"""
    if getattr(sys, 'frozen', False):
        # PyInstaller --onefile: الملفات تُستخرج إلى مجلد مؤقت
        if hasattr(sys, '_MEIPASS'):
            return sys._MEIPASS
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_log_path():
    # نضع السجل بجانب EXE وليس داخل المجلد المؤقت
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, 'fox_error.log')


LOG_PATH = get_log_path()


def setup_logging():
    try:
        logging.basicConfig(
            filename=LOG_PATH,
            level=logging.DEBUG,
            format='%(asctime)s [%(levelname)s] %(message)s',
            force=True,
        )
    except Exception:
        pass


def show_error(msg):
    """إظهار نافذة خطأ حتى في وضع --windowed"""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, str(msg), "FOX CLOCK - Error", 0x10)
    except Exception:
        pass


def pick_gui():
    """Windows 7/8/8.1 لا يدعم WebView2 → استخدم mshtml"""
    try:
        import platform
        major = int(platform.version().split('.')[0])
        if major < 10:
            return 'mshtml'
    except Exception:
        pass
    return None  # الافتراضي (edgechromium)


def main():
    setup_logging()
    logging.info("=" * 60)
    logging.info("FOX CLOCK starting")
    logging.info("Python: %s", sys.version)
    logging.info("Frozen: %s", getattr(sys, 'frozen', False))
    logging.info("sys.executable: %s", sys.executable)
    logging.info("_MEIPASS: %s", getattr(sys, '_MEIPASS', 'N/A'))

    base = get_base_path()
    logging.info("Base path: %s", base)

    try:
        logging.info("Files in base: %s", os.listdir(base))
    except Exception as e:
        logging.error("Cannot list base: %s", e)

    html_path = os.path.join(base, 'index.html')
    logging.info("HTML path: %s", html_path)
    logging.info("HTML exists: %s", os.path.exists(html_path))

    if not os.path.exists(html_path):
        msg = (
            "index.html not found!\n\n"
            "Looked in:\n" + html_path +
            "\n\nLog file:\n" + LOG_PATH
        )
        logging.error(msg)
        show_error(msg)
        return

    gui = pick_gui()
    logging.info("Chosen GUI: %s", gui or 'default')

    try:
        webview.create_window(
            title='FOX CLOCK',
            url=html_path,
            fullscreen=True,
            text_select=False,
        )
        webview.start(gui=gui)
        logging.info("Window closed normally")
    except Exception as e:
        logging.error("webview failed: %s", e)
        logging.error(traceback.format_exc())
        show_error(
            "Failed to open window:\n\n" + str(e) +
            "\n\nSee: " + LOG_PATH
        )


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        try:
            logging.error("Fatal: %s", e)
            logging.error(traceback.format_exc())
        except Exception:
            pass
        show_error("FOX CLOCK crashed:\n\n" + str(e) + "\n\nSee: " + LOG_PATH)
