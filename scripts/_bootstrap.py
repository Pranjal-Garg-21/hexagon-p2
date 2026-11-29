"""Imported first by every script: puts the repo root on sys.path so `import rag` works without installing anything."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
