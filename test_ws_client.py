"""
Unit and integration tests for WebSocket client handshake functionality
Tests for SCRUM-79 handshake implementation
"""
import unittest
import json
from unittest.mock import Mock, patch, MagicMock, call
from datetime import datetime
from ws_client import WebSocketManager


class TestHandshakeConfiguration(unittest.TestCase):
    """Test handshake configuration handling"""

    def test_default_handshake_config(self):
        """Test WebSocketManager initializes with default handshake config"""
        logger = Mock()
        manager = WebSocketManager(logger)
        self.assertIsNotNone(manager.handshake_config)
        self.assertEqual(manager.handshake_config["clientId"], "iot-client-001")
        self.assertEqual(manager.handshake_config["clientVersion"], "1.0.0")
        self.assertIsInstance(manager.handshake_config["capabilities"], list)

    def test_custom_handshake_config(self):
        """Test WebSocketManager accepts custom handshake config"""
        logger = Mock()
        custom_config = {
            "clientId": "custom-client-123",
            "clientVersion": "2.0.0",
            "capabilities": ["extended", "feature"]
        }
        manager = WebSocketManager(logger, handshake_config=custom_config)
        self.assertEqual(manager.handshake_config["clientId"], "custom-client-123")
        self.assertEqual(manager.handshake_config["clientVersion"], "2.0.0")
        self.assertEqual(manager.handshake_config["capabilities"], ["extended", "feature"])

    def test_handshake_config_partial_override(self):
        """Test that provided config merges with defaults"""
        logger = Mock()
        partial_config = {"clientId": "new-id"}
        manager = WebSocketManager(logger, handshake_config=partial_config)
        self.assertEqual(manager.handshake_config["clientId"], "new-id")

    def test_handshake_config_update(self):
        """Test that handshake config can be updated"""
        logger = Mock()
        manager = WebSocketManager(logger)
        new_config = {
            "clientId": "updated-id",
            "clientVersion": "1.5.0",
            "capabilities": ["ping", "updated"]
        }
        manager.handshake_config = new_config
        self.assertEqual(manager.handshake_config["clientId"], "updated-id")
        self.assertEqual(manager.handshake_config["clientVersion"], "1.5.0")


class TestHandshakeMessageValidation(unittest.TestCase):
    """Test handshake message validation logic"""

    def test_valid_handshake_message(self):
        """Test that valid handshake message is accepted"""
        logger = Mock()
        manager = WebSocketManager(logger)
        
        # Mock the WebSocket app and send_json
        manager.ws_app = Mock()
        manager.connected = True
        manager.send_json = Mock()
        
        # Simulate _on_open which validates and sends handshake
        manager._on_open(None)
        
        # Verify send_json was called (validation passed)
        manager.send_json.assert_called_once()
        call_args = manager.send_json.call_args[0][0]
        self.assertEqual(call_args["action"], "handshake")
        self.assertIsInstance(call_args["clientId"], str)
        self.assertIsInstance(call_args["clientVersion"], str)
        self.assertIsInstance(call_args["capabilities"], list)
        self.assertIsInstance(call_args["timestamp"], str)

    def test_invalid_clientid_empty(self):
        """Test that empty clientId is rejected"""
        logger = Mock()
        config = {
            "clientId": "",
            "clientVersion": "1.0.0",
            "capabilities": ["ping"]
        }
        manager = WebSocketManager(logger, handshake_config=config)
        manager.ws_app = Mock()
        manager.connected = True
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        # Should log error and not send
        logger.log.assert_called()
        error_calls = [call for call in logger.log.call_args_list if "Invalid clientId" in str(call)]
        self.assertGreater(len(error_calls), 0)
        manager.send_json.assert_not_called()

    def test_invalid_clientid_type(self):
        """Test that non-string clientId is rejected"""
        logger = Mock()
        manager = WebSocketManager(logger)
        manager.ws_app = Mock()
        manager.connected = True
        manager.send_json = Mock()
        
        # Manually set an invalid clientId to test validation
        manager.handshake_config["clientId"] = 12345
        manager._on_open(None)
        
        logger.log.assert_called()
        error_calls = [call for call in logger.log.call_args_list if "Invalid clientId" in str(call)]
        self.assertGreater(len(error_calls), 0)

    def test_invalid_clientversion_empty(self):
        """Test that empty clientVersion is rejected"""
        logger = Mock()
        config = {
            "clientId": "test-001",
            "clientVersion": "",
            "capabilities": ["ping"]
        }
        manager = WebSocketManager(logger, handshake_config=config)
        manager.ws_app = Mock()
        manager.connected = True
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        logger.log.assert_called()
        error_calls = [call for call in logger.log.call_args_list if "Invalid clientVersion" in str(call)]
        self.assertGreater(len(error_calls), 0)

    def test_invalid_capabilities_not_list(self):
        """Test that non-list capabilities is rejected"""
        logger = Mock()
        config = {
            "clientId": "test-001",
            "clientVersion": "1.0.0",
            "capabilities": "ping,login"  # Should be list
        }
        manager = WebSocketManager(logger, handshake_config=config)
        manager.ws_app = Mock()
        manager.connected = True
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        logger.log.assert_called()
        error_calls = [call for call in logger.log.call_args_list if "capabilities must be a list" in str(call)]
        self.assertGreater(len(error_calls), 0)

    def test_empty_capabilities_list(self):
        """Test that empty capabilities list is accepted (edge case)"""
        logger = Mock()
        config = {
            "clientId": "test-001",
            "clientVersion": "1.0.0",
            "capabilities": []
        }
        manager = WebSocketManager(logger, handshake_config=config)
        manager.ws_app = Mock()
        manager.connected = True
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        # Empty list should be valid (no validation error for empty list)
        manager.send_json.assert_called_once()

    def test_handshake_timestamp_auto_generated(self):
        """Test that timestamp is auto-generated in ISO format with Z"""
        logger = Mock()
        manager = WebSocketManager(logger)
        manager.ws_app = Mock()
        manager.connected = True
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        call_args = manager.send_json.call_args[0][0]
        timestamp = call_args["timestamp"]
        
        # Should be ISO format ending with Z
        self.assertTrue(timestamp.endswith("Z"))
        # Should be parseable as datetime
        try:
            datetime.fromisoformat(timestamp.rstrip("Z"))
        except ValueError:
            self.fail("Timestamp is not valid ISO format")

    def test_handshake_required_fields_all_present(self):
        """Test that handshake message includes all required fields"""
        logger = Mock()
        manager = WebSocketManager(logger)
        manager.ws_app = Mock()
        manager.connected = True
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        call_args = manager.send_json.call_args[0][0]
        required_fields = ["action", "clientId", "clientVersion", "capabilities", "timestamp"]
        for field in required_fields:
            self.assertIn(field, call_args, f"Missing required field: {field}")


class TestHandshakeAutoSend(unittest.TestCase):
    """Test automatic handshake sending on connection"""

    def test_handshake_sent_on_connection(self):
        """Test handshake is sent when WebSocket opens"""
        logger = Mock()
        manager = WebSocketManager(logger)
        manager.ws_app = Mock()
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        # Verify handshake was sent
        manager.send_json.assert_called_once()
        handshake = manager.send_json.call_args[0][0]
        self.assertEqual(handshake["action"], "handshake")

    def test_handshake_logging_on_send(self):
        """Test that handshake sends are logged"""
        logger = Mock()
        manager = WebSocketManager(logger)
        manager.ws_app = Mock()
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        # Check that logs contain handshake message
        log_calls = [str(call) for call in logger.log.call_args_list]
        handshake_logs = [log for log in log_calls if "handshake" in log.lower()]
        self.assertGreater(len(handshake_logs), 0)

    def test_connection_status_before_handshake(self):
        """Test that connected status is set before handshake is sent"""
        logger = Mock()
        manager = WebSocketManager(logger)
        manager.ws_app = Mock()
        manager.send_json = Mock()
        
        self.assertFalse(manager.connected)
        manager._on_open(None)
        self.assertTrue(manager.connected)


class TestServerResponseHandling(unittest.TestCase):
    """Test handling of server responses"""

    def test_handshake_response_detection(self):
        """Test that handshake_response messages are detected and logged"""
        logger = Mock()
        on_message = Mock()
        manager = WebSocketManager(logger, on_message=on_message)
        
        response = json.dumps({"action": "handshake_response", "status": "success"})
        manager._on_message(None, response)
        
        # Should log the handshake response specifically
        log_calls = [str(call) for call in logger.log.call_args_list]
        response_logs = [log for log in log_calls if "handshake_response" in log.lower()]
        self.assertGreater(len(response_logs), 0)

    def test_non_handshake_response_passed_to_callback(self):
        """Test that non-handshake messages are passed to on_message callback"""
        logger = Mock()
        on_message = Mock()
        manager = WebSocketManager(logger, on_message=on_message)
        
        regular_message = json.dumps({"action": "ping", "data": "test"})
        manager._on_message(None, regular_message)
        
        # Should pass to on_message callback
        on_message.assert_called_once_with(regular_message)

    def test_malformed_json_response(self):
        """Test handling of malformed JSON responses"""
        logger = Mock()
        on_message = Mock()
        manager = WebSocketManager(logger, on_message=on_message)
        
        malformed = "not valid json"
        manager._on_message(None, malformed)
        
        # Should pass to callback despite being invalid JSON
        on_message.assert_called_once_with(malformed)

    def test_plain_text_response_no_callback(self):
        """Test plain text response when no callback is set"""
        logger = Mock()
        manager = WebSocketManager(logger)  # No on_message callback
        
        plain_text = "Hello from server"
        manager._on_message(None, plain_text)
        
        # Should be logged since no callback
        logger.log.assert_called()


class TestHandshakeErrorHandling(unittest.TestCase):
    """Test error handling in handshake process"""

    def test_connection_error_logged(self):
        """Test that connection errors are logged"""
        logger = Mock()
        manager = WebSocketManager(logger)
        
        error_msg = "Connection refused"
        manager._on_error(None, error_msg)
        
        logger.log.assert_called()
        logged = str(logger.log.call_args_list)
        self.assertIn(error_msg, logged)

    def test_disconnect_on_close(self):
        """Test disconnect status on close"""
        logger = Mock()
        manager = WebSocketManager(logger)
        manager.connected = True
        
        manager._on_close(None, 1000, "Normal closure")
        
        self.assertFalse(manager.connected)

    def test_on_close_logs_code_and_message(self):
        """Test that close logs include code and message"""
        logger = Mock()
        manager = WebSocketManager(logger)
        
        close_code = 1000
        close_msg = "Normal closure"
        manager._on_close(None, close_code, close_msg)
        
        logged = str(logger.log.call_args_list)
        self.assertIn("1000", logged)
        self.assertIn("Normal closure", logged)

    def test_send_when_not_connected(self):
        """Test that sending when not connected is handled"""
        logger = Mock()
        manager = WebSocketManager(logger)
        manager.connected = False
        manager.ws_app = None
        
        manager.send_json({"action": "test"})
        
        logger.log.assert_called()
        error_log = str(logger.log.call_args_list)
        self.assertIn("not connected", error_log)

    def test_send_exception_handling(self):
        """Test that send exceptions are caught and logged"""
        logger = Mock()
        manager = WebSocketManager(logger)
        manager.connected = True
        manager.ws_app = Mock()
        manager.ws_app.send.side_effect = Exception("Send failed")
        
        manager.send_json({"action": "test"})
        
        logger.log.assert_called()
        error_logs = [str(call) for call in logger.log.call_args_list if "Send failed" in str(call)]
        self.assertGreater(len(error_logs), 0)


class TestHandshakeIntegration(unittest.TestCase):
    """Integration tests for full handshake flow"""

    def test_complete_handshake_flow(self):
        """Test complete handshake flow: connect -> open -> handshake send"""
        logger = Mock()
        on_status = Mock()
        manager = WebSocketManager(logger, on_status_change=on_status)
        
        # Simulate connection
        self.assertFalse(manager.connected)
        manager._on_open(None)
        self.assertTrue(manager.connected)
        
        # Verify status callback was called
        on_status.assert_called()

    def test_handshake_with_custom_config_integration(self):
        """Integration test: custom config -> connection -> handshake with custom values"""
        logger = Mock()
        custom_config = {
            "clientId": "integration-test-001",
            "clientVersion": "2.5.0",
            "capabilities": ["extended"]
        }
        manager = WebSocketManager(logger, handshake_config=custom_config)
        manager.ws_app = Mock()
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        # Verify custom values are in the sent handshake
        handshake = manager.send_json.call_args[0][0]
        self.assertEqual(handshake["clientId"], "integration-test-001")
        self.assertEqual(handshake["clientVersion"], "2.5.0")
        self.assertIn("extended", handshake["capabilities"])

    def test_config_update_before_connection(self):
        """Test updating config before establishing connection"""
        logger = Mock()
        manager = WebSocketManager(logger)
        original_config = manager.handshake_config.copy()
        
        new_config = {
            "clientId": "new-test-001",
            "clientVersion": "3.0.0",
            "capabilities": ["new_feature"]
        }
        manager.handshake_config = new_config
        
        manager.ws_app = Mock()
        manager.send_json = Mock()
        manager._on_open(None)
        
        handshake = manager.send_json.call_args[0][0]
        self.assertEqual(handshake["clientId"], "new-test-001")
        self.assertNotEqual(handshake["clientId"], original_config["clientId"])

    def test_multiple_capabilities_preserved(self):
        """Test that multiple capabilities are all preserved in handshake"""
        logger = Mock()
        capabilities = ["ping", "login", "subscribe", "echo", "custom"]
        config = {
            "clientId": "test",
            "clientVersion": "1.0.0",
            "capabilities": capabilities
        }
        manager = WebSocketManager(logger, handshake_config=config)
        manager.ws_app = Mock()
        manager.send_json = Mock()
        
        manager._on_open(None)
        
        handshake = manager.send_json.call_args[0][0]
        for cap in capabilities:
            self.assertIn(cap, handshake["capabilities"])


if __name__ == "__main__":
    unittest.main()
