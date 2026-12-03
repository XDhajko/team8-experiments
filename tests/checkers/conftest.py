"""Make the repository's unpackaged checker modules importable by pytest."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
