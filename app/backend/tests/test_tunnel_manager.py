from __future__ import annotations

import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from voice_agent.tunnel.manager import PublicTunnelManager


class ExitedProcess:
    def poll(self) -> int:
        return 1


class PublicTunnelManagerTest(unittest.TestCase):
    def test_readiness_requires_connected_edge_and_uses_local_port(self):
        manager = PublicTunnelManager()
        manager._metrics_port = 12345
        with patch("voice_agent.tunnel.manager.http.client.HTTPConnection") as client:
            conn = client.return_value
            for status in (503, 200):
                conn.getresponse.return_value.status = status
                self.assertEqual(manager._ready(), status == 200)
                client.assert_called_with("127.0.0.1", 12345, timeout=2)
                conn.request.assert_called_with("GET", "/ready")
            conn.request.side_effect = ConnectionRefusedError()
            self.assertFalse(manager._ready())
            self.assertEqual(conn.close.call_count, 3)

    def test_start_timeout_after_url_without_ready_edge_reaps_process(self):
        manager = PublicTunnelManager()
        with (
            patch("voice_agent.tunnel.manager.socket.socket") as sock,
            patch("voice_agent.tunnel.manager.subprocess.Popen") as popen,
            patch("voice_agent.tunnel.manager.threading.Thread") as thread,
            patch("voice_agent.tunnel.manager.time.monotonic", side_effect=[0, 1, 26]),
            patch("voice_agent.tunnel.manager.time.sleep"),
            patch.object(manager, "_ready", return_value=False) as ready,
        ):
            sock.return_value.__enter__.return_value.getsockname.return_value = ("127.0.0.1", 12345)
            process = popen.return_value
            process.stdout = io.StringIO("https://new.trycloudflare.com\n")
            process.poll.return_value = None
            thread.return_value.start.side_effect = lambda: manager._read_cloudflared_output(process)
            status = manager._start_cloudflared({"CLOUDFLARED_BIN": "cloudflared"})
            self.assertEqual(popen.call_args.args[0][-2:], ["--metrics", "127.0.0.1:12345"])
            ready.assert_called_once()
            self.assertEqual(status.status, "error")
            process.terminate.assert_called_once()
            process.wait.assert_called_once()
            self.assertEqual(manager.status({}).public_base_url, "")

    def test_find_cloudflared_uses_process_environment_fallback(self) -> None:
        manager = PublicTunnelManager()

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            bundled = str(Path(tmp) / "cloudflared-x86_64-pc-windows-msvc.exe")
            with patch.dict(os.environ, {"CLOUDFLARED_BIN": bundled}, clear=False):
                self.assertEqual(manager._find_cloudflared({"CLOUDFLARED_BIN": ""}), bundled)

    def test_find_cloudflared_prefers_explicit_env_config(self) -> None:
        manager = PublicTunnelManager()

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            explicit = str(Path(tmp) / "manual-cloudflared.exe")
            bundled = str(Path(tmp) / "bundled-cloudflared.exe")
            with patch.dict(os.environ, {"CLOUDFLARED_BIN": bundled}, clear=False):
                self.assertEqual(manager._find_cloudflared({"CLOUDFLARED_BIN": explicit}), explicit)

    def test_connector_available_requires_existing_binary(self) -> None:
        manager = PublicTunnelManager()

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            connector = Path(tmp) / "cloudflared.exe"
            connector.write_text("connector", encoding="utf-8")
            connector.chmod(0o755)

            self.assertTrue(manager.connector_available({"CLOUDFLARED_BIN": str(connector)}))
            self.assertFalse(manager.connector_available({"CLOUDFLARED_BIN": str(connector.with_suffix('.missing'))}))

    def test_status_clears_stale_public_url_when_cloudflared_exits(self) -> None:
        manager = PublicTunnelManager()
        manager._process = ExitedProcess()  # type: ignore[assignment]
        manager._public_base_url = "https://old.trycloudflare.com"
        manager._last_message = "Automatic secure connection is running."

        status = manager.status({"PHONE_CONNECTION_MODE": "automatic"})

        self.assertEqual(status.status, "stopped")
        self.assertEqual(status.public_base_url, "")
        self.assertEqual(status.public_ws_url, "")
        self.assertIn("stopped unexpectedly", status.message)
        self.assertEqual(manager.public_host({"PHONE_CONNECTION_MODE": "automatic"}), "")


if __name__ == "__main__":
    unittest.main()
