# Telegram-Alerts

<img src="https://upload.wikimedia.org/wikipedia/commons/8/82/Telegram_logo.svg" alt="Telegram-Alerts Icon" style="max-width: 100px;">

**Send configurable alerts and notifications to Telegram based on device tag values and thresholds.**

[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](https://github.com/getdoover/telegram-alerts)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](https://github.com/getdoover/telegram-alerts/blob/main/LICENSE)

[Getting Started](#getting-started) | [Configuration](#configuration) | [Developer](https://github.com/getdoover/telegram-alerts/blob/main/DEVELOPMENT.md) | [Need Help?](#need-help)

<br/>

## Overview

Telegram-Alerts is a Doover processor that monitors device data and sends real-time notifications to Telegram when configurable thresholds are exceeded. This enables operators, technicians, and stakeholders to receive instant alerts about critical conditions without needing to constantly monitor dashboards.

The processor integrates seamlessly with any Doover device or data channel, analyzing incoming tag values against user-defined thresholds. When a condition is met (such as temperature exceeding a limit or a sensor value dropping below a minimum), a customized alert message is immediately sent to your specified Telegram chat, group, or channel.

With built-in cooldown mechanisms at both per-threshold and global levels, Telegram-Alerts prevents notification spam while ensuring you never miss critical events. The flexible message templating system allows you to craft informative alerts that include the device name, tag value, threshold, and any other relevant context.

### Features

- **Configurable Alert Thresholds**: Define multiple thresholds with different conditions (>, <, =, !=, >=, <=) for any tag
- **Customizable Message Templates**: Create informative alerts using placeholders for tag name, value, threshold, and device name
- **Per-Threshold Cooldowns**: Prevent spam by setting minimum intervals between alerts for each threshold
- **Global Rate Limiting**: Apply an overall rate limit across all alerts from a device
- **Silent Mode**: Send notifications without sound for non-urgent alerts
- **Device Name Inclusion**: Automatically include the source device name in alert messages
- **Multiple Condition Types**: Support for greater than, less than, equals, not equals, and their inclusive variants

<br/>

## Getting Started

### Prerequisites

Before using Telegram-Alerts, you need to set up a Telegram bot:

1. **Create a Telegram Bot**: Open Telegram and search for [@BotFather](https://t.me/BotFather). Send `/newbot` and follow the prompts to create your bot. Save the **bot token** provided.

2. **Get Your Chat ID**: Add your bot to the chat, group, or channel where you want to receive alerts. To find the chat ID:
   - For personal chats: Send a message to your bot, then visit `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates` to see the chat ID
   - For groups: Add the bot to the group and use the same method above
   - For channels: Add the bot as an administrator and use `@channelusername` or the numeric ID

3. **A Doover Account**: Ensure you have access to the Doover platform with devices generating data

### Installation

1. Navigate to your Doover organization's app library
2. Find "Telegram-Alerts" and add it to your deployment
3. Configure the processor with your Telegram bot token and chat ID
4. Define your alert thresholds based on the tags available from your devices

### Quick Start

1. Enter your Telegram bot token (from @BotFather)
2. Enter the chat/group/channel ID where alerts should be sent
3. Add at least one alert threshold:
   - Select the tag name to monitor
   - Choose a condition (e.g., `greater_than`)
   - Set the threshold value
4. Save the configuration and the processor will begin monitoring

<br/>

## Configuration

| Setting | Description | Default |
|---------|-------------|---------|
| **Telegram Bot Token** | Your Telegram bot token from @BotFather | *Required* |
| **Telegram Chat ID** | The chat/group/channel ID to send alerts to | *Required* |
| **Alert Thresholds** | Array of threshold configurations (see below) | *Required* |
| **Global Cooldown Minutes** | Minimum time between any alerts (global rate limit) | `1` |
| **Include Device Name** | Include the device name in alert messages | `true` |
| **Silent Mode** | Send Telegram messages silently (no notification sound) | `false` |

### Alert Threshold Configuration

Each threshold in the `alert_thresholds` array has the following options:

| Setting | Description | Default |
|---------|-------------|---------|
| **Tag Name** | The tag name to monitor for threshold violations | *Required* |
| **Condition** | The comparison condition (`greater_than`, `less_than`, `equals`, `not_equals`, `greater_or_equal`, `less_or_equal`) | `greater_than` |
| **Threshold Value** | The numeric value to compare against | `0.0` |
| **Message Template** | Custom message with placeholders: `{tag_name}`, `{value}`, `{threshold}`, `{device_name}` | `Alert: {tag_name} is {value} (threshold: {threshold})` |
| **Cooldown Minutes** | Minimum time between alerts for this specific threshold | `15` |
| **Enabled** | Whether this threshold is active | `true` |

### Example Configuration

```json
{
  "telegram_bot_token": "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz",
  "telegram_chat_id": "-1001234567890",
  "alert_thresholds": [
    {
      "tag_name": "temperature",
      "condition": "greater_than",
      "threshold_value": 85.0,
      "message_template": "High Temperature Alert: {tag_name} has reached {value}C (limit: {threshold}C)",
      "cooldown_minutes": 30,
      "enabled": true
    },
    {
      "tag_name": "battery_level",
      "condition": "less_than",
      "threshold_value": 20.0,
      "message_template": "Low Battery Warning: {device_name} battery is at {value}%",
      "cooldown_minutes": 60,
      "enabled": true
    },
    {
      "tag_name": "error_count",
      "condition": "greater_or_equal",
      "threshold_value": 5,
      "message_template": "Error Threshold Reached: {device_name} has {value} errors",
      "cooldown_minutes": 15,
      "enabled": true
    }
  ],
  "global_cooldown_minutes": 1,
  "include_device_name": true,
  "silent_mode": false
}
```

<br/>

## Tags

This processor monitors incoming tags from connected devices but does not expose additional status tags of its own. The processor reads tag data from channel messages and evaluates them against configured thresholds.

### Monitored Tags

Any numeric tag from your device data can be monitored. Common examples include:

| Tag | Description |
|-----|-------------|
| **temperature** | Device or environmental temperature readings |
| **humidity** | Humidity sensor values |
| **battery_level** | Battery percentage or voltage |
| **pressure** | Pressure sensor readings |
| **error_count** | Count of errors or faults |
| **signal_strength** | Wireless signal quality metrics |

<br/>

## How It Works

1. **Message Reception**: The processor is triggered when a channel message containing tag data is received from a connected device or data source.

2. **Tag Extraction**: The processor extracts tag values from the incoming message data, looking for tags either at the root level or nested under a `tags` key.

3. **Threshold Evaluation**: Each configured threshold is checked against the corresponding tag value. If the tag exists and meets the specified condition, an alert is triggered.

4. **Cooldown Check**: Before sending an alert, the processor checks both the per-threshold cooldown and the global cooldown to prevent notification spam.

5. **Alert Dispatch**: If cooldowns have passed, the processor formats the message using the configured template and sends it to the specified Telegram chat via the Telegram Bot API.

6. **Cooldown Update**: After successfully sending an alert, the cooldown timestamps are updated to enforce rate limiting for subsequent alerts.

<br/>

## Integrations

This processor works with:

- **Telegram**: Sends alerts via the Telegram Bot API to chats, groups, or channels
- **Doover Devices**: Monitors tag data from any Doover-connected device
- **Doover Channels**: Subscribes to channel messages containing device data
- **@BotFather**: Uses Telegram bots created through the official BotFather service

<br/>

## Need Help?

- Email: support@doover.com
- [Doover Documentation](https://docs.doover.com)
- [App Developer Documentation](https://github.com/getdoover/telegram-alerts/blob/main/DEVELOPMENT.md)
- [Telegram Bot API Documentation](https://core.telegram.org/bots/api)

<br/>

## Version History

### v0.1.0 (Current)
- Initial release
- Configurable alert thresholds with multiple condition types
- Per-threshold and global cooldown mechanisms
- Customizable message templates with placeholder support
- Silent mode for non-intrusive notifications
- Device name inclusion in alert messages
- Telegram Bot API integration

<br/>

## License

This app is licensed under the [Apache License 2.0](https://github.com/getdoover/telegram-alerts/blob/main/LICENSE).
