import os
import unittest
from unittest.mock import patch

from charliee_agent import load_config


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
