from __future__ import annotations

from pathlib import Path

from config.settings import ALLOWED_ROOTS, WORKSPACE

class PathEscapeError(Exception):
    pass

def _is_under_any_root(target: Path) -> Path | None:
    for root in ALLOWED_ROOTS:
        try:
            target.relative_to(root)
            return root
        except ValueError:
            continue
    return None

def safe_path(path: str | Path | None = ".") -> Path:
    if path is None or str(path).strip() == "":
        path = "."

    raw = str(path).replace("\x00", "")
    p = Path(raw)

    if p.is_absolute():
        target = p.resolve()
    else:
        target = (WORKSPACE / raw).resolve()

    matched_root = _is_under_any_root(target)
    if matched_root is None:
        roots_str = ", ".join(str(r) for r in ALLOWED_ROOTS)
        raise PathEscapeError(
            f"Access denied: '{path}' is outside the allowed roots ({roots_str})"
        )

    return target

def rel_to_workspace(path: Path) -> str:
    try:
        rel = path.relative_to(WORKSPACE)
        return str(rel) if str(rel) != "." else "."
    except ValueError:
        pass

    for root in ALLOWED_ROOTS:
        try:
            rel = path.relative_to(root)
            return f"{root.name}/{rel}" if str(rel) != "." else str(root)
        except ValueError:
            continue

    return str(path)
