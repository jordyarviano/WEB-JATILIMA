#!/usr/bin/env python3
"""Compatibility launcher for the real API/browser viewport audit in v2.7.

The previous fixture-only smoke test has been retired because it could not prove
SQLite persistence. The current audit uses the running HTTP server, temporary
SQLite database, nine viewports, console/network capture, and three-role E2E.
"""
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    target = Path(__file__).with_name("final_system_audit_v27.py")
    raise SystemExit(subprocess.call([sys.executable, str(target)]))
