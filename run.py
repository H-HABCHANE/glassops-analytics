"""Offline build. Keep the saved model outputs unless --inference is requested."""

import argparse
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--simulate", action="store_true", help="Regenerate the fictional raw inputs")
parser.add_argument("--inference", action="store_true", help="Run the local models before scoring")
parser.add_argument("--figures", action="store_true", help="Redraw the README charts")
args = parser.parse_args()
stages = (
    (["simulate"] if args.simulate else [])
    + ["pipeline"]
    + (["assistant"] if args.inference else [])
    + ["uncertainty", "review", "excel", "dashboard"]
    + (["figures"] if args.figures else [])
)
for name in stages:
    print("Building", name, flush=True)
    subprocess.run([sys.executable, str(root / "src" / (name + ".py"))], check=True, cwd=root)
subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=root, check=True
)
