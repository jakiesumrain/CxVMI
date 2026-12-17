from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from cxvmi.__main__ import main
from cxvmi.web import ASSETS, GUIDE, REFERENCE_RUN, serve, write_snapshot


class BrowserLaunchTest(unittest.TestCase):
    def test_serve_opens_browser_at_the_bound_port(self):
        browser_opened = Event()

        def open_tab(url):
            browser_opened.set()
            return True

        with (
            patch("cxvmi.web.ThreadingHTTPServer") as server_factory,
            patch("cxvmi.web.webbrowser.open_new_tab", side_effect=open_tab) as launch,
            patch("builtins.print"),
        ):
            server = server_factory.return_value.__enter__.return_value
            server.server_port = 12345
            server.serve_forever.side_effect = lambda: self.assertTrue(browser_opened.wait(2))
            serve(0)
            launch.assert_called_once_with("http://127.0.0.1:12345")

    def test_serve_command_honors_no_browser(self):
        with (
            patch("sys.argv", ["cxvmi", "serve", "--port", "18765", "--no-browser"]),
            patch("cxvmi.web.serve") as run_server,
        ):
            main()
            run_server.assert_called_once_with(18765, open_browser=False)


class SnapshotGuideTest(unittest.TestCase):
    def test_guide_opens_separately_and_accompanies_snapshot(self):
        with TemporaryDirectory() as directory:
            viewer = Path(directory) / "example run.html"
            write_snapshot(ASSETS / REFERENCE_RUN, viewer)

            html = viewer.read_text(encoding="utf-8")
            self.assertIn(f'href="{GUIDE}" target="_blank" rel="noopener"', html)
            self.assertIn(
                'href="example%20run.html"', viewer.with_name(GUIDE).read_text(encoding="utf-8")
            )
            self.assertEqual(
                viewer.with_name(REFERENCE_RUN).read_bytes(),
                (ASSETS / REFERENCE_RUN).read_bytes(),
            )
