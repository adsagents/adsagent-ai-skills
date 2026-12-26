"""Workflow, channel and clause patterns shared by the skill routing model."""

from __future__ import annotations

import re

_RELIABILITY = re.compile(
    r"\b(?:429|503|retry-after|retry|fan[- ]?out|partial|timeout|timed[- ]out|"
    r"verification_pending|operator review)\b|"
    r"限流|重试|超时|部分完成|服务不可用",
    re.IGNORECASE,
)
_STALE_SESSION = re.compile(r"\bstale[-_ ]sessions?\b|\bsession is stale\b", re.IGNORECASE)
_SETUP = re.compile(
    r"\b(?:connect|install|setup|oauth|mcp token|reconnect|authorization)\b|"
    r"连接|安装|鉴权|授权|重新注册",
    re.IGNORECASE,
)
_DIAGNOSIS = re.compile(
    r"\b(?:deep diagnosis|diagnosis|diagnostic|account health check|"
    r"health check|account audit|audit)\b|"
    r"深度诊断|诊断|体检|审计|账户检查",
    re.IGNORECASE,
)
_SCHEDULED = re.compile(
    r"\b(?:scheduled task|schedule|automation|cron|heartbeat|reminder)\b|"
    r"定时任务|自动任务|提醒|心跳",
    re.IGNORECASE,
)
_NOTIFICATIONS = re.compile(
    r"\b(?:notification|webhook|feishu|telegram|email alert)\b|"
    r"通知|飞书|电报|邮件告警",
    re.IGNORECASE,
)
_META = re.compile(
    r"\b(?:meta|facebook|fb)(?:\s+(?:ads?|ad\s*sets?|campaigns?|templates?))?\b|"
    r"脸书|Meta\s*广告",
    re.IGNORECASE,
)
_META_NAME = re.compile(
    r"\b(?:meta|facebook|fb)\b|脸书|Meta\s*广告",
    re.IGNORECASE,
)
_TEMPLATE_TOOL = re.compile(
    r"\btemplates_(?:reverse_engineer|create|list|get|update|delete)\b",
    re.IGNORECASE,
)
_GOOGLE = re.compile(
    r"\b(?:google ads?|adwords|pmax|mcc)\b|谷歌广告",
    re.IGNORECASE,
)
_TIKTOK = re.compile(
    r"\b(?:tiktok ads?|tt ads?)\b|抖音海外|TikTok广告",
    re.IGNORECASE,
)
_META_WRITE = re.compile(
    r"\b(?:create|copy|clone|recreate|append|change|update|pause|activate|"
    r"budget|targeting|launch|modify)\b|"
    r"创建|复制|克隆|追加|修改|暂停|开启|预算|定向|投放",
    re.IGNORECASE,
)
_CLAUSE_BREAK = re.compile(r"[.!?;:,\n。！？；：，]")
_ADSAGENT = re.compile(r"\badsagent\b", re.IGNORECASE)
