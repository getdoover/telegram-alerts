from pathlib import Path

from pydoover import config


class AlertThreshold(config.Object):
    """Configuration for a single alert threshold."""

    def __init__(self):
        super().__init__("Alert Threshold")
        self.tag_name = config.String(
            "Tag Name",
            description="The tag name to monitor for threshold violations",
        )
        self.condition = config.Enum(
            "Condition",
            description="The comparison condition for the threshold",
            choices=["greater_than", "less_than", "equals", "not_equals", "greater_or_equal", "less_or_equal"],
            default="greater_than",
        )
        self.threshold_value = config.Number(
            "Threshold Value",
            description="The value to compare against",
            default=0.0,
        )
        self.message_template = config.String(
            "Message Template",
            description="Message template. Use {tag_name}, {value}, {threshold}, {device_name} placeholders",
            default="Alert: {tag_name} is {value} (threshold: {threshold})",
        )
        self.cooldown_minutes = config.Integer(
            "Cooldown Minutes",
            description="Minimum time between alerts for this threshold (prevents spam)",
            default=15,
        )
        self.enabled = config.Boolean(
            "Enabled",
            description="Whether this threshold is active",
            default=True,
        )


class TelegramAlertsConfig(config.Schema):
    """Configuration schema for the Telegram Alerts processor."""

    def __init__(self):
        # Telegram Bot settings
        self.bot_token = config.String(
            "Telegram Bot Token",
            description="Your Telegram bot token from @BotFather",
        )
        self.chat_id = config.String(
            "Telegram Chat ID",
            description="The chat/group/channel ID to send alerts to",
        )

        # Alert thresholds - array of configurable thresholds
        self.thresholds = config.Array(
            "Alert Thresholds",
            element=AlertThreshold(),
            description="Configure thresholds that trigger alerts",
        )

        # Global settings
        self.global_cooldown_minutes = config.Integer(
            "Global Cooldown Minutes",
            description="Minimum time between any alerts (global rate limit)",
            default=1,
        )
        self.include_device_name = config.Boolean(
            "Include Device Name",
            description="Include the device name in alert messages",
            default=True,
        )
        self.silent_mode = config.Boolean(
            "Silent Mode",
            description="Send Telegram messages silently (no notification sound)",
            default=False,
        )


def export():
    TelegramAlertsConfig().export(Path(__file__).parents[2] / "doover_config.json", "telegram_alerts")


if __name__ == "__main__":
    export()
