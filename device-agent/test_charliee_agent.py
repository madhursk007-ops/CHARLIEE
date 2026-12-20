import os
import unittest
from unittest.mock import patch

from charliee_agent import create_heartbeat_headers, load_config


class AgentConfigTests(unittest.TestCase):
    def test_accepts_https_and_valid_device_credentials(self):
        env = {
            "CHARLIEE_API_URL": "https://api.example.test",
            "CHARLIEE_DEVICE_ID": "42",
            "CHARLIEE_DEVICE_TOKEN": "x" * 40,
            "CHARLIEE_HEARTBEAT_INTERVAL": "60",
        }
        with patch.dict(os.environ, env, clear=True):
            self.assertEqual(
                load_config(),
                ("https://api.example.test", 42, "x" * 40, 60),
            )

    def test_heartbeat_headers_are_signed_and_include_freshness_fields(self):
        token = "device-token-" * 4
        headers = create_heartbeat_headers(token, 42, timestamp=1700000000, nonce="fixed-nonce-123456")
        import hashlib
        import hmac

        message = b"1700000000\\nfixed-nonce-123456\\n42\\nonline"
        expected = hmac.new(hashlib.sha256(token.encode()).digest(), message, hashlib.sha256).hexdigest()
        self.assertEqual(headers["X-CHARLIEE-Signature"], expected)
        self.assertEqual(headers["X-CHARLIEE-Timestamp"], "1700000000")
        self.assertEqual(headers["X-CHARLIEE-Nonce"], "fixed-nonce-123456")

    def test_rejects_plain_http(self):
        env = {
            "CHARLIEE_API_URL": "http://api.example.test",
            "CHARLIEE_DEVICE_ID": "42",
            "CHARLIEE_DEVICE_TOKEN": "x" * 40,
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "HTTPS"):
                load_config()

    def test_rejects_too_short_heartbeat_interval(self):
        env = {
            "CHARLIEE_API_URL": "https://api.example.test",
            "CHARLIEE_DEVICE_ID": "42",
            "CHARLIEE_DEVICE_TOKEN": "x" * 40,
            "CHARLIEE_HEARTBEAT_INTERVAL": "5",
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "30 and 3600"):
                load_config()


if __name__ == "__main__":
    unittest.main()
