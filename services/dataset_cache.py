import json
import os


class DatasetCache:

    def __init__(self):

        self.cache_dir = "storage/dataset_cache"

        os.makedirs(
            self.cache_dir,
            exist_ok=True
        )

    # --------------------------------------------------
    # Cache File
    # --------------------------------------------------

    def _cache_file(
        self,
        session_id
    ):

        return os.path.join(
            self.cache_dir,
            f"{session_id}.json"
        )

    # --------------------------------------------------
    # Save
    # --------------------------------------------------

    def save(
        self,
        session_id,
        key,
        value
    ):

        data = self.load(session_id)

        data[key] = value

        with open(
            self._cache_file(session_id),
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                data,
                f,
                indent=4,
                ensure_ascii=False
            )

    # --------------------------------------------------
    # Load Complete Cache
    # --------------------------------------------------

    def load(
        self,
        session_id
    ):

        file = self._cache_file(
            session_id
        )

        if not os.path.exists(file):

            return {}

        with open(
            file,
            "r",
            encoding="utf-8"
        ) as f:

            return json.load(f)

    # --------------------------------------------------
    # Load One Item
    # --------------------------------------------------

    def get(
        self,
        session_id,
        key,
        default=None
    ):

        return self.load(
            session_id
        ).get(
            key,
            default
        )

    # --------------------------------------------------
    # Has Cache
    # --------------------------------------------------

    def exists(
        self,
        session_id
    ):

        return os.path.exists(
            self._cache_file(
                session_id
            )
        )

    # --------------------------------------------------
    # Delete Cache
    # --------------------------------------------------

    def clear(
        self,
        session_id
    ):

        file = self._cache_file(
            session_id
        )

        if os.path.exists(file):

            os.remove(file)