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
FACEBOOK_INBOX = "inbox/facebook"

AUDIT_LOG = "logs/audit.jsonl"
MODE_FILE = "state/mode"
KILL_SWITCH_FILE = "state/kill_switch"
LIMITS_FILE = "state/limits.json"
LANE_CONFIG_FILE = "state/lane_config.json"
REPLIES_FILE = "state/replies.json"
MAIL_TEMPLATES_FILE = "state/mail_templates.json"
MAIL_WATCH_FILE = "state/mail_watch.json"
MAIL_SEEN_FILE = "state/mail_seen.json"
POST_TEMPLATES_FILE = "state/post_templates.json"
PAGE_FILE = "state/facebook_page.json"
PAGE_KEY_FILE = "state/facebook_page.key"
USAGE_FILE = "state/usage.json"
FOLDERS_FILE = "state/folders.json"
PROFILE_FILE = "state/profile.json"
SKIPPED_FILE = "state/skipped.json"
MODEL_FILE = "state/model"
INBOX = "inbox"
TASKS = "tasks"
LEARNING = "learning"
WORK = "knowledge/work"
GUIDELINES_FILE = "knowledge/guidelines.md"
