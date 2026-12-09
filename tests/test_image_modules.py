"""The production image must contain every module import main loads.

Railway builds from the Dockerfile's explicit COPY list. A name in
.dockerignore never reaches that list. context.py imports uax29 while
main is loading, so a missing file crashes the process at startup.
"""
import fnmatch
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _startup_modules():
    sys.path.insert(0, str(ROOT))
    import main  # noqa: F401
    names = set()
    for mod in sys.modules.values():
        path = getattr(mod, "__file__", None)
        if not path:
            continue
        try:
            rel = Path(path).resolve().relative_to(ROOT)
        except ValueError:
            continue
        if rel.suffix == ".py" and len(rel.parts) == 1:
            names.add(rel.name)
    return names


def _copied_py(dockerfile):
    logical = []
    buf = ""
    for line in dockerfile.splitlines():
        stripped = line.strip()
        if not buf and (not stripped or stripped.startswith("#")):
            continue
        if line.rstrip().endswith("\\"):
            buf += line.rstrip()[:-1] + " "
            continue
        logical.append(buf + line)
        buf = ""
    copied = set()
    for line in logical:
        text = line.strip()
        if not text.upper().startswith("COPY "):
            continue
        parts = text.split()[1:]
        sources = [p for p in parts[:-1] if not p.startswith("--")]
        for src in sources:
            if src.endswith(".py"):
                copied.add(Path(src).name)
    return copied


def _dockerignore_excludes(name, text):
    """Last matching pattern wins, including a leading '!' exception."""
    excluded = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        neg = line.startswith("!")
        pat = line[1:] if neg else line
        if pat.startswith("/"):
            pat = pat[1:]
        if pat.endswith("/"):
            continue
        if fnmatch.fnmatch(name, pat):
            excluded = not neg
    return excluded


def test_startup_modules_are_copied_and_not_dockerignored():
    modules = _startup_modules()
    assert "uax29.py" in modules and "uax29_data.py" in modules
    copied = _copied_py((ROOT / "Dockerfile").read_text())
    ignored = (ROOT / ".dockerignore").read_text()
    # A bare filename in .dockerignore drops the file from the build context.
    sample = "uax29.py\nuax29_data.py\n"
    assert _dockerignore_excludes("uax29.py", sample)
    assert _dockerignore_excludes("uax29_data.py", sample)
    missing = sorted(n for n in modules if n not in copied)
    blocked = sorted(n for n in modules if _dockerignore_excludes(n, ignored))
    assert missing == [], "Dockerfile COPY omits " + ", ".join(missing)
    assert blocked == [], ".dockerignore excludes " + ", ".join(blocked)
