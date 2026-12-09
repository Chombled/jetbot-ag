"""Horizontal bounding-box tracking for a differential-drive robot."""

from enum import Enum
from math import isfinite


class Mode(Enum):
    """Motion states of the target follower."""

    FIND = 'find'
    ALIGN = 'align'
    DRIVE = 'drive'


class Tracker:
    """Track one target using pixel coordinates and monotonic receipt times."""

    def __init__(self, image_width=224, confirm_frames=3, tolerance=0.10,
                 timeout=0.5):
        if image_width < 1 or confirm_frames < 1:
            raise ValueError('image_width and confirm_frames must be positive')
        if not 0 <= tolerance < 0.5:
            raise ValueError('tolerance must be in [0, 0.5)')
        if not isfinite(timeout) or timeout <= 0:
            raise ValueError('timeout must be positive and finite')
        self.image_width = image_width
        self.confirm_frames = confirm_frames
        self.tolerance = tolerance
        self.timeout = timeout
        self._reset()

    def _reset(self):
        self.mode = Mode.FIND
        self.last_seen = None
        self.frames = 0
        self.turn_sign = 1

    def expire(self, now):
        """Return to finding if detections have stopped."""
        if self.last_seen is not None and now - self.last_seen >= self.timeout:
            self._reset()

    def observe(self, x, width, height, now):
        """Consume one frame, including empty boxes that signal target loss."""
        self.expire(now)
        if x < 0 or width <= 0 or height <= 0 or x + width > self.image_width:
            self._reset()
            return
        self.last_seen = now
        self.frames = min(self.frames + 1, self.confirm_frames)
        if self.frames < self.confirm_frames:
            return

        center = (x + width / 2) / self.image_width
        if 0.5 - self.tolerance <= center <= 0.5 + self.tolerance:
            self.mode = Mode.DRIVE
        else:
            self.mode = Mode.ALIGN
            self.turn_sign = 1 if center < 0.5 else -1

    def velocity(self, now, forward_speed, turn_speed):
        """Return linear x and angular z in ROS base-frame conventions."""
        self.expire(now)
        if self.mode == Mode.DRIVE:
            return forward_speed, 0.0
        return 0.0, self.turn_sign * turn_speed
