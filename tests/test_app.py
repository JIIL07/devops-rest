import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from app import Handler


class APITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_health(self):
        with urllib.request.urlopen(self.base + "/health") as response:
            self.assertEqual(json.load(response), {"status": "intentionally-failing"})

    def test_hello(self):
        with urllib.request.urlopen(self.base + "/api/hello") as response:
            self.assertEqual(json.load(response), {"message": "Hello, DevOps!"})

    def test_unknown_and_metrics(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(self.base + "/missing")
        self.assertEqual(error.exception.code, 404)
        with urllib.request.urlopen(self.base + "/metrics") as response:
            self.assertIn(b'http_requests_total{endpoint="other",status="404"}', response.read())


if __name__ == "__main__":
    unittest.main()
