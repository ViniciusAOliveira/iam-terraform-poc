import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from ci.plan_synthetic import STATE, StateHandler


class SyntheticBackendTests(unittest.TestCase):
    def setUp(self):
        StateHandler.state = STATE
        StateHandler.state_reads = StateHandler.state_writes = 0
        StateHandler.locks = StateHandler.unlocks = 0
        StateHandler.lock_id = None
        StateHandler.allow_write = False
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), StateHandler)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.address = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()

    def request(self, path, method="GET", body=None):
        data = json.dumps(body).encode() if body is not None else None
        with urlopen(Request(self.address + path, data=data, method=method), timeout=5) as response:
            return response.status, response.read()

    def test_seed_is_read_only(self):
        status, body = self.request("/state")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["resources"], [])
        with self.assertRaises(HTTPError) as error:
            self.request("/state", "POST", {"resources": ["unexpected"]})
        self.assertEqual(error.exception.code, 405)
        error.exception.close()
        self.assertEqual(json.loads(self.request("/state")[1])["resources"], [])

    def test_lock_requires_matching_unlock(self):
        self.assertEqual(self.request("/lock", "LOCK", {"ID": "first"})[0], 200)
        with self.assertRaises(HTTPError) as error:
            self.request("/lock", "LOCK", {"ID": "second"})
        self.assertEqual(error.exception.code, 423)
        error.exception.close()
        with self.assertRaises(HTTPError) as error:
            self.request("/lock", "UNLOCK", {"ID": "second"})
        self.assertEqual(error.exception.code, 409)
        error.exception.close()
        self.assertEqual(self.request("/lock", "UNLOCK", {"ID": "first"})[0], 200)

    def test_plan_rejects_state_writes(self):
        state = {"version": 4, "resources": ["synthetic"]}
        with self.assertRaises(HTTPError) as error:
            self.request("/state?ID=wrong", "POST", state)
        self.assertEqual(error.exception.code, 405)
        error.exception.close()
        self.request("/lock", "LOCK", {"ID": "first"})
        with self.assertRaises(HTTPError) as error:
            self.request("/state?ID=first", "POST", state)
        self.assertEqual(error.exception.code, 405)
        error.exception.close()
        self.request("/lock", "UNLOCK", {"ID": "first"})
        self.assertEqual(json.loads(self.request("/state")[1])["resources"], [])
        self.assertEqual(StateHandler.state_writes, 0)

    def test_apply_requires_matching_lock_for_state_write(self):
        StateHandler.allow_write = True
        state = {"version": 4, "resources": ["synthetic"]}
        with self.assertRaises(HTTPError) as error:
            self.request("/state?ID=wrong", "POST", state)
        self.assertEqual(error.exception.code, 405)
        error.exception.close()
        self.request("/lock", "LOCK", {"ID": "first"})
        with self.assertRaises(HTTPError) as error:
            self.request("/state?ID=wrong", "POST", state)
        self.assertEqual(error.exception.code, 405)
        error.exception.close()
        self.assertEqual(self.request("/state?ID=first", "POST", state)[0], 200)
        self.assertEqual(json.loads(self.request("/state")[1]), state)
        self.assertEqual(StateHandler.state_writes, 1)
        self.request("/lock", "UNLOCK", {"ID": "first"})


if __name__ == "__main__":
    unittest.main()
