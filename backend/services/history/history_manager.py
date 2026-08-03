"""History manager for conversation history persistence."""

import json
import logging
import os
import time
from typing import Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class HistoryManager:
    """Manages conversation history with file-based persistence."""

    def __init__(self, history_dir: str = ".history"):
        self.history_dir = history_dir
        self.max_history_items = 100
        os.makedirs(self.history_dir, exist_ok=True)

    def _get_conversation_path(self, conversation_id: str) -> str:
        """Get the file path for a conversation."""
        safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in conversation_id)
        return os.path.join(self.history_dir, f"{safe_id}.json")

    def add_entry(self, entry: dict) -> str:
        """Add a history entry. Returns the conversation_id."""
        conversation_id = entry.get("conversation_id") or str(int(time.time() * 1000))
        entry["conversation_id"] = conversation_id
        entry["timestamp"] = datetime.utcnow().isoformat() + "Z"

        conversation_path = self._get_conversation_path(conversation_id)
        try:
            # Load existing conversation
            if os.path.exists(conversation_path):
                with open(conversation_path, "r", encoding="utf-8") as f:
                    conversation = json.load(f)
            else:
                conversation = {
                    "conversation_id": conversation_id,
                    "created_at": entry["timestamp"],
                    "entries": [],
                }

            # Add entry
            conversation["entries"].append(entry)
            conversation["updated_at"] = entry["timestamp"]

            # Trim if needed
            if len(conversation["entries"]) > self.max_history_items:
                conversation["entries"] = conversation["entries"][-self.max_history_items:]

            # Save
            with open(conversation_path, "w", encoding="utf-8") as f:
                json.dump(conversation, f, indent=2)

        except OSError as e:
            logger.warning(f"History write error: {e}")

        return conversation_id

    def get_conversation(self, conversation_id: str) -> Optional[dict]:
        """Get a conversation by ID."""
        conversation_path = self._get_conversation_path(conversation_id)
        try:
            if os.path.exists(conversation_path):
                with open(conversation_path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"History read error: {e}")
        return None

    def get_all(self, limit: int = 50, offset: int = 0) -> list[dict]:
        """Get all conversations, most recent first."""
        conversations = []
        try:
            files = sorted(
                [f for f in os.listdir(self.history_dir) if f.endswith(".json")],
                key=lambda f: os.path.getmtime(os.path.join(self.history_dir, f)),
                reverse=True,
            )
            for filename in files[offset:offset + limit]:
                filepath = os.path.join(self.history_dir, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        conversation = json.load(f)
                        # Extract summary from last entry
                        entries = conversation.get("entries", [])
                        last_entry = entries[-1] if entries else {}
                        conversations.append({
                            "conversation_id": conversation["conversation_id"],
                            "created_at": conversation.get("created_at", ""),
                            "updated_at": conversation.get("updated_at", ""),
                            "url": last_entry.get("url", ""),
                            "question": last_entry.get("question", ""),
                            "entry_count": len(entries),
                        })
                except (json.JSONDecodeError, OSError):
                    continue
        except OSError as e:
            logger.warning(f"History list error: {e}")

        return conversations

    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation."""
        conversation_path = self._get_conversation_path(conversation_id)
        try:
            if os.path.exists(conversation_path):
                os.remove(conversation_path)
                return True
        except OSError:
            pass
        return False

    def clear_all(self) -> int:
        """Delete all conversations. Returns count."""
        count = 0
        try:
            for filename in os.listdir(self.history_dir):
                if filename.endswith(".json"):
                    os.remove(os.path.join(self.history_dir, filename))
                    count += 1
        except OSError:
            pass
        return count
