# =============================================================================
# Xevo — File Manager
# Funzioni di utilità per leggere, scrivere e gestire file/cartelle.
# Gestione robusta degli encoding (preferenza UTF-8, fallback latin-1).
# =============================================================================
import os
import json


def read_text(path: str) -> tuple[str, str]:
    """Legge un file testuale ritornando (contenuto, encoding)."""
    encodings = ["utf-8", "utf-8-sig", "latin-1"]
    last_err = None
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read(), enc
        except UnicodeDecodeError as e:
            last_err = e
            continue
        except OSError:
            raise
    raise last_err or UnicodeDecodeError("utf-8", b"", 0, 1, "decoding failed")


def write_text(path: str, content: str, encoding: str = "utf-8"):
    """Scrive il contenuto testuale su file."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding=encoding, newline="") as f:
        f.write(content)


def detect_eol(content: str) -> str:
    """Rileva il terminatore di riga predominante."""
    if "\r\n" in content:
        return "CRLF"
    if "\r" in content:
        return "CR"
    return "LF"


def list_directory(path: str) -> list[dict]:
    """Lista i contenuti di una directory ordinati: cartelle prima, poi file."""
    if not os.path.isdir(path):
        return []
    items = []
    try:
        for name in os.listdir(path):
            full = os.path.join(path, name)
            items.append({
                "name": name,
                "path": full,
                "is_dir": os.path.isdir(full),
            })
    except PermissionError:
        return []
    items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
    return items


def safe_remove(path: str):
    """Rimuove file o cartella (ricorsivamente) in modo sicuro."""
    import shutil
    if os.path.isdir(path):
        shutil.rmtree(path, ignore_errors=True)
    elif os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass


def safe_rename(old_path: str, new_path: str) -> bool:
    """Rinomina file o cartella."""
    try:
        os.rename(old_path, new_path)
        return True
    except OSError:
        return False


def read_git_branch(folder: str) -> str | None:
    """Legge il branch git da .git/HEAD se la cartella è un repo."""
    head = os.path.join(folder, ".git", "HEAD")
    if not os.path.isfile(head):
        return None
    try:
        with open(head, "r", encoding="utf-8") as f:
            line = f.read().strip()
        if line.startswith("ref:"):
            return line.split("/")[-1]
        return line[:7]  # detached HEAD: SHA breve
    except OSError:
        return None


# =====================  Settings & Recents  =====================

def _settings_path() -> str:
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(here, "config", "settings.json")


def load_settings() -> dict:
    """Carica il file settings.json."""
    p = _settings_path()
    if not os.path.isfile(p):
        return {}
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def save_settings(data: dict):
    """Salva il file settings.json."""
    p = _settings_path()
    try:
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    except OSError:
        pass


def add_recent_file(path: str, limit: int = 10):
    """Aggiunge un file alla lista dei recenti."""
    s = load_settings()
    rec = s.get("recent_files", [])
    if path in rec:
        rec.remove(path)
    rec.insert(0, path)
    s["recent_files"] = rec[:limit]
    save_settings(s)


def get_recent_files() -> list[str]:
    """Ritorna la lista dei file recenti."""
    s = load_settings()
    return [p for p in s.get("recent_files", []) if os.path.isfile(p)]
