"""
app.py
──────
Entry point. Wires layout + callbacks, then starts the server.
Run with:  python app.py
"""

import sys
import os

# Make the src package importable when running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from verdikt.layout    import app   # noqa: F401 — creates app + layout
import verdikt.callbacks            # noqa: F401 — registers all callbacks

if __name__ == "__main__":
    app.run(debug=False, port=8050)
