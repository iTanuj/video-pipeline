"""Run the dashboard: `python -m studio.web [--host 127.0.0.1] [--port 8787] [--lan]`.

`--lan` binds to every interface and prints the address to open on a phone. That needs
a passcode: `STUDIO_PASSCODE` if set, otherwise a random six-digit one for this run
only (printed once, never written to disk).
"""

from __future__ import annotations

import argparse
import ipaddress
import os
import secrets
import shutil
import socket
import subprocess  # noqa: S404 - fixed argv, no shell
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def lan_ip() -> str:
    """The address other devices on this network can use. A UDP connect sends no packets."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def random_passcode() -> str:
    """Six digits, no leading zero to lose: a passcode read off a terminal."""
    return str(secrets.randbelow(900_000) + 100_000)


def qr_lines(url: str) -> list[str]:
    """An ASCII QR code of the URL, or nothing when `qrencode` is not installed."""
    binary = shutil.which("qrencode")
    if binary is None:
        return []
    try:
        done = subprocess.run(
            [binary, "-t", "ANSIUTF8", url],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return done.stdout.splitlines() if done.returncode == 0 else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="studio.web", description="Read-only Studio dashboard.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument(
        "--lan",
        action="store_true",
        help="let phones on this network connect (needs a passcode; one is made for this run)",
    )
    args = parser.parse_args(argv)

    host = "0.0.0.0" if args.lan else args.host
    lan = not is_loopback(host)
    passcode: str | None = None
    if lan and args.lan:
        passcode = os.environ.get("STUDIO_PASSCODE", "").strip() or random_passcode()
        print(f"Passcode for this run: {passcode}", flush=True)
    elif lan:
        passcode = os.environ.get("STUDIO_PASSCODE", "")
        if not passcode:
            print(
                f"Refusing to start: binding to {args.host} exposes the dashboard to your network, "
                "so set STUDIO_PASSCODE=<a passcode> first (or use --lan for one made here).",
                file=sys.stderr,
            )
            return 2

    phone_url = f"http://{lan_ip()}:{args.port}" if lan else None

    from studio.web.app import create_app

    print("Studio is running. Keep this window open. Close it to stop.", flush=True)
    print(f"On this computer: http://127.0.0.1:{args.port}", flush=True)
    if phone_url:
        print(f"On your phone:    {phone_url}", flush=True)
        code = qr_lines(phone_url)
        if code:
            print("\n".join(code), flush=True)
        else:
            print("(install qrencode for a QR code to scan)", flush=True)

    import uvicorn

    app = create_app(ROOT, passcode=passcode, lan=lan, phone_url=phone_url)
    uvicorn.run(app, host=host, port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
