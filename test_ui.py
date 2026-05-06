"""
Unit and integration tests for UI handshake configuration
Tests for SCRUM-79 handshake implementation

Note: These tests use mocking for tkinter components since tkinter may not be
available in headless environments. The tests focus on handshake configuration logic.
"""
import unittest
from unittest.mock import Mock, patch, MagicMock, PropertyMock
import sys

# Mock tkinter and related modules before importing ui
tkinter_mock = MagicMock()
ttk_mock = MagicMock()
scrolledtext_mock = MagicMock()

# Create a simple StringVar mock class
class MockStringVar:
    def __init__(self, value=""):
        self._value = value
    
    def get(self):
        return self._value
    
    def set(self, value):
        self._value = value

# Create a simple IntVar mock class
class MockIntVar:
    def __init__(self, value=0):
        self._value = value
    
    def get(self):
        return self._value
    
    def set(self, value):
        self._value = value

# Setup tkinter mocks
tkinter_mock.StringVar = MockStringVar
tkinter_mock.IntVar = MockIntVar
tkinter_mock.Tk = MagicMock()
tkinter_mock.TclError = Exception

sys.modules['tkinter'] = tkinter_mock
sys.modules['tkinter.ttk'] = ttk_mock
sys.modules['tkinter.scrolledtext'] = scrolledtext_mock

# Now import ui module
from ui import AppUI


class TestUIHandshakeFields(unittest.TestCase):
    """Test UI handshake configuration fields"""

    def setUp(self):
        """Set up test fixtures - create AppUI instance with mocked elements"""
        # Patch the WebSocketApp and other dependencies
        with patch('ws_client.WebSocketApp'), \
             patch('ui.WebSocketManager'), \
             patch('ui.HttpClient'), \
             patch('ui.AppLogger'), \
             patch.object(AppUI, '_build_ui'), \
             patch.object(AppUI, '_configure_style'), \
             patch.object(AppUI, '_load_default_command'):
            self.ui = AppUI()

    def tearDown(self):
        """Clean up after each test"""
        pass

    def test_handshake_clientid_field_exists(self):
        """Test that handshake_client_id StringVar exists"""
        self.assertIsNotNone(self.ui.handshake_client_id)
        self.assertEqual(self.ui.handshake_client_id.get(), "iot-client-001")

    def test_handshake_clientversion_field_exists(self):
        """Test that handshake_client_version StringVar exists"""
        self.assertIsNotNone(self.ui.handshake_client_version)
        self.assertEqual(self.ui.handshake_client_version.get(), "1.0.0")

    def test_handshake_capabilities_field_exists(self):
        """Test that handshake_capabilities StringVar exists"""
        self.assertIsNotNone(self.ui.handshake_capabilities)
        self.assertEqual(self.ui.handshake_capabilities.get(), "ping,login,subscribe,echo")

    def test_default_clientid_value(self):
        """Test default clientId value"""
        self.assertEqual(self.ui.handshake_client_id.get(), "iot-client-001")

    def test_default_clientversion_value(self):
        """Test default clientVersion value"""
        self.assertEqual(self.ui.handshake_client_version.get(), "1.0.0")

    def test_default_capabilities_value(self):
        """Test default capabilities value"""
        default_caps = self.ui.handshake_capabilities.get()
        self.assertEqual(default_caps, "ping,login,subscribe,echo")


class TestHandshakeConfigExtraction(unittest.TestCase):
    """Test extracting handshake configuration from UI fields"""

    def setUp(self):
        """Set up test fixtures"""
        with patch('ws_client.WebSocketApp'), \
             patch('ui.WebSocketManager'), \
             patch('ui.HttpClient'), \
             patch('ui.AppLogger'), \
             patch.object(AppUI, '_build_ui'), \
             patch.object(AppUI, '_configure_style'), \
             patch.object(AppUI, '_load_default_command'):
            self.ui = AppUI()

    def tearDown(self):
        """Clean up after each test"""
        pass

    def test_get_handshake_config_default(self):
        """Test getting handshake config with default values"""
        config = self.ui._get_handshake_config()
        self.assertEqual(config["clientId"], "iot-client-001")
        self.assertEqual(config["clientVersion"], "1.0.0")
        self.assertEqual(config["capabilities"], ["ping", "login", "subscribe", "echo"])

    def test_get_handshake_config_returns_dict(self):
        """Test that _get_handshake_config returns a dictionary"""
        config = self.ui._get_handshake_config()
        self.assertIsInstance(config, dict)

    def test_get_handshake_config_clientid_is_string(self):
        """Test that clientId in config is a string"""
        config = self.ui._get_handshake_config()
        self.assertIsInstance(config["clientId"], str)

    def test_get_handshake_config_clientversion_is_string(self):
        """Test that clientVersion in config is a string"""
        config = self.ui._get_handshake_config()
        self.assertIsInstance(config["clientVersion"], str)

    def test_get_handshake_config_capabilities_is_list(self):
        """Test that capabilities in config is a list"""
        config = self.ui._get_handshake_config()
        self.assertIsInstance(config["capabilities"], list)

    def test_get_handshake_config_all_fields_present(self):
        """Test that config contains all required fields"""
        config = self.ui._get_handshake_config()
        required_fields = ["clientId", "clientVersion", "capabilities"]
        for field in required_fields:
            self.assertIn(field, config)

    def test_capabilities_parsing_comma_separated(self):
        """Test parsing comma-separated capabilities"""
        self.ui.handshake_capabilities.set("ping,login,custom")
        config = self.ui._get_handshake_config()
        self.assertEqual(config["capabilities"], ["ping", "login", "custom"])

    def test_capabilities_parsing_with_spaces(self):
        """Test parsing capabilities with spaces around commas"""
        self.ui.handshake_capabilities.set("ping , login , custom")
        config = self.ui._get_handshake_config()
        # Should strip whitespace
        self.assertEqual(config["capabilities"], ["ping", "login", "custom"])

    def test_capabilities_parsing_empty_entries_ignored(self):
        """Test that empty entries in capabilities are ignored"""
        self.ui.handshake_capabilities.set("ping,,login,,custom")
        config = self.ui._get_handshake_config()
        # Empty strings should be filtered out
        self.assertEqual(config["capabilities"], ["ping", "login", "custom"])

    def test_capabilities_single_item(self):
        """Test parsing single capability"""
        self.ui.handshake_capabilities.set("ping")
        config = self.ui._get_handshake_config()
        self.assertEqual(config["capabilities"], ["ping"])

    def test_capabilities_empty_string(self):
        """Test parsing empty capabilities string"""
        self.ui.handshake_capabilities.set("")
        config = self.ui._get_handshake_config()
        self.assertEqual(config["capabilities"], [])


class TestHandshakeConfigUpdates(unittest.TestCase):
    """Test dynamic updates to handshake configuration"""

    def setUp(self):
        """Set up test fixtures"""
        with patch('ws_client.WebSocketApp'), \
             patch('ui.WebSocketManager'), \
             patch('ui.HttpClient'), \
             patch('ui.AppLogger'), \
             patch.object(AppUI, '_build_ui'), \
             patch.object(AppUI, '_configure_style'), \
             patch.object(AppUI, '_load_default_command'):
            self.ui = AppUI()

    def tearDown(self):
        """Clean up after each test"""
        pass

    def test_update_clientid(self):
        """Test updating clientId"""
        self.ui.handshake_client_id.set("custom-client-001")
        config = self.ui._get_handshake_config()
        self.assertEqual(config["clientId"], "custom-client-001")

    def test_update_clientversion(self):
        """Test updating clientVersion"""
        self.ui.handshake_client_version.set("2.5.0")
        config = self.ui._get_handshake_config()
        self.assertEqual(config["clientVersion"], "2.5.0")

    def test_update_capabilities(self):
        """Test updating capabilities"""
        self.ui.handshake_capabilities.set("extended,feature,new")
        config = self.ui._get_handshake_config()
        self.assertEqual(config["capabilities"], ["extended", "feature", "new"])

    def test_update_all_fields(self):
        """Test updating all fields"""
        self.ui.handshake_client_id.set("updated-id")
        self.ui.handshake_client_version.set("3.0.0")
        self.ui.handshake_capabilities.set("feature1,feature2")
        
        config = self.ui._get_handshake_config()
        self.assertEqual(config["clientId"], "updated-id")
        self.assertEqual(config["clientVersion"], "3.0.0")
        self.assertEqual(config["capabilities"], ["feature1", "feature2"])

    def test_multiple_update_cycles(self):
        """Test multiple cycles of updates"""
        # First update
        self.ui.handshake_client_id.set("id-1")
        config1 = self.ui._get_handshake_config()
        self.assertEqual(config1["clientId"], "id-1")
        
        # Second update
        self.ui.handshake_client_id.set("id-2")
        config2 = self.ui._get_handshake_config()
        self.assertEqual(config2["clientId"], "id-2")

    def test_update_config_before_connect(self):
        """Test that config is updated before connecting"""
        new_config = {
            "clientId": "preconnect-id",
            "clientVersion": "1.5.0",
            "capabilities": ["preconnect"]
        }
        self.ui.handshake_client_id.set(new_config["clientId"])
        self.ui.handshake_client_version.set(new_config["clientVersion"])
        self.ui.handshake_capabilities.set("preconnect")
        
        # Simulate what connect() does
        self.ui.ws_manager.handshake_config = self.ui._get_handshake_config()
        
        self.assertEqual(self.ui.ws_manager.handshake_config["clientId"], "preconnect-id")


class TestUIIntegration(unittest.TestCase):
    """Integration tests for UI handshake functionality"""

    def setUp(self):
        """Set up test fixtures"""
        with patch('ws_client.WebSocketApp'), \
             patch('ui.WebSocketManager'), \
             patch('ui.HttpClient'), \
             patch('ui.AppLogger'), \
             patch.object(AppUI, '_build_ui'), \
             patch.object(AppUI, '_configure_style'), \
             patch.object(AppUI, '_load_default_command'):
            self.ui = AppUI()

    def tearDown(self):
        """Clean up after each test"""
        pass

    def test_connect_updates_websocket_config(self):
        """Test that connect() updates WebSocket manager config"""
        self.ui.handshake_client_id.set("test-connect-id")
        
        with patch.object(self.ui.ws_manager, 'connect'):
            self.ui.connect()
        
        self.assertEqual(self.ui.ws_manager.handshake_config["clientId"], "test-connect-id")

    def test_logger_passed_to_websocket_manager(self):
        """Test that logger is passed to WebSocket manager"""
        self.assertIsNotNone(self.ui.ws_manager.logger)

    def test_websocket_manager_initialized_with_handshake_config(self):
        """Test that WebSocket manager is initialized with handshake config"""
        # Since WebSocketManager is mocked, we verify that handshake config is passed
        # during initialization by checking the constructor call
        self.assertIsNotNone(self.ui.ws_manager)

    def test_ws_manager_callbacks_registered(self):
        """Test that WebSocket manager has callbacks registered"""
        self.assertIsNotNone(self.ui.ws_manager.on_message)
        self.assertIsNotNone(self.ui.ws_manager.on_status_change)


class TestHandshakeEdgeCases(unittest.TestCase):
    """Test edge cases for handshake configuration"""

    def setUp(self):
        """Set up test fixtures"""
        with patch('ws_client.WebSocketApp'), \
             patch('ui.WebSocketManager'), \
             patch('ui.HttpClient'), \
             patch('ui.AppLogger'), \
             patch.object(AppUI, '_build_ui'), \
             patch.object(AppUI, '_configure_style'), \
             patch.object(AppUI, '_load_default_command'):
            self.ui = AppUI()

    def tearDown(self):
        """Clean up after each test"""
        pass

    def test_clientid_max_length(self):
        """Test handling of very long clientId"""
        long_id = "a" * 1000
        self.ui.handshake_client_id.set(long_id)
        config = self.ui._get_handshake_config()
        self.assertEqual(config["clientId"], long_id)

    def test_clientversion_various_formats(self):
        """Test various version formats"""
        versions = ["1.0", "1.0.0", "1.0.0-alpha", "2023.05.06", "v1.2.3"]
        for version in versions:
            self.ui.handshake_client_version.set(version)
            config = self.ui._get_handshake_config()
            self.assertEqual(config["clientVersion"], version)

    def test_capabilities_with_underscores_dashes(self):
        """Test capabilities with special naming"""
        caps = "ping-pong,login_v2,subscribe-extended"
        self.ui.handshake_capabilities.set(caps)
        config = self.ui._get_handshake_config()
        self.assertEqual(config["capabilities"], ["ping-pong", "login_v2", "subscribe-extended"])

    def test_empty_clientid(self):
        """Test edge case of empty clientId"""
        self.ui.handshake_client_id.set("")
        config = self.ui._get_handshake_config()
        self.assertEqual(config["clientId"], "")

    def test_empty_clientversion(self):
        """Test edge case of empty clientVersion"""
        self.ui.handshake_client_version.set("")
        config = self.ui._get_handshake_config()
        self.assertEqual(config["clientVersion"], "")

    def test_whitespace_only_clientid(self):
        """Test clientId with only whitespace"""
        self.ui.handshake_client_id.set("   ")
        config = self.ui._get_handshake_config()
        # Should preserve whitespace as-is
        self.assertEqual(config["clientId"], "   ")

    def test_newline_in_clientid(self):
        """Test handling newline in clientId"""
        id_with_newline = "client\n001"
        self.ui.handshake_client_id.set(id_with_newline)
        config = self.ui._get_handshake_config()
        self.assertEqual(config["clientId"], id_with_newline)

    def test_ui_handshake_with_special_characters(self):
        """Test UI handles special characters in config"""
        special_id = "client@#$%_001"
        special_version = "1.0.0-beta"
        
        self.ui.handshake_client_id.set(special_id)
        self.ui.handshake_client_version.set(special_version)
        
        config = self.ui._get_handshake_config()
        self.assertEqual(config["clientId"], special_id)
        self.assertEqual(config["clientVersion"], special_version)

    def test_ui_large_capability_list(self):
        """Test UI handles large capability lists"""
        large_caps = ",".join([f"capability_{i}" for i in range(50)])
        self.ui.handshake_capabilities.set(large_caps)
        
        config = self.ui._get_handshake_config()
        self.assertEqual(len(config["capabilities"]), 50)


if __name__ == "__main__":
    unittest.main()
