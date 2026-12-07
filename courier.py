"""Level 003: parcel inventory, deterministic dispatch scheduler and city traffic."""
from dataclasses import dataclass
import math
import interiors as indoor
from driving import car_hits

DISPATCH = 'safehouse'  # existing staffed safehouse also serves as the courier office
SHOPS = ('cafe', 'market', 'motors')
REWARD = (125, 110)


def schedule(origin=indoor.ROOMS[DISPATCH].approach):
    """Greedy nearest-stop scheduler; stable tie-break by shop ID."""
    remaining = set(SHOPS)
    result = []
    while remaining:
        key = min(remaining, key=lambda k: (math.dist(origin, indoor.ROOMS[k].approach), k))
        result.append(key)
        origin = indoor.ROOMS[key].approach
        remaining.remove(key)
    return tuple(result)


class Courier:
    def __init__(self):
        self.collected = 0
        self.delivered = 0
        self.completed = False
        self.route = schedule()

    @property
    def destination(self):
        if self.completed:
            return None
        if self.collected < 3 or self.delivered == 3:
            return DISPATCH
        return self.route[self.delivered]

    @property
    def inventory(self):
        return self.collected - self.delivered

    @property
    def progress(self):
        return (self.collected + self.delivered + int(self.completed)) / 7

    @property
    def instruction(self):
        if self.completed: return 'Courier shift complete'
        if self.collected < 3: return f'Collect parcels ({self.collected}/3)'
        if self.delivered < 3: return 'Deliver to ' + indoor.ROOMS[self.destination].name
        return 'Return to dispatch'

    def interact(self, room, staff):
        """Only the correct staff member accepts a parcel, once per stop."""
        if self.completed or room != self.destination or not staff:
            return None
        if self.collected < 3:
            self.collected += 1
            return f'Parcel {self.collected}/3 collected' if self.collected < 3 else 'Three parcels ready. Follow delivery route.'
        if self.delivered < 3:
            self.delivered += 1
            return f'Delivery {self.delivered}/3 signed' if self.delivered < 3 else 'All delivered. Return to dispatch.'
        self.completed = True
        return 'MISSION PASSED: +125 CR / +110 XP'

    def snapshot(self):
        return dict(collected=self.collected, delivered=self.delivered, completed=self.completed, route=list(self.route))

    def restore(self, data):
        self.collected = max(0, min(3, int(data.get('collected', 0))))
        self.delivered = max(0, min(3, int(data.get('delivered', 0)))) if self.collected == 3 else 0
        self.completed = bool(data.get('completed', False)) and self.delivered == 3
        route = data.get('route', [])
        if isinstance(route, list) and len(route) == 3 and set(route) == set(SHOPS):
            self.route = tuple(route)


@dataclass
class TrafficCar:
    x: float
    y: float
    direction: int
    color: str
    speed: float = 1.8
    active: bool = False
    waiting: bool = False
    @property
    def heading(self):
        return 0. if self.direction > 0 else math.pi

    def hits(self, x, y, radius):
        return self.active and car_hits(self.x, self.y, self.heading, (x,y), radius)

    def step(self, dt, people, radius):
        # A single car per lane. Cars shuttle within the district, yielding
        # to pedestrians in their forward safety envelope (no damage system).
        if not self.active:
            if any(car_hits(self.x,self.y,self.heading,p,radius+.25) for p in people):return
            self.active = True
        if (self.direction > 0 and self.x >= 29.) or (self.direction < 0 and self.x <= 8.):
            self.direction *= -1
        nx = max(8., min(29., self.x + self.direction * self.speed * dt))
        ahead = nx + self.direction * .40
        self.waiting = any(car_hits(ahead,self.y,self.heading,p,radius+.12) or
                           car_hits(nx,self.y,self.heading,p,radius) for p in people)
        if not self.waiting:self.x = nx


def traffic_population():
    return [TrafficCar(10.,8.75,1,'#487d9b'),TrafficCar(26.,10.15,-1,'#e5e0d3',1.55)]
