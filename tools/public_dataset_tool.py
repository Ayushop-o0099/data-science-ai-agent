import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests
import arff


class PublicDatasetTool:
    API = "https://www.openml.org/api/v1/json"

    def __init__(self):
        self.catalog_dir = Path("storage/catalog")
        self.download_dir = Path("storage/downloaded")
        self.catalog_dir.mkdir(parents=True, exist_ok=True)
        self.download_dir.mkdir(parents=True, exist_ok=True)

    def discover(self, query):
        datasets = self._catalog()
        tokens = self._tokens(query)
        synonyms = {"price": ["house", "housing", "property", "realestate"], "churn": ["churn", "customer"], "disease": ["disease", "medical", "health"], "sales": ["sales", "retail"], "credit": ["credit", "loan", "default"]}
        expanded = set(tokens)
        for token in tokens:
            expanded.update(synonyms.get(token, []))
        ranked = []
        for item in datasets:
            name = str(item.get("name", "")).lower()
            words = set(re.findall(r"[a-z0-9]+", name))
            score = sum(4 for token in expanded if token in words) + sum(2 for token in expanded if token in name)
            if score:
                ranked.append((score, item))
        ranked.sort(key=lambda pair: (pair[0], int(pair[1].get("version", 0))), reverse=True)
        candidates = []
        seen = set()
        for _, item in ranked[:25]:
            if item["name"].lower() in seen:
                continue
            detail = self._detail(item["did"])
            target = detail.get("default_target_attribute")
            if not target:
                continue
            qualities = {q["name"]: q.get("value") for q in item.get("quality", [])}
            candidates.append({
                "dataset_id": int(item["did"]), "name": item["name"], "version": int(item.get("version", 1)),
                "target": target, "rows": self._number(qualities.get("NumberOfInstances")),
                "features": self._number(qualities.get("NumberOfFeatures")),
                "format": item.get("format"), "status": item.get("status"),
                "source_page": f"https://www.openml.org/d/{item['did']}",
                "description": str(detail.get("description", ""))[:300],
            })
            seen.add(item["name"].lower())
            if len(candidates) == 5:
                break
        if not candidates:
            raise ValueError("I could not find a suitable verified OpenML dataset for that objective. Try more specific domain words or provide a public CSV URL.")
        return {"objective": query, "catalog": "OpenML", "candidates": candidates, "requires_selection": True}

    def import_dataset(self, dataset_id):
        detail = self._detail(dataset_id)
        url = detail.get("url")
        target = detail.get("default_target_attribute")
        if not url or not target:
            raise ValueError("That OpenML dataset does not expose a downloadable file and default target.")
        response = requests.get(url, timeout=45)
        response.raise_for_status()
        if len(response.content) > 25 * 1024 * 1024:
            raise ValueError("The selected dataset exceeds the 25 MB download limit.")
        raw_path = self.download_dir / f"openml_{dataset_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.arff"
        raw_path.write_bytes(response.content)
        try:
            decoded = arff.loads(response.content.decode("utf-8", errors="replace"))
            columns = [attribute[0] for attribute in decoded["attributes"]]
            df = pd.DataFrame(decoded["data"], columns=columns)
        except Exception as exc:
            raw_path.unlink(missing_ok=True)
            raise ValueError(f"The selected OpenML dataset uses an unsupported ARFF structure: {exc}")
        csv_path = raw_path.with_suffix(".csv")
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        metadata = {
            "catalog": "OpenML", "dataset_id": int(dataset_id), "name": detail.get("name"), "target": target,
            "source_page": f"https://www.openml.org/d/{dataset_id}", "download_url": url,
            "downloaded_at": datetime.now(timezone.utc).isoformat(), "rows": len(df), "columns": len(df.columns),
        }
        metadata_path = csv_path.with_suffix(".metadata.json")
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return {"file_path": str(csv_path), "metadata_path": str(metadata_path), **metadata}

    def _catalog(self):
        cache = self.catalog_dir / "openml_datasets.json"
        if cache.exists() and datetime.now() - datetime.fromtimestamp(cache.stat().st_mtime) < timedelta(hours=24):
            return json.loads(cache.read_text(encoding="utf-8"))
        response = requests.get(f"{self.API}/data/list/limit/10000/status/active", timeout=45)
        response.raise_for_status()
        datasets = response.json().get("data", {}).get("dataset", [])
        cache.write_text(json.dumps(datasets), encoding="utf-8")
        return datasets

    def _detail(self, dataset_id):
        response = requests.get(f"{self.API}/data/{int(dataset_id)}", timeout=20)
        response.raise_for_status()
        return response.json().get("data_set_description", {})

    @staticmethod
    def _tokens(query):
        ignored = {"i", "want", "to", "predict", "prediction", "model", "a", "an", "the", "using", "data", "dataset", "for", "build", "create"}
        return [word for word in re.findall(r"[a-z0-9]+", query.lower()) if len(word) > 2 and word not in ignored]

    @staticmethod
    def _number(value):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None
