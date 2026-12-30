"""Synthetic byte-batch generator for software testing only."""
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class SyntheticBatch:
    batch_id: str
    job_id: str
    payload: bytes
    source_label: str = "SYNTHETIC_TEST_SOURCE"


class SyntheticSource:
    """Creates reproducible test bytes; it is not a photonic entropy source."""

    def __init__(self, seed: int = 20261231):
        self._rng = random.Random(seed)
        self._counter = 0

    def acquire(self, job_id: str, size: int = 1024) -> SyntheticBatch:
        if size <= 0:
            raise ValueError("size must be positive")
        self._counter += 1
        payload = bytes(self._rng.randrange(0, 256) for _ in range(size))
        return SyntheticBatch(
            batch_id=f"syn-batch-{self._counter:06d}",
            job_id=job_id,
            payload=payload,
        )
