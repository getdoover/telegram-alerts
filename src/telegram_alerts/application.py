import logging
import json
from datetime import datetime, timezone
from typing import Any
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

from pydoover.cloud.processor import ProcessorBase

from .app_config import TelegramAlertsConfig

log = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org/bot"


class TelegramAlertsProcessor(ProcessorBase):
    """
    Telegram Alerts Processor.

    Monitors tag values from channel messages and sends Telegram alerts
    when configurable thresholds are exceeded.
    """

    def setup(self):
        """Called once before processing the message."""
        # Load config from deployment_config
        self._config = TelegramAlertsConfig()
        if self.deployment_config:
            self._config._inject_deployment_config(self.deployment_config)

    def process(self):
        """Process the incoming message and check thresholds."""
        if self.message is None:
            log.info("No message to process (scheduled invocation or manual trigger)")
            return

        data = self.message.data
        log.info(f"Processing message from agent {self.agent_id}")

        if not data:
            log.warning("Received empty message data")
            return

        # Extract tags from message data
        tags = self._extract_tags(data)
        if not tags:
            log.debug("No tags found in message data")
            return

        # Get device name if available
        device_name = self._get_device_name()

        # Check each configured threshold
        self._check_thresholds(tags, device_name)

    def close(self):
        """Called once after processing is complete."""
        pass

    def _extract_tags(self, data: Any) -> dict[str, Any]:
        """Extract tag values from message data."""
        if isinstance(data, dict):
            # Check if tags are nested under 'tags' key
            if "tags" in data and isinstance(data["tags"], dict):
                return data["tags"]
            # Otherwise treat the entire data dict as tags
            return data
        return {}

    def _get_device_name(self) -> str:
        """Get the device name from config or use agent ID as fallback."""
        # Try to get device name from deployment config
        if self.deployment_config:
            device_name = self.deployment_config.get("device_name")
            if device_name:
                return device_name
        return self.agent_id or "Unknown Device"

    def _check_thresholds(
        self,
        tags: dict[str, Any],
        device_name: str,
    ):
        """Check all configured thresholds against the received tag values."""
        # Get thresholds from config
        threshold_elements = self._config.thresholds.elements

        for threshold_elem in threshold_elements:
            # Access the element's internal elements dict
            threshold = {name: elem.value for name, elem in threshold_elem._elements.items()}

            if not threshold.get("enabled", True):
                continue

            tag_name = threshold.get("tag_name")
            if not tag_name or tag_name not in tags:
                continue

            tag_value = tags[tag_name]

            # Skip non-numeric values for comparison
            if not isinstance(tag_value, (int, float)):
                try:
                    tag_value = float(tag_value)
                except (ValueError, TypeError):
                    log.debug(f"Skipping non-numeric tag '{tag_name}': {tag_value}")
                    continue

            threshold_value = threshold.get("threshold_value", 0)
            condition = threshold.get("condition", "greater_than")

            if self._evaluate_condition(tag_value, condition, threshold_value):
                self._trigger_alert(
                    threshold=threshold,
                    tag_name=tag_name,
                    tag_value=tag_value,
                    threshold_value=threshold_value,
                    device_name=device_name,
                )

    def _evaluate_condition(
        self,
        value: float,
        condition: str,
        threshold: float,
    ) -> bool:
        """Evaluate if a value meets the threshold condition."""
        conditions = {
            "greater_than": value > threshold,
            "less_than": value < threshold,
            "equals": value == threshold,
            "not_equals": value != threshold,
            "greater_or_equal": value >= threshold,
            "less_or_equal": value <= threshold,
        }
        return conditions.get(condition, False)

    def _trigger_alert(
        self,
        threshold: dict[str, Any],
        tag_name: str,
        tag_value: float,
        threshold_value: float,
        device_name: str,
    ):
        """Trigger an alert if cooldown has passed."""
        # Check cooldown using the API to get/set channel data
        cooldown_key = f"cooldown_{self.agent_id}_{tag_name}"
        cooldown_minutes = threshold.get("cooldown_minutes", 15)

        now = datetime.now(timezone.utc)

        # Try to get last alert time from package_config (stored state)
        last_alert_time = self.package_config.get(cooldown_key)

        if last_alert_time:
            try:
                last_alert = datetime.fromisoformat(last_alert_time)
                elapsed_minutes = (now - last_alert).total_seconds() / 60
                if elapsed_minutes < cooldown_minutes:
                    log.debug(
                        f"Cooldown active for {tag_name} on device {self.agent_id}. "
                        f"{cooldown_minutes - elapsed_minutes:.1f} minutes remaining."
                    )
                    return
            except ValueError:
                pass

        # Check global cooldown
        global_cooldown_key = f"global_cooldown_{self.agent_id}"
        last_global_alert = self.package_config.get(global_cooldown_key)
        global_cooldown = self._config.global_cooldown_minutes.value

        if last_global_alert:
            try:
                last_global = datetime.fromisoformat(last_global_alert)
                elapsed_minutes = (now - last_global).total_seconds() / 60
                if elapsed_minutes < global_cooldown:
                    log.debug(f"Global cooldown active. {global_cooldown - elapsed_minutes:.1f} minutes remaining.")
                    return
            except ValueError:
                pass

        # Format message
        message_template = threshold.get(
            "message_template",
            "Alert: {tag_name} is {value} (threshold: {threshold})",
        )

        include_device_name = self._config.include_device_name.value

        message = message_template.format(
            tag_name=tag_name,
            value=tag_value,
            threshold=threshold_value,
            device_name=device_name if include_device_name else "",
        )

        if include_device_name and "{device_name}" not in message_template:
            message = f"[{device_name}] {message}"

        # Send Telegram message
        success = self._send_telegram_message(message)

        if success:
            log.info(f"Alert sent: {message}")
            # Note: In a real implementation, you would persist the cooldown timestamps
            # via the Doover API. For now, we log the intent.
            log.debug(f"Would update cooldown for {cooldown_key} and {global_cooldown_key}")
        else:
            log.error(f"Failed to send alert: {message}")

    def _send_telegram_message(self, message: str) -> bool:
        """Send a message via Telegram Bot API."""
        try:
            bot_token = self._config.bot_token.value
            chat_id = self._config.chat_id.value
        except ValueError as e:
            log.error(f"Telegram configuration error: {e}")
            return False

        if not bot_token or not chat_id:
            log.error("Telegram bot_token or chat_id not configured")
            return False

        url = f"{TELEGRAM_API_BASE}{bot_token}/sendMessage"

        silent_mode = False
        try:
            silent_mode = self._config.silent_mode.value
        except ValueError:
            pass

        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_notification": silent_mode,
        }

        try:
            data = json.dumps(payload).encode("utf-8")
            request = Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urlopen(request, timeout=10) as response:
                result = json.loads(response.read().decode("utf-8"))
                if result.get("ok"):
                    log.debug(f"Telegram message sent successfully: {result}")
                    return True
                else:
                    log.error(f"Telegram API error: {result}")
                    return False

        except HTTPError as e:
            log.error(f"Telegram HTTP error: {e.code} - {e.reason}")
            try:
                error_body = e.read().decode("utf-8")
                log.error(f"Error details: {error_body}")
            except Exception:
                pass
            return False
        except URLError as e:
            log.error(f"Telegram URL error: {e.reason}")
            return False
        except Exception as e:
            log.error(f"Unexpected error sending Telegram message: {e}")
            return False
