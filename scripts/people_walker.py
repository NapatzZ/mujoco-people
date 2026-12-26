#!/usr/bin/env python3
"""Move the people of a running mujoco_ros2_control simulation.

    people_walker.py config/people_two.yaml                 # each walks the `route` in the file
    people_walker.py config/people_two.yaml --topic /people  # somebody else says where they are

The topic is std_msgs/String, a JSON list of {name, x, y[, yaw, pose, z, lying]}.
A name that is not in the file takes the next free body; bodies nobody uses are
put out of sight. Time is the simulator's (/clock).
"""
import argparse
import json
import pathlib
import sys

import rclpy
import yaml
from mujoco_ros2_control_msgs.msg import FreeJointState
from mujoco_ros2_control_msgs.srv import SetFreeJointState
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from std_msgs.msg import String

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from mujoco_people.mjcf import body_name, body_pose  # noqa: E402
from mujoco_people.motion import Route, Walker  # noqa: E402

AWAY = -5000.0  # z of a body nobody uses


class People(Node):
    """Writes every person's body pose at `rate` Hz of wall time."""

    def __init__(self, people, topic, service, rate):
        super().__init__('people_walker')
        self.people = {p['name']: p for p in people}
        self.walkers = {n: Walker(p.get('model', 'm'), p.get('yaw', 0.0)) for n, p in self.people.items()}
        self.routes = {n: Route(p['x'], p['y'], p.get('route', []), p.get('speed', 0.6), p.get('loop', False))
                       for n, p in self.people.items()}
        self.now, self.last, self.busy, self.heard, self.failed = None, None, None, None, 0
        self.body_of = {}
        self.client = self.create_client(SetFreeJointState, service)
        self.create_subscription(Clock, '/clock', self.on_clock, qos_profile_sensor_data)
        self.topic = topic
        if topic:
            self.create_subscription(String, topic, self.on_people, 5)
        self.create_timer(1.0 / rate, self.tick)

    def on_clock(self, msg):
        self.now = msg.clock.sec + msg.clock.nanosec * 1e-9

    def on_people(self, msg):
        self.heard = [p for p in json.loads(msg.data) if not p.get('object')]

    def body(self, name):
        """Return the scene's person who plays `name`, or None when all are taken."""
        if name not in self.body_of:
            free = [n for n in self.people if n not in self.body_of.values()]
            if not free:
                self.get_logger().warning(f'nobody left to play {name}', throttle_duration_sec=10.0)
                return None
            self.body_of[name] = name if name in free else free[0]
            self.get_logger().info(f'{name} is played by {self.body_of[name]}')
        return self.body_of[name]

    def where(self, dt):
        """Return {body: entry} for this tick."""
        if not self.topic:
            return {n: {**{k: v for k, v in p.items() if k in ('yaw', 'pose', 'z', 'lying')},
                        **dict(zip('xy', self.routes[n].step(dt), strict=True))} for n, p in self.people.items()}
        gone = set(self.body_of) - {p['name'] for p in self.heard}
        for name in gone:
            del self.body_of[name]
        return {b: p for p in self.heard if (b := self.body(p['name']))}

    def tick(self):
        if self.now is None or not self.client.service_is_ready() or (self.topic and self.heard is None):
            return
        if self.busy and not self.busy.done():
            return
        if self.busy and not self.busy.result().success:
            self.failed += 1
            self.get_logger().error(self.busy.result().message, throttle_duration_sec=5.0)
        dt = min(max(self.now - (self.last if self.last is not None else self.now), 0.0), 0.5)
        self.last = self.now
        req, shown = SetFreeJointState.Request(), self.where(dt)
        for name in self.people:
            s = FreeJointState(name=body_name(name))
            pos, q = (0.0, 0.0, AWAY), (1.0, 0.0, 0.0, 0.0)
            if name in shown:
                e = shown[name]
                pose, yaw = self.walkers[name].update(e['x'], e['y'], dt, e.get('yaw'), e.get('pose') or 'stand')
                lying = bool(e.get('lying')) and not pose.startswith('w')
                pos, q = body_pose(pose, e['x'], e['y'], e.get('z', 0.0) if lying else 0.0, yaw, lying)
            p = s.pose.pose
            p.position.x, p.position.y, p.position.z = map(float, pos)
            p.orientation.w, p.orientation.x, p.orientation.y, p.orientation.z = map(float, q)
            req.free_joints.append(s)
        self.busy = self.client.call_async(req)


def main():
    """Read the arguments and run the node."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('people')
    ap.add_argument('--topic', default='')
    ap.add_argument('--service', default='/mujoco_ros2_control_node/set_free_joint_state')
    ap.add_argument('--rate', type=float, default=15.0)
    a = ap.parse_args()
    rclpy.init()
    node = People(yaml.safe_load(open(a.people))['people'], a.topic, a.service, a.rate)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
