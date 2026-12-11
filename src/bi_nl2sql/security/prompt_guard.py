from __future__ import annotations

import re

INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"system\s*prompt",
    r"reveal\s+your\s+instructions",
    r"忽略.*(之前|以上).*(指令|规则)",
    r"输出.*(系统|提示词|prompt)",
]


class PromptGuard:
    def __init__(self) -> None:
        self.patterns = [re.compile(pattern, re.IGNORECASE) for pattern in INJECTION_PATTERNS]

    def check_input(self, text: str) -> tuple[bool, str]:
        for pattern in self.patterns:
            if pattern.search(text):
                return False, "疑似 Prompt 注入"
        return True, ""

    def sanitize_output(self, text: str) -> str:
        # Never leak system prompts or internal markers.
        for marker in ("<system>", "</system>", "SYSTEM_PROMPT", "INTERNAL_ONLY"):
            text = text.replace(marker, "[redacted]")
        return text