"""Pure watchdog decision logic. No subprocess, network or recovery side effects."""
from dataclasses import dataclass
from enum import Enum
import math


class Observation(Enum):
    DISCOVERY_FAILED = "DISCOVERY_FAILED"
    UNREACHABLE = "UNREACHABLE"
    BANNER_ONLY = "BANNER_ONLY"
    AUTH_FAILED = "AUTH_FAILED"
    AUTHENTICATED = "AUTHENTICATED"


@dataclass(frozen=True)
class Decision:
    status: Observation
    recover: bool


class WatchdogPolicy:
    def __init__(self, threshold=3, cooldown=300, max_attempts=3):
        if (type(threshold) is not int or threshold < 1
                or type(max_attempts) is not int or max_attempts < 1
                or not math.isfinite(cooldown) or cooldown <= 0):
            raise ValueError("INVALID_POLICY")
        self.threshold = threshold
        self.cooldown = cooldown
        self.max_attempts = max_attempts
        self.failures = 0
        self.attempts = 0
        self.last_attempt = None
        self.last_time = None
        self.address = None

    def observe(self, observation, now, address=None):
        if not isinstance(observation, Observation):
            raise ValueError("INVALID_OBSERVATION")
        if not math.isfinite(now) or now < 0 or (self.last_time is not None and now < self.last_time):
            raise ValueError("INVALID_MONOTONIC_TIME")
        if observation is not Observation.DISCOVERY_FAILED and not address:
            raise ValueError("MISSING_ADDRESS")
        self.last_time = now
        if address != self.address:
            self.failures = 0
            self.address = address
        if observation is Observation.AUTHENTICATED:
            self.failures = self.attempts = 0
            self.last_attempt = None
        elif observation is Observation.UNREACHABLE:
            self.failures += 1
            if (self.failures >= self.threshold and self.attempts < self.max_attempts
                    and (self.last_attempt is None or now - self.last_attempt >= self.cooldown)):
                self.attempts += 1
                self.last_attempt = now
                self.failures = 0
                return Decision(observation, True)
        else:
            # Never launch recovery due to discovery, host-key or auth failures.
            self.failures = 0
        return Decision(observation, False)
