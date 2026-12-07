import os
import sys
import tempfile
from pathlib import Path

# Keep test runs out of the real data/ folder: paths.DATA is read at import time.
os.environ.setdefault("SITE_DATA", tempfile.mkdtemp(prefix="site-test-data-"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
