"""Which pose a person shows and which way they face, from where they are (no ROS)."""

import math

from mujoco_people.mjcf import STRIDE, WALK

TURN_RATE = 4.0     # rad/s, how fast they turn to the walking direction
STILL_AFTER = 0.35  # s without moving before the walk ends in the standing pose


def wrap(a):
    """Return the angle in (-pi, pi]."""
    return math.atan2(math.sin(a), math.cos(a))


class Walker:
    """One person. `update` gives (pose, yaw); the walk phase follows the distance, so the feet keep up."""

    def __init__(self, model='m', yaw=0.0, stride=None):
        """Stand still, facing `yaw`."""
        self.stride, self.yaw = stride or STRIDE[model], yaw
        self.at, self.phase, self.still, self.goal = None, 0.0, STILL_AFTER, yaw

    def update(self, x, y, dt, yaw=None, pose='stand'):
        """Move to x, y after dt seconds; `yaw` and `pose` hold while they stand."""
        old, self.at = self.at, (x, y)
        d = math.hypot(x - old[0], y - old[1]) if old else 0.0
        if d > 1.0:      # a jump, not a step: placed there
            d = 0.0
        if d > 1e-4:
            self.goal, self.still = math.atan2(y - old[1], x - old[0]), 0.0
            self.phase = (self.phase + d / self.stride) % 1.0
        else:
            self.still += dt
        walking = self.still < STILL_AFTER
        if not walking and yaw is not None:
            self.goal = yaw
        turn = wrap(self.goal - self.yaw)
        self.yaw = wrap(self.yaw + max(-TURN_RATE * dt, min(TURN_RATE * dt, turn)))
        return (WALK[int(self.phase * len(WALK)) % len(WALK)] if walking else pose), self.yaw


class Route:
    """Walk [[x, y], ...] at `speed` m/s; `loop` goes round again."""

    def __init__(self, x, y, points, speed=0.6, loop=False):
        """Start at x, y."""
        self.x, self.y, self.points, self.speed, self.loop, self.k = x, y, points, speed, loop, 0

    def step(self, dt):
        """Return where they are after dt seconds."""
        left = self.speed * dt
        while left > 1e-9 and self.k < len(self.points):
            px, py = self.points[self.k]
            d = math.hypot(px - self.x, py - self.y)
            if d > left:
                self.x, self.y = self.x + (px - self.x) / d * left, self.y + (py - self.y) / d * left
                break
            self.x, self.y, left, self.k = px, py, left - d, self.k + 1
            if self.k == len(self.points) and self.loop and d > 1e-9:
                self.k = 0
        return self.x, self.y
