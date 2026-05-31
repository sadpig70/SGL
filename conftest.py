"""pytest root config — add project root to the import path."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
