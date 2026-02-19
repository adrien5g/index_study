from dataclasses import dataclass

@dataclass
class Config:
    DATA_PATH: str = "data"
    SEGMENTS_SIZE: int = 2000
