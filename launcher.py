"""Setup and run on Windows, macOS or Linux. Works from any folder.

    python launcher.py setup     install everything, create fixtures and sample PPT
    python launcher.py run       start the app (add --fast for a 5 second run)
    python launcher.py test      run the automated tests
    python launcher.py ai-check  try the AI model on the sample comments (uses your AI key)
"""
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENGINE, WORK = ROOT / "Raghav_Dummy", ROOT / "Prems_Work"
FRONTEND, BACKEND = WORK / "frontend", WORK / "backend"
WINDOWS = os.name == "nt"
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")


def stop(message):
    sys.exit(f"\nERROR: {message}")


def sh(args, cwd=ROOT, **kw):
    print(">", " ".join(map(str, args)), flush=True)
    if subprocess.call([str(a) for a in args], cwd=cwd, **kw):
        stop(f"This step failed: {' '.join(map(str, args))}")


def tool(name):
    return shutil.which(name) or stop(f"{name} was not found. Install Node.js 22 LTS, open a new terminal and try again.")


def works(python):
    try:
        return subprocess.run([str(python), "-c", ""], capture_output=True).returncode == 0
    except OSError:
        return False


def settings():
    """Values from .env. Only the backend gets them, never the website process."""
    path, found = ROOT / ".env", {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            if sep and value.strip() and not key.strip().startswith("#"):
                found[key.strip()] = value.strip().strip("\"'")
    return found


def setup():
    if sys.version_info < (3, 12):
        stop(f"Python 3.12 or newer is needed. This is {sys.version.split()[0]}.")
    version = subprocess.run([tool("node"), "--version"], capture_output=True, text=True).stdout.strip()
    if tuple(map(int, re.findall(r"\d+", version)[:2])) < (20, 9):
        stop(f"Node.js 20.9 or newer is needed (22 LTS recommended). This is {version}.")
    if not works(PYTHON):  # missing, or copied from another computer
        sh([sys.executable, "-m", "venv", "--clear", ROOT / ".venv"])
    sh([PYTHON, "-m", "pip", "install", "--disable-pip-version-check", "-r", BACKEND / "requirements.txt"])
    sh([tool("npm"), "ci", "--no-audit", "--no-fund"], FRONTEND)
    sh([tool("npm"), "run", "build"], FRONTEND, env={**os.environ, "NEXT_TELEMETRY_DISABLED": "1"})
    sh([PYTHON, ENGINE / "fixtures" / "make_fixtures.py"])
    with tempfile.TemporaryDirectory() as working:
        env = {**os.environ, "RUN_INPUT": str(ENGINE / "fixtures/data"), "RUN_WORKING": working,
               "RUN_OUTPUT": str(ENGINE / "fixtures/sample_output"), "DEMO_DURATION_SECONDS": "0", "AI_ENABLED": "0"}
        env.pop("CALLBACK_SCRIPT", None)
        sh([PYTHON, ENGINE / "run_pipeline.py"], env=env)
    if not (ROOT / ".env").exists():
        shutil.copyfile(ROOT / ".env.example", ROOT / ".env")
        (ROOT / ".env").chmod(0o600)
    print("\nSetup finished. Start the app with: python launcher.py run")


def free_port(wanted, taken=()):
    for port in range(wanted, wanted + 50):
        with socket.socket() as probe:
            probe.settimeout(.3)
            in_use = probe.connect_ex(("127.0.0.1", port)) == 0
        if in_use or port in taken:
            continue
        with socket.socket() as probe:
            if not WINDOWS:  # a port closed moments ago is usable; on Windows this flag means something else
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
        if port != wanted:
            print(f"Port {wanted} is busy, using {port} instead.")
        return port
    stop(f"No free port found from {wanted}.")


def wait_for(url, proc):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(120):
        if proc.poll() is not None:
            stop("A server stopped while starting. Read the messages above.")
        try:
            with opener.open(url, timeout=2):
                return
        except OSError:
            time.sleep(.5)
    stop(f"{url} did not answer.")


def run(args):
    if not works(PYTHON) or not (FRONTEND / ".next" / "BUILD_ID").is_file():
        stop("The app is not set up here yet. Run: python launcher.py setup")
    front = free_port(int(os.environ.get("FRONTEND_PORT", "3000")))
    back = free_port(int(os.environ.get("BACKEND_PORT", "8000")), (front,))
    env = {**os.environ, "BACKEND_PORT": str(back), "NEXT_TELEMETRY_DISABLED": "1"}
    if "--fast" in args:
        env["DEMO_DURATION_SECONDS"] = "5"
    procs = []
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        procs.append(subprocess.Popen([str(PYTHON), "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(back),
                                       "--no-access-log"], cwd=BACKEND, env={**env, **settings()}))
        wait_for(f"http://127.0.0.1:{back}/health", procs[0])
        procs.append(subprocess.Popen([tool("node"), str(FRONTEND / "node_modules/next/dist/bin/next"), "start",
                                       "-H", "127.0.0.1", "-p", str(front)], cwd=FRONTEND, env=env))
        url = f"http://localhost:{front}"
        wait_for(f"http://127.0.0.1:{front}", procs[1])
        print(f"\nApp is ready: {url}\nPress Ctrl+C here to stop it.\n", flush=True)
        if "--no-browser" not in args:
            webbrowser.open(url)
        while all(p.poll() is None for p in procs):
            time.sleep(1)
        stop("One of the two servers stopped. Read the messages above.")
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        for proc in reversed(procs):
            if proc.poll() is None and not WINDOWS:
                proc.terminate()
        for proc in procs:
            try:
                proc.wait(15)  # on Windows, Ctrl+C has already reached both servers
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    command, rest = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if command == "setup":
        setup()
    elif command == "run":
        run(rest)
    elif command == "test":
        sh([PYTHON, "-m", "pytest", "-q", WORK / "tests"])
    elif command == "ai-check":
        sh([PYTHON, ENGINE / "ai_check.py", *rest], env={**os.environ, **settings()})
    else:
        print(__doc__)
