"""Punto d'ingresso del motore: python visconti.py <comando>."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from visconti_engine.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
