#
# Project: iphone-agent
# File:    test_viewer_sh.py
#
# Description:
# Checks that the local server started by viewer.sh serves viewer.html but not .env or screenshots.
#
# Author:
# Jan Alexandr Kopřiva
# jan.alexandr.kopriva@gmail.com
#
# License: AGPL-3.0-or-later
#

import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(not shutil.which("curl"), reason="needs curl")
def test_server_serves_viewer_but_not_env(tmp_path):
    # kopie repa s vymyšleným .env a snímkem; server se pustí ze stejného adresáře jako ve viewer.sh
    repo = tmp_path / "repo"
    shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "harness"))
    (repo / ".env").write_text("PHONE_HOST=10.9.9.9\n")
    (repo / "screen.png").write_bytes(b"png")
    sh = (repo / "viewer.sh").read_text()
    adresar = re.search(r'\(cd "\$DIR([^"]*)" && python3 -m http\.server', sh).group(1)
    port = "18899"
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", "--bind", "127.0.0.1", port],
        cwd=repo / adresar.lstrip("/"),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    def kod(cesta):
        r = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", f"http://127.0.0.1:{port}/{cesta}"],
            capture_output=True,
            text=True,
        )
        return r.stdout

    try:
        for _ in range(50):
            if kod("viewer.html") == "200":
                break
            time.sleep(0.1)
        assert kod("viewer.html") == "200"
        assert kod(".env") == "404"
        assert kod("screen.png") == "404"
        assert kod("phone.py") == "404"
    finally:
        server.terminate()
        server.wait()
