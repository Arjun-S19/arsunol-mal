"""Compatibility entry point for the maintained regression suite."""
import subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
raise SystemExit(subprocess.call([sys.executable,str(root/'tests/run.py'),'--browsers','chromium',*sys.argv[1:]],cwd=root))
