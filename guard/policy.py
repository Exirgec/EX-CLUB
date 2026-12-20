"""Local authorization policy. Identity must be authenticated by the host."""
from threading import RLock

class Guard:
    def __init__(self, grants):
        self._grants = {actor: frozenset(actions) for actor, actions in grants.items()}
        self._stopped = False
        self._lock = RLock()
    def require(self, actor, action):
        with self._lock:
            if self._stopped or action not in self._grants.get(actor, ()):
                raise PermissionError("Operation denied")
    def stop(self, actor):
        with self._lock:
            if "guard.stop" not in self._grants.get(actor, ()):
                raise PermissionError("Stop denied")
            self._stopped = True
    def revoke(self, actor, subject):
        with self._lock:
            self.require(actor, "guard.revoke")
            self._grants.pop(subject, None)
    def perform(self, actor, action, operation, *args, **kwargs):
        with self._lock:
            self.require(actor, action)
            return operation(*args, **kwargs)
