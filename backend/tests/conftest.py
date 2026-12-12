"""Pytest path and mock-mode setup for standalone test execution."""

import os
import sys
from pathlib import Path

os.environ["MOCK_MODE"] = "true"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
