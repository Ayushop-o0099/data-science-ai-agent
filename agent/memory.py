import json
import os
import uuid
from datetime import datetime

from services.config import config


class ConversationMemory:

    def __init__(self):

        self.memory_path = config.MEMORY_PATH

        os.makedirs(
            self.memory_path,
            exist_ok=True
        )

    # ==================================================
    # Session Creation
    # ==================================================

    def create_new_session(self):

        session_id = str(uuid.uuid4())[:8]

        data = {
            "session_id": session_id,
            "title": "New Chat",
            "file_path": None,
            "created_at": str(datetime.now()),
            "messages": []
        }

        self._save(session_id, data)

        return session_id

    def create_session(self, session_id):

        if os.path.exists(self._get_file(session_id)):
            return

        data = {
            "session_id": session_id,
            "title": "New Chat",
            "file_path": None,
            "created_at": str(datetime.now()),
            "messages": []
        }

        self._save(session_id, data)

    # ==================================================
    # Messages
    # ==================================================

    def add_message(
        self,
        session_id,
        role,
        content,
        chart=None,
        model=None,
        cleaned_file=None,
        source_file=None,
        forecast_file=None
    ):

        data = self.load_session(session_id)

        if data is None:
            self.create_session(session_id)
            data = self.load_session(session_id)

        data["messages"].append({

            "role": role,
            "content": content,
            "chart": chart,
            "model": model,
            "cleaned_file": cleaned_file,
            "source_file": source_file,
            "forecast_file": forecast_file,
            "timestamp": str(datetime.now())

        })

        if role == "user" and data["title"] == "New Chat":

            title = content.strip()

            if len(title) > 40:
                title = title[:40] + "..."

            data["title"] = title

        self._save(session_id, data)

    # ==================================================
    # Dataset
    # ==================================================

    def set_dataset(
        self,
        session_id,
        file_path
    ):

        data = self.load_session(session_id)

        if data is None:

            self.create_session(session_id)

            data = self.load_session(session_id)

        data["file_path"] = file_path

        self._save(session_id, data)

    def get_dataset(
        self,
        session_id
    ):

        data = self.load_session(session_id)

        if data is None:
            return None

        return data.get("file_path")

    # ==================================================
    # Read Session
    # ==================================================

    def get_history(
        self,
        session_id
    ):

        data = self.load_session(session_id)

        if data is None:
            return []

        return data["messages"]

    def load_session(
        self,
        session_id
    ):

        file = self._get_file(session_id)

        if not os.path.exists(file):
            return None

        with open(
            file,
            "r",
            encoding="utf-8"
        ) as f:

            data = json.load(f)

        # ----------------------------------------
        # OLD MEMORY FORMAT
        # ----------------------------------------

        if isinstance(data, list):

            new_data = {

                "session_id": session_id,

                "title": "Imported Chat",

                "file_path": None,

                "created_at": str(datetime.now()),

                "messages": data

            }

            self._save(
                session_id,
                new_data
            )

            return new_data

        return data

    # ==================================================
    # Sidebar
    # ==================================================

    def list_sessions(self):

        sessions = []

        for file in os.listdir(self.memory_path):

            if not file.endswith(".json"):
                continue

            session_id = file.replace(".json", "")

            data = self.load_session(session_id)

            if data is None:
                continue

            sessions.append({

                "session_id": data["session_id"],

                "title": data.get(
                    "title",
                    "New Chat"
                ),

                "created_at": data.get(
                    "created_at",
                    ""
                )

            })

        sessions.sort(

            key=lambda x: x["created_at"],

            reverse=True

        )

        return sessions

    # ==================================================
    # Delete
    # ==================================================

    def delete_session(
        self,
        session_id
    ):

        file = self._get_file(session_id)

        if os.path.exists(file):
            os.remove(file)

    # ==================================================
    # Save
    # ==================================================

    def _save(
        self,
        session_id,
        data
    ):

        with open(
            self._get_file(session_id),
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                data,
                f,
                indent=4,
                ensure_ascii=False
            )

    def _get_file(
        self,
        session_id
    ):

        return os.path.join(

            self.memory_path,

            f"{session_id}.json"

        )
