import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

import umami_stats as stats


TOTALS = {"pageviews": 101, "visitors": 0, "visits": 45}


class UmamiStatsTest(unittest.TestCase):
    def test_formats_and_extra_fields(self):
        for data in (TOTALS, {k: {"value": v, "prev": 8} for k, v in TOTALS.items()}):
            self.assertEqual(stats.counters({**data, "private": "ignored"}), TOTALS)

    def test_invalid_totals(self):
        for value in (None, -1, True, 1.5, "100", {}, 2**53):
            with self.subTest(value=value), self.assertRaises(ValueError):
                stats.counters({**TOTALS, "pageviews": value})

    def run_fetch(self, token, responses):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, UMAMI_TOKEN=token):
            path = Path(tmp) / "stats.json"
            log = io.StringIO()
            with patch.object(stats, "SNAPSHOT", path), redirect_stdout(log), \
                    patch.object(stats, "HTTPSConnection") as connection:
                client = connection.return_value
                client.getresponse.side_effect = responses
                stats.main()
            self.assertNotIn("test-credential", log.getvalue())
            data = json.loads(path.read_text()) if path.exists() else None
            return connection, client.request.call_args_list, data

    def test_only_api_gets_token(self):
        response = Mock(status=200)
        response.read.return_value = json.dumps({**TOTALS, "token": "test-credential"}).encode()
        connection, requests, output = self.run_fetch("test-credential", [response])
        self.assertEqual(connection.call_args.args[0], "umami.areacloser.top")
        self.assertIn("startAt=1783746000000", requests[0].args[1])
        self.assertEqual(requests[0].kwargs["headers"], {"Authorization": "Bearer test-credential"})
        self.assertEqual(output, TOTALS)

    def test_fallback_is_anonymous(self):
        snapshot = Mock(status=200)
        snapshot.read.return_value = json.dumps(TOTALS).encode()
        for error in (Mock(status=401), Mock(status=302), TimeoutError("test-credential")):
            connection, requests, output = self.run_fetch("test-credential", [error, snapshot])
            self.assertEqual(connection.call_args.args[0], "blog.areacloser.top")
            self.assertEqual(requests[-1].kwargs["headers"], {})
            self.assertEqual(output, TOTALS)

    def test_missing_secret_and_invalid_snapshot(self):
        response = Mock(status=200)
        response.read.return_value = b"<html>Not found</html>"
        _, requests, output = self.run_fetch("", [response])
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0].kwargs["headers"], {})
        self.assertIsNone(output)


if __name__ == "__main__":
    unittest.main()
