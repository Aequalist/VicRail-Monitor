import time
from dataclasses import dataclass


@dataclass
class Train:
    vehicle_id: str
    trip_id: str | None
    route_id: str | None
    latitude: float
    longitude: float
    bearing: float | None
    timestamp: int | None
    operator: str

    @property
    def age_seconds(self) -> float | None:
        if self.timestamp is None:
            return None

        return max(0, time.time() - self.timestamp)

    @property
    def is_stale(self) -> bool:
        age = self.age_seconds

        if age is None:
            return True

        return age > 120

    @property
    def should_display(self) -> bool:
        age = self.age_seconds

        if age is None:
            return False

        return age <= 180
