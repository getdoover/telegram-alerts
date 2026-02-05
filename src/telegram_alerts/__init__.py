from .application import TelegramAlertsProcessor
from .app_config import TelegramAlertsConfig


def handler(event, context):
    """Lambda handler entry point for the Telegram Alerts processor."""
    processor = TelegramAlertsProcessor(**event)
    processor.execute()
