"""Verify the local web launcher without opening a real listener or browser."""

import contextlib
import errno
import http.server
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import scarp_cli


class WebCliTest(unittest.TestCase):
    def test_ports_outside_socket_range_are_usage_errors(self):
        entry = Path(scarp_cli.__file__)
        for value in (-1, 65536):
            with self.subTest(port=value):
                result = subprocess.run(
                    [sys.executable, str(entry), "web", "--port", str(value), "--no-open"],
                    capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("port must be between 0 and 65535", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_missing_workbench_does_not_claim_readiness(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(scarp_cli, "REPO_ROOT", tmp), \
             patch("socketserver.TCPServer") as create, patch("webbrowser.open") as open_browser, \
             contextlib.redirect_stderr(io.StringIO()) as stderr, \
             contextlib.redirect_stdout(io.StringIO()) as stdout:
            status = scarp_cli.cmd_web(SimpleNamespace(port=0, no_open=False))
        self.assertEqual(status, 1)
        self.assertIn("Missing web workbench", stderr.getvalue())
        self.assertNotIn("Serving", stdout.getvalue())
        create.assert_not_called()
        open_browser.assert_not_called()

    def test_failed_bind_has_a_clear_exit_without_opening_browser(self):
        stderr = io.StringIO()
        with patch("socketserver.TCPServer", side_effect=OSError(errno.EADDRINUSE, "Address already in use")), \
             patch("webbrowser.open") as open_browser, contextlib.redirect_stderr(stderr):
            status = scarp_cli.cmd_web(SimpleNamespace(port=8765, no_open=False))
        self.assertEqual(status, 1)
        self.assertIn("127.0.0.1:8765", stderr.getvalue())
        self.assertIn("Address already in use", stderr.getvalue())
        open_browser.assert_not_called()

    def test_readiness_line_is_flushed_before_blocking_in_server(self):
        server = MagicMock()
        server.server_address = ("127.0.0.1", 34567)
        output = MagicMock(wraps=io.StringIO())

        def serve():
            output.flush.assert_called_once_with()

        server.serve_forever.side_effect = serve
        with patch("socketserver.TCPServer") as create, contextlib.redirect_stdout(output):
            create.return_value.__enter__.return_value = server
            self.assertEqual(scarp_cli.cmd_web(SimpleNamespace(port=0, no_open=True)), 0)

    def test_prints_assigned_port_and_binds_loopback(self):
        server = MagicMock()
        server.server_address = ("127.0.0.1", 34567)
        output = io.StringIO()
        with patch("socketserver.TCPServer") as create, \
             patch("webbrowser.open") as open_browser, \
             contextlib.redirect_stdout(output):
            create.return_value.__enter__.return_value = server
            result = scarp_cli.cmd_web(SimpleNamespace(port=0, no_open=False))
        self.assertEqual(result, 0)
        self.assertIn("http://127.0.0.1:34567", output.getvalue())
        self.assertEqual(create.call_args.args[0], ("127.0.0.1", 0))
        open_browser.assert_called_once_with("http://127.0.0.1:34567")
        server.serve_forever.assert_called_once()


if __name__ == "__main__":
    unittest.main()
