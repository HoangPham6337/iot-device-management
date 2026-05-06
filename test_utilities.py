"""
Unit tests for utilities module - DEFAULT_COMMANDS and AppLogger
Tests for SCRUM-79 handshake implementation
"""
import unittest
from datetime import datetime
from utilities import DEFAULT_COMMANDS, AppLogger


class TestDefaultCommands(unittest.TestCase):
    """Test DEFAULT_COMMANDS structure and content"""

    def test_handshake_in_default_commands(self):
        """Verify Handshake command exists in DEFAULT_COMMANDS"""
        command_names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
        self.assertIn("Handshake", command_names)

    def test_handshake_command_structure(self):
        """Test Handshake command has required structure"""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        self.assertIsNotNone(handshake_cmd)
        self.assertIn("payload", handshake_cmd)
        self.assertIsInstance(handshake_cmd["payload"], dict)

    def test_handshake_required_fields(self):
        """Test Handshake payload contains all required fields"""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        payload = handshake_cmd["payload"]
        required_fields = ["action", "clientId", "clientVersion", "capabilities", "timestamp"]
        for field in required_fields:
            self.assertIn(field, payload, f"Missing required field: {field}")

    def test_handshake_action_value(self):
        """Test Handshake action is 'handshake'"""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        self.assertEqual(handshake_cmd["payload"]["action"], "handshake")

    def test_handshake_clientid_is_string(self):
        """Test clientId field is a string"""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        self.assertIsInstance(handshake_cmd["payload"]["clientId"], str)
        self.assertGreater(len(handshake_cmd["payload"]["clientId"]), 0)

    def test_handshake_clientversion_is_string(self):
        """Test clientVersion field is a string"""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        self.assertIsInstance(handshake_cmd["payload"]["clientVersion"], str)
        self.assertGreater(len(handshake_cmd["payload"]["clientVersion"]), 0)

    def test_handshake_capabilities_is_list(self):
        """Test capabilities field is a list"""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        capabilities = handshake_cmd["payload"]["capabilities"]
        self.assertIsInstance(capabilities, list)
        self.assertGreater(len(capabilities), 0)
        # All elements should be strings
        for cap in capabilities:
            self.assertIsInstance(cap, str)

    def test_handshake_timestamp_format(self):
        """Test timestamp field is properly formatted"""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        timestamp = handshake_cmd["payload"]["timestamp"]
        self.assertIsInstance(timestamp, str)
        # Should end with Z for UTC
        self.assertTrue(timestamp.endswith("Z"))

    def test_existing_commands_unchanged(self):
        """Verify existing commands (Ping, Login, Subscribe, Echo) are not modified"""
        existing_commands = {
            "Ping": {"action": "ping"},
            "Login": {"action": "login", "username": "demo_user"},
            "Subscribe": {"action": "subscribe", "channel": "events"},
            "Echo": {"action": "echo", "message": "hello from tkinter client"},
        }
        
        for cmd_name, expected_fields in existing_commands.items():
            cmd = next((c for c in DEFAULT_COMMANDS if c["name"] == cmd_name), None)
            self.assertIsNotNone(cmd, f"Command {cmd_name} not found")
            for field, value in expected_fields.items():
                self.assertEqual(cmd["payload"][field], value)

    def test_http_post_command_unchanged(self):
        """Verify HTTP POST command structure is unchanged"""
        http_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "HTTP POST sample"), None)
        self.assertIsNotNone(http_cmd)
        payload = http_cmd["payload"]
        self.assertEqual(payload["method"], "POST")
        self.assertEqual(payload["path"], "/api/commands")
        self.assertIn("headers", payload)
        self.assertIn("body", payload)

    def test_default_commands_count(self):
        """Test that handshake is properly added to commands"""
        # Should have at least the original commands plus Handshake
        # Original: Ping, Login, Subscribe, Echo, HTTP POST sample = 5
        # Plus Handshake = 6
        self.assertGreaterEqual(len(DEFAULT_COMMANDS), 6)

    def test_default_capabilities_list(self):
        """Test handshake default capabilities list contains expected values"""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        capabilities = handshake_cmd["payload"]["capabilities"]
        expected_capabilities = ["ping", "login", "subscribe", "echo"]
        for cap in expected_capabilities:
            self.assertIn(cap, capabilities)


class TestAppLogger(unittest.TestCase):
    """Test AppLogger functionality"""

    def test_logger_initialization(self):
        """Test AppLogger can be initialized with a callback"""
        logs = []
        logger = AppLogger(logs.append)
        self.assertIsNotNone(logger)
        self.assertEqual(logger.callback, logs.append)

    def test_logger_adds_timestamp(self):
        """Test that log messages include timestamps"""
        logs = []
        logger = AppLogger(logs.append)
        logger.log("Test message")
        self.assertEqual(len(logs), 1)
        log_entry = logs[0]
        # Should contain timestamp format [YYYY-MM-DD HH:MM:SS]
        self.assertRegex(log_entry, r"\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\]")

    def test_logger_includes_message(self):
        """Test that log messages include the actual message"""
        logs = []
        logger = AppLogger(logs.append)
        test_message = "Test message"
        logger.log(test_message)
        self.assertIn(test_message, logs[0])

    def test_logger_multiple_messages(self):
        """Test logging multiple messages"""
        logs = []
        logger = AppLogger(logs.append)
        messages = ["Message 1", "Message 2", "Message 3"]
        for msg in messages:
            logger.log(msg)
        self.assertEqual(len(logs), 3)
        for i, msg in enumerate(messages):
            self.assertIn(msg, logs[i])

    def test_logger_newline_formatting(self):
        """Test that each log entry ends with newline"""
        logs = []
        logger = AppLogger(logs.append)
        logger.log("Test")
        self.assertTrue(logs[0].endswith("\n"))

    def test_logger_with_special_characters(self):
        """Test logger handles special characters"""
        logs = []
        logger = AppLogger(logs.append)
        special_msg = "Special chars: @#$%^&*()[]{}|"
        logger.log(special_msg)
        self.assertIn(special_msg, logs[0])

    def test_logger_with_json_message(self):
        """Test logger can handle JSON strings"""
        import json
        logs = []
        logger = AppLogger(logs.append)
        test_obj = {"action": "handshake", "clientId": "test-001"}
        json_str = json.dumps(test_obj)
        logger.log(json_str)
        self.assertIn(json_str, logs[0])


if __name__ == "__main__":
    unittest.main()
