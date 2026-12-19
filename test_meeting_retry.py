import io
import ssl
import unittest
import urllib.error
from email.message import Message
from unittest.mock import Mock
from meeting import request_with_retry


def http_error(code, retry_after=None):
    headers = Message()
    if retry_after is not None:
        headers['Retry-After'] = str(retry_after)
    return urllib.error.HTTPError('https://example.test', code, 'test', headers, io.BytesIO())


class RetryTest(unittest.TestCase):
    def run_request(self, outcomes):
        self.opener = Mock()
        self.opener.open.side_effect = outcomes
        self.sleep = Mock()
        return request_with_retry(self.opener, object(), self.sleep)

    def test_transient_recovery(self):
        self.assertEqual(self.run_request([http_error(429, 3), http_error(503), io.BytesIO(b'ok')]), b'ok')
        self.assertEqual(self.opener.open.call_count, 3)
        self.assertEqual([x.args[0] for x in self.sleep.call_args_list], [3, 2])

    def test_auth_no_retry(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.run_request([http_error(401)])
        self.assertEqual(self.opener.open.call_count, 1)
        self.sleep.assert_not_called()

    def test_long_cooldown_no_retry(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.run_request([http_error(429, 60)])
        self.sleep.assert_not_called()

    def test_tls_no_retry(self):
        with self.assertRaises(urllib.error.URLError):
            self.run_request([urllib.error.URLError(ssl.SSLError('verify failed'))])
        self.sleep.assert_not_called()

    def test_timeout_limit(self):
        with self.assertRaises(TimeoutError):
            self.run_request([TimeoutError(), TimeoutError(), TimeoutError()])
        self.assertEqual(self.opener.open.call_count, 3)

if __name__ == '__main__':
    unittest.main()
