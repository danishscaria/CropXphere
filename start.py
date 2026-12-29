"""Starts CropXphere: builds the web app if it changed, then runs the server.

    python start.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent / "web"
PORT = 8000


def newest(*paths: Path) -> float:
    files = (f for p in paths for f in ([p] if p.is_file() else p.rglob("*")))
    return max((f.stat().st_mtime for f in files if f.is_file()), default=0)


def build_web() -> None:
    built = WEB / "dist" / "index.html"
    sources = [WEB / n for n in ("src", "public", "index.html", "package-lock.json", "vite.config.ts", ".env.local")]
    if built.exists() and built.stat().st_mtime > newest(*[s for s in sources if s.exists()]):
        return
    npm = shutil.which("npm")
    if not npm:
        sys.exit("Node.js is missing. Install version 22 or newer from https://nodejs.org, then run this again.")
    installed = WEB / "node_modules" / ".package-lock.json"
    if not installed.exists() or installed.stat().st_mtime < (WEB / "package-lock.json").stat().st_mtime:
        print("Installing the web app's packages. This takes a minute the first time.")
        subprocess.run([npm, "ci"], cwd=WEB, check=True)
    print("Building the web app.")
    subprocess.run([npm, "run", "build"], cwd=WEB, check=True)


if __name__ == "__main__":
    try:
        import uvicorn
    except ImportError:
        sys.exit("Python packages are missing. Run: pip install -r api/requirements.txt")
    build_web()
    print(f"\nOpen http://localhost:{PORT} in your browser. Press Ctrl+C to stop.\n")
    # 0.0.0.0 lets phones on the same Wi-Fi open it too.
    uvicorn.run("api.main:create_app", factory=True, host="0.0.0.0", port=PORT)
