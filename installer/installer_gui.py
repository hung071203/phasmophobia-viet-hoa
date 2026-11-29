import os
import shutil
import sys
import tempfile
import traceback
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from pipeline import build_vietnamese

APP_TITLE = "Phasmophobia - Cài đặt Việt hóa"
GUIDE_TEXT = (
    "Cách chuyển game sang tiếng Việt:\n\n"
    "1. Mở game, vào Options (Tùy chọn).\n"
    "2. Vào mục Other (Khác), chọn Language (Ngôn ngữ).\n"
    "3. Chọn Catalan. Đây là slot đã được thay bằng tiếng Việt.\n"
    "4. Mục Text (Văn bản) cũng chọn Catalan nếu có.\n\n"
    "Tên hiển thị có thể vẫn là \"Catalan\".\n"
    "Khởi động lại game sau khi cài đặt để thấy thay đổi."
)
DEFAULT_GAME = r"D:\Games\Phasmophobia v0.19.0.0 Online"
GAME_DATA_SUBDIR = os.path.join("Phasmophobia_Data")
TARGET_NAME = "resources.assets"
BACKUP_NAME = "resources.assets.orig"
MARKER_NAME = "resources.assets.viethoa"  # size of the file we installed; detects game updates


def write_error_log(text):
    """Save the traceback next to the exe (or the temp folder if that is read-only)."""
    for folder in (app_dir(), tempfile.gettempdir()):
        try:
            path = os.path.join(folder, "viethoa-loi.log")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            return path
        except OSError:
            continue
    return None


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def translations_dir():
    # The exe bundles translations/ inside itself (PyInstaller unpacks it to _MEIPASS);
    # running from source reads the repo root.
    base = getattr(sys, "_MEIPASS", None) or os.path.join(app_dir(), "..")
    path = os.path.join(base, "translations")
    if not os.path.isdir(path):
        raise RuntimeError("Không tìm thấy thư mục translations.")
    return path


SPEECH_SLOT = "Catalan"  # the speech model folder used by the replaced language slot
SPEECH_BACKUP = "Catalan.orig"
LANGUAGE_MODELS = os.path.join("StreamingAssets", "LanguageModels")


def speech_src():
    # Vietnamese Vosk model, already laid out as the Catalan slot folder
    path = os.path.join(app_dir(), "speech", SPEECH_SLOT)
    if not os.path.isdir(path) and not getattr(sys, "frozen", False):
        path = os.path.join(app_dir(), "..", "release", "speech", SPEECH_SLOT)  # running from source
    return path


def install_speech(data_dir):
    if not os.path.isdir(speech_src()):
        raise RuntimeError("Không tìm thấy thư mục speech/Catalan cạnh file cài đặt. "
                           "Hãy giữ nguyên thư mục speech cùng chỗ với file exe.")
    models = os.path.join(data_dir, LANGUAGE_MODELS)
    slot = os.path.join(models, SPEECH_SLOT)
    backup = os.path.join(models, SPEECH_BACKUP)
    if not os.path.isdir(backup):
        os.rename(slot, backup)
    elif os.path.isdir(slot):
        shutil.rmtree(slot)
    shutil.copytree(speech_src(), slot)


def restore_speech(data_dir):
    models = os.path.join(data_dir, LANGUAGE_MODELS)
    slot = os.path.join(models, SPEECH_SLOT)
    backup = os.path.join(models, SPEECH_BACKUP)
    if os.path.isdir(backup):
        if os.path.isdir(slot):
            shutil.rmtree(slot)
        os.rename(backup, slot)


def resolve_data_dir(game_dir):
    """Accept either the game root or the Phasmophobia_Data folder."""
    if not game_dir:
        return None
    candidates = [
        os.path.join(game_dir, GAME_DATA_SUBDIR),
        game_dir,
    ]
    for c in candidates:
        if os.path.isfile(os.path.join(c, TARGET_NAME)):
            return c
    return None


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("620x330")
        self.resizable(False, False)

        self.game_var = tk.StringVar(value=DEFAULT_GAME)
        self.status_var = tk.StringVar(value="Sẵn sàng.")

        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Thư mục game Phasmophobia:").grid(row=0, column=0, sticky="w")
        entry = ttk.Entry(frame, textvariable=self.game_var, width=62)
        entry.grid(row=1, column=0, sticky="we", pady=(4, 0))
        ttk.Button(frame, text="Chọn...", command=self.browse).grid(row=1, column=1, padx=(8, 0))

        self.info = ttk.Label(frame, text="", foreground="#555")
        self.info.grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 0))

        btns = ttk.Frame(frame)
        btns.grid(row=3, column=0, columnspan=2, sticky="w", pady=(18, 0))
        self.install_btn = ttk.Button(btns, text="Cài đặt Việt hóa", command=self.install)
        self.install_btn.pack(side="left")
        self.restore_btn = ttk.Button(btns, text="Khôi phục bản gốc", command=self.restore)
        self.restore_btn.pack(side="left", padx=(10, 0))
        ttk.Button(btns, text="Hướng dẫn đổi ngôn ngữ", command=self.show_guide).pack(side="left", padx=(10, 0))

        self.progress = ttk.Progressbar(frame, mode="indeterminate")
        self.progress.grid(row=4, column=0, columnspan=2, sticky="we", pady=(18, 0))

        ttk.Label(frame, textvariable=self.status_var, wraplength=580).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(10, 0))

        frame.columnconfigure(0, weight=1)
        self.game_var.trace_add("write", lambda *_: self.refresh_info())
        self.refresh_info()

    def refresh_info(self):
        data = resolve_data_dir(self.game_var.get().strip())
        if data is None:
            self.info.config(text="Không tìm thấy resources.assets trong thư mục này.")
            return
        backup = os.path.join(data, BACKUP_NAME)
        state = "đã có bản sao lưu" if os.path.isfile(backup) else "chưa có bản sao lưu"
        self.info.config(text=f"Đã tìm thấy game ({state}).")

    def browse(self):
        path = filedialog.askdirectory(title="Chọn thư mục game Phasmophobia")
        if path:
            self.game_var.set(path)

    def _set_busy(self, busy, text):
        self.status_var.set(text)
        state = "disabled" if busy else "normal"
        self.install_btn.config(state=state)
        self.restore_btn.config(state=state)
        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()

    def _run_in_thread(self, work, done_text):
        def runner():
            try:
                work()
                self.after(0, lambda: self._finish(done_text, None))
            except Exception as e:  # show any failure to the user
                msg = f"{type(e).__name__}: {e}"
                log = write_error_log(traceback.format_exc())
                if log:
                    msg += "\n\nChi tiết lỗi đã lưu tại:\n" + log
                self.after(0, lambda: self._finish(None, msg))

        self._set_busy(True, "Đang xử lý, vui lòng chờ...")
        threading.Thread(target=runner, daemon=True).start()

    def _finish(self, ok_text, err):
        self._set_busy(False, ok_text or "")
        if err:
            self.status_var.set("Lỗi: " + err)
            messagebox.showerror(APP_TITLE, err)
        else:
            messagebox.showinfo(APP_TITLE, ok_text)
        self.refresh_info()

    def _data_dir_or_fail(self):
        data = resolve_data_dir(self.game_var.get().strip())
        if data is None:
            raise RuntimeError("Không tìm thấy Phasmophobia_Data/resources.assets. Hãy chọn đúng thư mục game.")
        return data

    def install(self):
        if not messagebox.askyesno(
            APP_TITLE,
            "Tạo bản việt hóa từ file gốc rồi cài vào game?\nFile gốc sẽ được sao lưu trước.\n"
            "Cần khoảng 1.2 GB dung lượng trống tạm thời.",
        ):
            return

        def work():
            data = self._data_dir_or_fail()
            if not os.path.isdir(speech_src()):
                raise RuntimeError("Không tìm thấy thư mục speech/Catalan cạnh file cài đặt. "
                                   "Hãy giữ nguyên thư mục speech cùng chỗ với file exe.")
            target = os.path.join(data, TARGET_NAME)
            backup = os.path.join(data, BACKUP_NAME)
            marker = os.path.join(data, MARKER_NAME)
            # If the game updated since our last install, resources.assets is no longer the
            # file we wrote, so the old backup is stale: take the current file as the original.
            if os.path.isfile(backup) and os.path.isfile(marker):
                try:
                    installed_size = int(open(marker).read().strip())
                except ValueError:
                    installed_size = -1
                if os.path.getsize(target) != installed_size:
                    os.remove(backup)
            # Build from the original: the backup if we made one, otherwise the file as it is now.
            original = backup if os.path.isfile(backup) else target
            with tempfile.TemporaryDirectory() as tmp:
                built = os.path.join(tmp, TARGET_NAME)
                build_vietnamese(original, translations_dir(), built)
                if not os.path.isfile(backup):
                    shutil.copy2(target, backup)
                shutil.copy2(built, target)
            with open(marker, "w") as f:
                f.write(str(os.path.getsize(target)))
            install_speech(data)

        self._run_in_thread(work, "Đã cài đặt Việt hóa. Hãy khởi động lại game.")
        self.after(0, self.show_guide)

    def show_guide(self):
        messagebox.showinfo(APP_TITLE, GUIDE_TEXT)

    def restore(self):
        if not messagebox.askyesno(APP_TITLE, "Khôi phục file gốc của game?"):
            return

        def work():
            data = self._data_dir_or_fail()
            target = os.path.join(data, TARGET_NAME)
            backup = os.path.join(data, BACKUP_NAME)
            if not os.path.isfile(backup):
                raise RuntimeError("Không có bản sao lưu để khôi phục.")
            # Same folder, so this is a rename: instant, needs no extra space, and leaves no .orig behind.
            os.replace(backup, target)
            marker = os.path.join(data, MARKER_NAME)
            if os.path.isfile(marker):
                os.remove(marker)
            restore_speech(data)

        self._run_in_thread(work, "Đã khôi phục bản gốc.")


if __name__ == "__main__":
    App().mainloop()
