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
