import os
import sys

# Make the tgext.scheduler package importable without installation.
# The package uses a standard tgext namespace layout (see pyproject.toml).
SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if SRC not in sys.path:
    sys.path.insert(0, SRC)
