from pydoover.docker import run_app

from .application import TelegramAlertsApplication
from .app_config import TelegramAlertsConfig

def main():
    """
    Run the application.
    """
    run_app(TelegramAlertsApplication(config=TelegramAlertsConfig()))
