import os
import shutil
import sys
import tempfile
import traceback
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import json

from pipeline import build_vietnamese, patch_fonts_file, set_game_root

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
MARKER_NAME = "viethoa-state.json"  # sizes of the files we installed; detects game updates
LEGACY_MARKER = "resources.assets.viethoa"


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


def read_state(data_dir):
    """{file name: size we installed}. Understands the older single-number marker too."""
    path = os.path.join(data_dir, MARKER_NAME)
    try:
        with open(path, encoding="utf-8") as f:
            return {k: int(v) for k, v in json.load(f).items()}
    except (OSError, ValueError, AttributeError):
        pass
    try:
        with open(os.path.join(data_dir, LEGACY_MARKER)) as f:
            return {TARGET_NAME: int(f.read().strip())}
    except (OSError, ValueError):
        return {}


def write_state(data_dir, state):
    with open(os.path.join(data_dir, MARKER_NAME), "w", encoding="utf-8") as f:
        json.dump(state, f)
    legacy = os.path.join(data_dir, LEGACY_MARKER)
    if os.path.isfile(legacy):
        os.remove(legacy)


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

    def _status(self, text):
        self.after(0, lambda: self.status_var.set(text))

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
            set_game_root(os.path.dirname(data))  # GameAssembly.dll lives next to Phasmophobia_Data
            marker = os.path.join(data, MARKER_NAME)
            state = read_state(data)
            # If the game updated since our last install, those files are no longer the ones we
            # wrote, so their backups are stale: take the current files as the originals.
            for name, size in list(state.items()):
                target = os.path.join(data, name)
                if os.path.isfile(target) and os.path.getsize(target) != size:
                    for stale in state:
                        old = os.path.join(data, stale + ".orig")
                        if os.path.isfile(old):
                            os.remove(old)
                    state = {}
                    break

            candidates = [TARGET_NAME] + sorted(
                n for n in os.listdir(data)
                if (n.startswith("sharedassets") and n.endswith(".assets")) or n == "globalgamemanagers.assets")
            built = {}
            with tempfile.TemporaryDirectory() as tmp:
                for i, name in enumerate(candidates, 1):
                    target = os.path.join(data, name)
                    backup = target + ".orig"
                    # Build from the original: the backup if we made one, otherwise the file as it is now.
                    original = backup if os.path.isfile(backup) else target
                    out = os.path.join(tmp, name)
                    self._status(f"Đang xử lý {name} ({i}/{len(candidates)})...")
                    if name == TARGET_NAME:
                        build_vietnamese(original, translations_dir(), out)
                        built[name] = out
                    elif patch_fonts_file(original, out):
                        built[name] = out
                self._status("Đang ghi vào thư mục game...")
                for name, out in built.items():
                    target = os.path.join(data, name)
                    backup = target + ".orig"
                    if not os.path.isfile(backup):
                        shutil.copy2(target, backup)
                    shutil.copy2(out, target)
                    state[name] = os.path.getsize(target)
            write_state(data, state)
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
            backups = [n for n in os.listdir(data) if n.endswith(".assets.orig")]
            if not backups:
                raise RuntimeError("Không có bản sao lưu để khôi phục.")
            for name in backups:
                # Same folder, so this is a rename: instant, needs no extra space, leaves no .orig behind.
                os.replace(os.path.join(data, name), os.path.join(data, name[:-len(".orig")]))
            for n in (MARKER_NAME, LEGACY_MARKER):
                path = os.path.join(data, n)
                if os.path.isfile(path):
                    os.remove(path)
            restore_speech(data)

        self._run_in_thread(work, "Đã khôi phục bản gốc.")


if __name__ == "__main__":
    App().mainloop()
