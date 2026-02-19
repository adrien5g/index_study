import json
import multiprocessing
import uuid
from pathlib import Path

from faker import Faker
from tqdm import tqdm

from core.config import Config


def _generate_chunk(args):
    segments_path, chunk_size, seed = args
    faker = Faker("pt_BR")
    Faker.seed(seed)

    data = []
    for _ in range(chunk_size):
        record = {
            "name": faker.name(),
            "address": faker.address(),
            "email": faker.email(),
            "phone_number": faker.phone_number(),
            "company": faker.company(),
            "job": faker.job(),
            "date_of_birth": faker.date_of_birth().isoformat(),
            "text": faker.text(),
            "uuid": faker.uuid4(),
        }
        data.append(record)

    segment_id = str(uuid.uuid4())
    segment_file = Path(segments_path) / f"{segment_id}.json"
    with open(segment_file, "w") as f:
        json.dump(data, f, ensure_ascii=False)

    return segment_id, chunk_size


class DataGenerator:
    config = Config()

    def __init__(self):
        self.data_path = Path(self.config.DATA_PATH)

        self.segments_path = self.data_path.joinpath("segments")
        self.segments_path.mkdir(parents=True, exist_ok=True)

        self.index_path = self.data_path.joinpath("index")
        self.index_path.mkdir(parents=True, exist_ok=True)

    def _read_json(self, path: Path):
        with open(path, "r") as f:
            return json.load(f)

    def _write_json(self, path: Path, data, indent: int = None):
        with open(path, "w") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)

    def generate_data(self, num_records: int = 1000):
        segment_size = self.config.SEGMENTS_SIZE
        num_segments = (num_records + segment_size - 1) // segment_size

        chunk_sizes = [segment_size] * num_segments
        remainder = num_records % segment_size
        if remainder:
            chunk_sizes[-1] = remainder

        args = [
            (str(self.segments_path), size, i)
            for i, size in enumerate(chunk_sizes)
        ]

        num_workers = multiprocessing.cpu_count()
        with multiprocessing.Pool(processes=num_workers) as pool:
            with tqdm(total=num_records, desc="Generating data") as pbar:
                for _, done in pool.imap_unordered(_generate_chunk, args):
                    pbar.update(done)

    def create_indexes(self, columns: list[str]):
        columns = sorted(columns)
        index_key = "-".join(columns)
        index_dir = self.index_path / index_key
        index_dir.mkdir(parents=True, exist_ok=True)

        pending: dict[str, list] = {}

        segment_files = list(self.segments_path.glob("*.json"))
        for segment_file in tqdm(segment_files, desc="Creating indexes"):
            segment_data = self._read_json(segment_file)
            segment_name = segment_file.name
            for record_index, record in enumerate(segment_data):
                value = "-".join(str(record.get(col)) for col in columns)
                pending.setdefault(value, []).append({
                    "segment": segment_name,
                    "record_index": record_index,
                })

        for value, entries in tqdm(pending.items(), desc="Writing index files"):
            # Use uuid filename to avoid filesystem issues with special chars in value
            value_file = index_dir / f"{uuid.uuid5(uuid.NAMESPACE_DNS, value)}.json"
            existing = self._read_json(value_file) if value_file.exists() else {"value": value, "entries": []}
            existing["entries"].extend(entries)
            self._write_json(value_file, existing)


if __name__ == "__main__":
    data_generator = DataGenerator()
    data_generator.generate_data(10_000_000)
    # data_generator.create_indexes(["name", "email", "company"])
    data_generator.create_indexes(["name"])
