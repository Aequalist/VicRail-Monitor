import time
from dataclasses import dataclass
from typing import Optional



@dataclass
class Train:
    vehicle_id: str
    trip_id: Optional[str]
    route_id: Optional[str]
    latitude: float
    longitude: float
    bearing: Optional[float]
    timestamp: Optional[int]
    operator: str


    @property
    def age_seconds(self) -> Optional[float]:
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
