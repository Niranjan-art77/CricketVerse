from abc import ABC, abstractmethod
from typing import BinaryIO

from sqlalchemy.orm import Session


class CricketDataSource(ABC):
    name: str
    attribution: str
    license_url: str | None
    coverage: str

    @abstractmethod
    def ingest(self, db: Session, source: BinaryIO, *, filename: str):
        raise NotImplementedError
