"""Límites acotados de solicitudes para una instancia ASGI."""

from collections import OrderedDict
from threading import Lock
from time import monotonic


class RateLimiter:
    """Cuenta solicitudes por cliente en una ventana, con memoria acotada."""

    def __init__(self, maximum_clients: int = 10000) -> None:
        self.maximum_clients = maximum_clients
        self.buckets: OrderedDict[str, tuple[float, int]] = OrderedDict()
        self.lock = Lock()

    def allow(self, key: str, limit: int, seconds: int = 60) -> bool:
        """Reserva una solicitud e impide que se exceda el límite de la ventana."""
        now = monotonic()
        with self.lock:
            while self.buckets and next(iter(self.buckets.values()))[0] <= now:
                self.buckets.popitem(last=False)
            if key not in self.buckets:
                if len(self.buckets) >= self.maximum_clients:
                    return False
                self.buckets[key] = (now + seconds, 1)
                return True
            expires_at, count = self.buckets[key]
            if expires_at <= now:
                self.buckets[key] = (now + seconds, 1)
                self.buckets.move_to_end(key)
                return True
            if count >= limit:
                return False
            self.buckets[key] = (expires_at, count + 1)
            return True
