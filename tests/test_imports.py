"""
Basic tests for an application.

This ensures all modules are importable and that the config is valid.
"""

def test_import_app():
    from telegram_alerts.application import TelegramAlertsApplication
    assert TelegramAlertsApplication

def test_config():
    from telegram_alerts.app_config import TelegramAlertsConfig

    config = TelegramAlertsConfig()
    assert isinstance(config.to_dict(), dict)

def test_ui():
    from telegram_alerts.app_ui import TelegramAlertsUI
    assert TelegramAlertsUI

def test_state():
    from telegram_alerts.app_state import TelegramAlertsState
    assert TelegramAlertsState