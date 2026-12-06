#!/usr/bin/env python3
"""Entry point: python scripts/pipeline.py"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rwh.pipeline import main

if __name__ == "__main__":
    main()
