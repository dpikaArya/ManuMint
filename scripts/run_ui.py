"""Start the ManuMint local web interface without memorizing Streamlit flags."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    app = root / "app.py"
    os.environ.setdefault("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    sys.argv = [
        "streamlit",
        "run",
        str(app),
        "--server.address=localhost",
        "--server.port=8501",
        "--browser.gatherUsageStats=false",
    ]
    from streamlit.web import cli as streamlit_cli

    return int(streamlit_cli.main() or 0)


if __name__ == "__main__":
    raise SystemExit(main())
