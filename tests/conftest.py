import os
import sys

# Make the TGScheduler package importable without installation.
# The package uses a standard src layout (see pyproject.toml).
SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
if SRC not in sys.path:
    sys.path.insert(0, SRC)
