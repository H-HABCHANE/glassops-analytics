"""Capture the real HTML dashboard with headless Chrome. Usage: python src/captures.py"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pipeline import OUT, ROOT

VIEWS = {
    "dashboard-sales": ("", 850),
    "dashboard-iberia": ("focusCase()", 1130),
    "dashboard-crm-quality": ("switchView(1)", 905),
    "dashboard-ai-validation": ("switchView(2);$('cases').selectedIndex=1;qaList()", 820),
}

if __name__ == "__main__":
    chrome = next(filter(None, map(shutil.which, ["google-chrome", "chromium", "chrome"])), None)
    if not chrome:
        sys.exit("Chrome or Chromium is required")
    page = (OUT / "GlassOps.html").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        for name, (action, height) in VIEWS.items():
            source = Path(tmp) / f"{name}.html"
            source.write_text(
                page.replace("</script></html>", action + "\n</script></html>"), encoding="utf-8"
            )
            subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    f"--user-data-dir={tmp}/profile",
                    f"--window-size=1280,{height}",
                    f"--screenshot={ROOT}/docs/figures/{name}.png",
                    source.as_uri(),
                ],
                check=True,
                timeout=60,
                stderr=subprocess.DEVNULL,
            )
