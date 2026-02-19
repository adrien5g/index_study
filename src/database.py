import uuid
from core.config import Config
from pathlib import Path
import json


class Database:
    config = Config()

    def __init__(self, enable_index: bool = False) -> None:
        self.segments_path = Path(self.config.DATA_PATH).joinpath("segments")
        self.index_path = Path(self.config.DATA_PATH).joinpath("index")
        self.enable_index = enable_index

    def _get_index_file(self, index_key: str, value: str) -> Path:
        return self.index_path / index_key / f"{uuid.uuid5(uuid.NAMESPACE_DNS, value)}.json"

    def select(self, column: str | None = None, value: str | None = None) -> list:
        if column is None or value is None:
            data = []
            for segment_file in self.segments_path.glob("*.json"):
                with open(segment_file, "r") as f:
                    data.extend(json.load(f))
            return data

        if self.enable_index:
            has_index, indexed_data = self.select_with_index(column, value)
            if has_index:
                return indexed_data

        data = []
        for segment_file in self.segments_path.glob("*.json"):
            with open(segment_file, "r") as f:
                for record in json.load(f):
                    if column in record and record[column] == value:
                        data.append(record)
        return data

    def select_with_index(self, column: str, value: str) -> tuple[bool, list]:
        index_file = self._get_index_file(column, value)
        if not index_file.exists():
            return False, []

        with open(index_file, "r") as f:
            index_data = json.load(f)

        data = []
        for entry in index_data["entries"]:
            segment_file = self.segments_path / entry["segment"]
            with open(segment_file, "r") as f:
                record = json.load(f)[entry["record_index"]]
                data.append(record)

        return True, data
