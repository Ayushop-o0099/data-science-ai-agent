import json
import re
from pathlib import Path

from services.config import config


class UserProfile:
    """Small cross-session memory for explicit user facts and preferences."""

    NAME_PATTERNS = [
        re.compile(r"\bmy name is\s+([\w][\w .'-]{0,49})", re.IGNORECASE),
        re.compile(r"\bcall me\s+([\w][\w .'-]{0,49})", re.IGNORECASE),
    ]

    def __init__(self):
        self.path = Path(config.USER_PROFILE_PATH)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._migrate_from_conversations()

    def get(self):
        if not self.path.exists():
            return {}
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def learn_from_message(self, message):
        profile = self.get()
        for pattern in self.NAME_PATTERNS:
            match = pattern.search(message)
            if not match:
                continue
            name = re.split(r"[,.!?\n]", match.group(1), maxsplit=1)[0].strip(" '-_")
            if name and len(name.split()) <= 5:
                profile["name"] = name.title()
                self._save(profile)
                break
        return profile

    def context(self):
        profile = self.get()
        if not profile:
            return "No saved user profile facts."
        return "\n".join(f"- {key.replace('_', ' ').title()}: {value}" for key, value in profile.items())

    def _migrate_from_conversations(self):
        conversation_dir = Path(config.MEMORY_PATH)
        if not conversation_dir.exists():
            return
        for path in sorted(conversation_dir.glob("*.json"), key=lambda item: item.stat().st_mtime):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                messages = data if isinstance(data, list) else data.get("messages", [])
                for item in messages:
                    if item.get("role") == "user":
                        self.learn_from_message(str(item.get("content", "")))
            except (json.JSONDecodeError, OSError):
                continue

    def _save(self, profile):
        self.path.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
