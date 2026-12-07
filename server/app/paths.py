"""Paths and tool locations for the whole server (replaces explainer_video_platform's
app.pipeline constants; docs/SPLIT_CONTRACT.md §2).

ROOT   repository root
DATA   job data: DATA/sites/<id>/, DATA/sites/_assets/, DATA/library/, DATA/settings/
TOOLS  shared tool cache (static ffmpeg/ffprobe, Python venv, site-node packages)
PY     Python used for helper subprocesses
FFMPEG, FFPROBE  ffmpeg binaries (TOOLS copy if present, else whatever is on PATH)

Environment overrides: SITE_DATA, SITE_TOOLS, SITE_PYTHON, FFMPEG, FFPROBE. The older
EVP_DATA / EVP_TOOLS / EVP_PYTHON names are still read, so a machine set up for
explainer_video_platform works unchanged.
"""
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _env(*names: str, default: str = "") -> str:
    for n in names:
        if os.environ.get(n):
            return os.environ[n]
    return default


DATA = Path(_env("SITE_DATA", "EVP_DATA", default=str(ROOT / "data"))).resolve()
TOOLS = Path(_env("SITE_TOOLS", "EVP_TOOLS",
                  default=str(Path.home() / ".cache" / "explainer-video")))
_venv_py = TOOLS / "venv" / "bin" / "python"
PY = _env("SITE_PYTHON", "EVP_PYTHON",
          default=str(_venv_py) if _venv_py.exists() else sys.executable)


def _tool(name: str) -> str:
    if os.environ.get(name.upper()):
        return os.environ[name.upper()]
    p = TOOLS / name
    return str(p) if p.exists() else (shutil.which(name) or name)


FFMPEG = _tool("ffmpeg")
FFPROBE = _tool("ffprobe")
