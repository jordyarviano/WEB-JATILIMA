#!/usr/bin/env python3
"""Compatibility launcher for real API/browser integration coverage in v2.7."""
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    target = Path(__file__).with_name("final_system_audit_v27.py")
    raise SystemExit(subprocess.call([sys.executable, str(target)]))
