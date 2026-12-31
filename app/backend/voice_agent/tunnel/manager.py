from __future__ import annotations

import asyncio
import http.client
import os
import re
import shutil
import socket
import subprocess
import threading
import time
from dataclasses import asdict, dataclass
from urllib.parse import urlparse


PUBLIC_URL_PATTERN = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")


@dataclass(slots=True)
class TunnelStatus:
    mode: str
    status: str
    public_base_url: str = ""
    public_ws_url: str = ""
    message: str = ""
    provider: str = "cloudflare"

    def public_dict(self) -> dict[str, str]:
        return asdict(self)


def _normalize_base_url(value: str) -> str:
    value = value.strip().rstrip("/")
    if not value:
        return ""
    parsed = urlparse(value)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        return ""
    return value


def _ws_url(base_url: str) -> str:
    if base_url.startswith("https://"):
        return f"wss://{base_url.removeprefix('https://')}"
    if base_url.startswith("http://"):
        return f"ws://{base_url.removeprefix('http://')}"
    return ""


class PublicTunnelManager:
    """Manage the public URL used by phone providers.

    Automatic mode uses a cloudflared Quick Tunnel when the binary is available.
    Manual mode lets advanced users provide their own HTTPS URL.
    """

    def __init__(self, local_url: str = "http://127.0.0.1:8765") -> None:
        self.local_url = local_url
        self._process: subprocess.Popen[str] | None = None
        self._public_base_url = ""
        self._last_message = ""
        self._reader_thread: threading.Thread | None = None
        self._metrics_port = 0
        self._manual_stopped = False

    def status(self, env: dict[str, str]) -> TunnelStatus:
        mode = (env.get("PHONE_CONNECTION_MODE") or "automatic").strip().lower()
        if mode == "manual":
            if self._manual_stopped:
                return TunnelStatus(mode="manual", status="stopped", provider="manual")
            public_base_url = _normalize_base_url(env.get("PHONE_PUBLIC_BASE_URL", ""))
            if not public_base_url:
                return TunnelStatus(
                    mode="manual",
                    status="not_configured",
                    message="Add a public HTTPS URL in Advanced custom URL.",
                )
            return TunnelStatus(
                mode="manual",
                status="running",
                public_base_url=public_base_url,
                public_ws_url=_ws_url(public_base_url),
                message="Using Advanced custom URL.",
                provider="manual",
            )

        process = self._process
        if process and process.poll() is None and self._public_base_url:
            return TunnelStatus(
                mode="automatic",
                status="running",
                public_base_url=self._public_base_url,
                public_ws_url=_ws_url(self._public_base_url),
                message="Automatic secure connection is running.",
            )
        if process and process.poll() is not None and self._process is process:
            self._process = None
            self._public_base_url = ""
            self._reader_thread = None
            self._last_message = "Automatic secure connection stopped unexpectedly."
        return TunnelStatus(
            mode="automatic",
            status="stopped",
            message=self._last_message or "Automatic secure connection is stopped.",
        )

    async def start(self, env: dict[str, str]) -> TunnelStatus:
        mode = (env.get("PHONE_CONNECTION_MODE") or "automatic").strip().lower()
        if mode == "manual":
            self._manual_stopped = False
            return self.status(env)
        return await asyncio.to_thread(self._start_cloudflared, env)

    async def stop(self) -> TunnelStatus:
        self._manual_stopped = True
        return await asyncio.to_thread(self._stop_process)

    async def ready(self) -> bool:
        return await asyncio.to_thread(self._ready)

    def _ready(self) -> bool:
        if not self._metrics_port:
            return False
        conn = http.client.HTTPConnection("127.0.0.1", self._metrics_port, timeout=2)
        try:
            conn.request("GET", "/ready")
            return conn.getresponse().status == 200
        except (OSError, http.client.HTTPException):
            return False
        finally:
            conn.close()

    def public_host(self, env: dict[str, str]) -> str:
        status = self.status(env)
        public_base_url = status.public_base_url
        if not public_base_url:
            return ""
        return urlparse(public_base_url).netloc.lower()

    def connector_available(self, env: dict[str, str]) -> bool:
        binary = self._find_cloudflared(env)
        return bool(binary and shutil.which(binary))

    def _start_cloudflared(self, env: dict[str, str]) -> TunnelStatus:
        current = self.status(env)
        if current.status == "running":
            return current

        binary = self._find_cloudflared(env)
        if not binary:
            self._last_message = "Automatic connection needs cloudflared bundled with the app or installed on PATH."
            return TunnelStatus(mode="automatic", status="missing_connector", message=self._last_message)

        self._stop_process()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self._metrics_port = sock.getsockname()[1]
        self._last_message = "Starting automatic secure connection..."
        process = subprocess.Popen(
            [binary, "tunnel", "--url", self.local_url, "--no-autoupdate",
             "--metrics", f"127.0.0.1:{self._metrics_port}"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            text=True,
            errors="replace",
            bufsize=1,
        )
        self._process = process
        self._reader_thread = threading.Thread(target=self._read_cloudflared_output, args=(process,), daemon=True)
        self._reader_thread.start()

        deadline = time.monotonic() + 25
        message = "Automatic connection did not publish a URL in time."
        while time.monotonic() < deadline:
            if process.poll() is not None:
                message = "Automatic connection stopped before it became ready."
                break
            if self._public_base_url and self._ready():
                return TunnelStatus(
                    mode="automatic",
                    status="running",
                    public_base_url=self._public_base_url,
                    public_ws_url=_ws_url(self._public_base_url),
                    message="Automatic secure connection is running.",
                )
            time.sleep(0.2)

        self._stop_process()
        self._last_message = message
        return TunnelStatus(mode="automatic", status="error", message=message)

    def _stop_process(self) -> TunnelStatus:
        process, self._process = self._process, None
        self._metrics_port = 0
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if self._reader_thread:
            self._reader_thread.join(timeout=1)
            self._reader_thread = None
        self._public_base_url = ""
        self._last_message = "Automatic secure connection stopped."
        return TunnelStatus(mode="automatic", status="stopped", message=self._last_message)

    def _read_cloudflared_output(self, process: subprocess.Popen[str]) -> None:
        if not process.stdout:
            return
        with process.stdout:
            for line in process.stdout:
                if process is not self._process:
                    return
                match = PUBLIC_URL_PATTERN.search(line)
                if match and not self._public_base_url:
                    self._public_base_url = match.group(0)

    def _find_cloudflared(self, env: dict[str, str]) -> str:
        configured = (env.get("CLOUDFLARED_BIN") or "").strip()
        if configured:
            return configured
        bundled = os.environ.get("CLOUDFLARED_BIN", "").strip()
        if bundled:
            return bundled
        return shutil.which("cloudflared") or ""
