from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

KNOWLEDGE = "knowledge"
DRAFTS = "drafts"
QUEUE = "queue"
LOGS = "logs"
REPORTS = "reports/daily"
STATE = "state"
CONNECTORS = "connectors"
SAMPLES = "samples"
ADS_DROP = "ads"
GMAIL_INBOX = "inbox/gmail"
FACEBOOK_INBOX = "inbox/facebook"

AUDIT_LOG = "logs/audit.jsonl"
MODE_FILE = "state/mode"
KILL_SWITCH_FILE = "state/kill_switch"
LIMITS_FILE = "state/limits.json"
LANE_CONFIG_FILE = "state/lane_config.json"
USAGE_FILE = "state/usage.json"
