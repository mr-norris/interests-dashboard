"""Reading a site's page (common.get_page): an answer that isn't the page is reported, not parsed."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fetchers"))

import common  # noqa: E402


class Answer:
    def __init__(self, status, ctype, body):
        self.status, self.headers, self._body = status, {"Content-Type": ctype}, body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def answering(status, ctype, body):
    return mock.patch("urllib.request.urlopen", return_value=Answer(status, ctype, body))


class GetPage(unittest.TestCase):
    def test_a_normal_page_comes_back_as_text(self):
        with answering(200, "text/html; charset=UTF-8", "<html>café</html>".encode()):
            self.assertEqual(common.get_page("https://example.com/"), "<html>café</html>")
        self.assertIn("HTTP 200", common.last_page)

    def test_a_bot_checks_holding_page_is_not_the_page(self):
        body = b'<html><head><link rel="icon" href="data:;"><meta http-equiv="refresh" content="0;/check"></head></html>'
        with answering(202, "text/html", body):
            with self.assertRaises(ValueError) as e:
                common.get_page("https://example.com/")
        msg = str(e.exception)
        for part in ("didn't send the page", "HTTP 202", "text/html", f"{len(body)} bytes", "<html><head>"):
            self.assertIn(part, msg)

    def test_the_request_carries_the_dashboards_user_agent(self):
        with answering(200, "text/html", b"ok") as urlopen:
            common.get_page("https://example.com/")
        req = urlopen.call_args[0][0]
        self.assertEqual(req.get_header("User-agent"), common.USER_AGENT)

    def test_an_empty_result_can_say_what_the_page_looked_like(self):
        with answering(200, "text/html", b"<html><body>Nothing here</body></html>"):
            common.get_page("https://example.com/")
        self.assertIn("(got HTTP 200, text/html, 38 bytes", common.empty_page_note())
        common.last_page = ""
        self.assertEqual(common.empty_page_note(), "")

    def test_a_page_title_is_given_because_a_holding_page_names_itself_there(self):
        page = b'<!DOCTYPE html> <html lang="en"> <head> <meta charset="utf8"> <meta name="viewport" content="width=device-width">' \
               b"<title>\n  One moment &amp; please  </title></head><body>" + b"x" * 9000
        got = common.describe_response(200, "text/html", page)
        self.assertIn("titled 'One moment & please'", got)
        self.assertIn("starts '<!DOCTYPE html>", got)
        self.assertNotIn("titled", common.describe_response(200, "application/json", b'{"events":[]}'))

    def test_only_the_start_of_a_page_is_quoted(self):
        self.assertLess(len(common.describe_response(200, "text/html", b"x" * 5000)), 160)


if __name__ == "__main__":
    unittest.main()
