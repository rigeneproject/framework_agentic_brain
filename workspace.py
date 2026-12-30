"""Short-lived, host-selected directory grants for Studio."""
import os
import secrets
import stat
import tempfile
import threading
import time
from contextvars import ContextVar
from pathlib import Path, PureWindowsPath
from itertools import islice

import goef as g

ACTIVE = ContextVar("workspace", default=None)
GRANTS = {}
LOCK = threading.RLock()
TTL = 3600
TEXT = {".txt", ".md", ".csv", ".json", ".jsonl", ".py", ".js", ".css", ".html",
        ".yaml", ".yml", ".xml", ".toml", ".ts", ".log", ".rst"}


class Denied(ValueError):
    pass


def check(ok):
    if not ok:
        raise Denied("Accesso negato o permesso scaduto. Controlla cartella, file e modalità.")


def choose():
    import tkinter as tk
    from tkinter.filedialog import askdirectory
    window = tk.Tk()
    try:
        window.withdraw()
        window.attributes("-topmost", True)
        return askdirectory(parent=window, mustexist=True, title="GOEF · Seleziona cartella di lavoro")
    finally:
        window.destroy()


def regular(path, folder):
    info = path.lstat()
    check(not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    check(stat.S_ISDIR(info.st_mode) if folder else
          stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return info


def grant(data):
    check(data["mode"] in ("read", "write"))
    selected = choose()
    if not selected:
        return {}
    check(not selected.startswith(("//", "\\\\")))
    root = Path(selected).resolve(strict=True)
    check(root.parent != root and root != Path.home().resolve())
    check(not g.ROOT.is_relative_to(root) and not root.is_relative_to(g.ROOT))
    info = regular(root, True)
    token = secrets.token_urlsafe(32)
    with LOCK:
        for old in list(GRANTS):
            if GRANTS[old].expires < time.monotonic():
                GRANTS.pop(old)
        GRANTS[token] = Folder(root, info, token, data)
    return dict(token=token, path=str(root), mode=data["mode"])


def revoke(token):
    with LOCK:
        GRANTS.pop(token, None)
    return {}


def get(data):
    with LOCK:
        folder = GRANTS.get(data.get("token"))
        check(folder and folder.profile == (data["provider"], data["model"], data["thread"]))
        folder.valid()
        return folder


class Folder:
    def __init__(self, root, info, token, data):
        self.root, self.info, self.token = root, info, token
        self.profile = data["provider"], data["model"], data["thread"]
        self.writable = data["mode"] == "write"
        self.expires = time.monotonic() + TTL
        self.pending = {}
        self.tools = {"list_files": ".", "read_file": "notes.txt"}
        if self.writable:
            self.tools["write_file"] = {"path": "notes.txt", "content": "UTF-8 text"}

    def valid(self):
        g.check_stop()
        check(GRANTS.get(self.token) is self and time.monotonic() < self.expires)
        check(os.path.samestat(self.info, regular(self.root, True)))
        check(self.root.resolve(strict=True) == self.root)

    def target(self, name, folder=False, new=False):
        self.valid()
        check(isinstance(name, str) and 0 < len(name) <= 512)
        path = self.root
        if folder and name == ".":
            return path
        parts = name.split("/")
        for i, part in enumerate(parts):
            check(part and part.isprintable() and not part.startswith(".")
                  and not part.endswith((" ", ".")) and not PureWindowsPath(part).is_reserved()
                  and not any(c in part for c in '\\:*?"<>|~'))
            path = path / part
            last = i == len(parts)-1
            if last and not folder:
                check(path.suffix.lower() in TEXT)
            if last and new and not os.path.lexists(path):
                break
            regular(path, folder or not last)
        check(path.resolve().is_relative_to(self.root))
        return path

    def snapshot(self, name):
        path = self.target(name, new=True)
        if not os.path.lexists(path):
            return path, None
        check(regular(path, False).st_size <= 65536)
        raw = path.read_bytes()
        check(len(raw) <= 65536 and b"\x00" not in raw)
        raw.decode("utf8")
        return path, raw

    def action(self, tool, value):
        with LOCK:
            check(tool in self.tools)
            if tool == "list_files":
                directory = self.target(value, folder=True)
                items = []
                for item in islice(directory.iterdir(), 500):
                    try:
                        name = item.relative_to(self.root).as_posix()
                        is_dir = stat.S_ISDIR(item.lstat().st_mode)
                        self.target(name, folder=is_dir)
                        items.append(dict(path=name, directory=is_dir))
                    except (OSError, Denied):
                        continue
                    if len(items) == 80:
                        break
                return items
            if tool == "read_file":
                _, raw = self.snapshot(value)
                check(raw is not None)
                text = raw.decode("utf8")
                return dict(text=text[:8000], truncated=len(text)>8000)
            check(self.writable and isinstance(value, dict) and set(value)=={"path","content"})
            name, content = value["path"], value["content"]
            check(isinstance(content, str) and len(content)<=16000 and "\x00" not in content)
            _, before = self.snapshot(name)
            ticket = secrets.token_hex(16)
            self.pending[ticket] = name, before, content.encode("utf8")
            return dict(status="PENDING", ticket=ticket, overwrite=before is not None)

    def commit(self, ticket):
        with LOCK:
            self.valid()
            check(self.writable and ticket in self.pending)
            name, before, content = self.pending.pop(ticket)
            path, raw = self.snapshot(name)
            check(raw == before)
            if before is None:
                with path.open("xb") as f:
                    f.write(content)
            else:
                fd, temp = tempfile.mkstemp(dir=path.parent)
                try:
                    with os.fdopen(fd, "wb") as stream:
                        stream.write(content)
                    check(self.snapshot(name)[1] == before)
                    os.replace(temp, path)
                finally:
                    Path(temp).unlink(missing_ok=True)
            return dict(status="SAVED", path=name, digest=g.digest(content))
