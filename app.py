"""Launch the local ManuMint Streamlit interface.

Run: streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from manumint.ui.streamlit_app import main  # noqa: E402

main()
