"""CareerPath web API (CP-68). Run from the repo root: uvicorn api.main:app --reload"""

import sys
from pathlib import Path

# The pipeline code lives in src/ (pytest adds it via pyproject.toml; uvicorn does not).
_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
