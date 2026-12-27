"""The scene builder and the walk, without MuJoCo or ROS."""
import math
import pathlib
import sys
from xml.etree import ElementTree as ET

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from mujoco_people.mjcf import (  # noqa: E402
    ASSETS,
    POSES,
    SPACING,
    add_people,
    body_pose,
)
from mujoco_people.motion import Route, Walker  # noqa: E402


def rotate(q, v):
    """Rotate v by the quaternion (w, x, y, z)."""
    w, *u = q
    c = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    d = [u[1] * c[2] - u[2] * c[1], u[2] * c[0] - u[0] * c[2], u[0] * c[1] - u[1] * c[0]]
    return [a + 2 * (w * b + e) for a, b, e in zip(v, c, d, strict=True)]


@pytest.mark.parametrize('lying', [False, True])
def test_only_the_shown_pose_is_near(lying):
    """The shown pose has its feet at the place asked; every other one is out of sight."""
    for shown in POSES:
        pos, q = body_pose(shown, 1.0, 2.0, 0.5, 0.7, lying)
        for k, pose in enumerate(POSES):
            at = [a + b for a, b in zip(pos, rotate(q, [0, 0, -SPACING * k]), strict=True)]
            d = math.dist(at, (1.0, 2.0, 0.5))
            assert d < 1e-6 if pose == shown else d > SPACING - 1e-6


def test_scene_uses_assets_that_exist():
    """Every mesh and texture of a scene is in assets/; one body and one free joint per person."""
    world, asset = ET.Element('worldbody'), ET.Element('asset')
    add_people(world, asset, [dict(name='a', model='m', x=0, y=0), dict(name='b', model='f', x=1, y=0, shirt='red')])
    files = [e.get('file') for e in asset if e.get('file')]
    assert files and all(pathlib.Path(f).is_file() for f in files) and str(ASSETS) in files[0]
    assert len(world.findall('body')) == len(world.findall('body/freejoint')) == 2
    meshes = {e.get('name') for e in asset.findall('mesh')}
    assert all(g.get('mesh') in meshes for g in world.iter('geom'))


def test_walks_then_stands():
    """Walking frames change with the distance, they face where they go, and stand once they stop."""
    w, r, seen = Walker('m'), Route(0, 0, [[0, 3]], speed=0.6), []
    for _ in range(100):
        pose, yaw = w.update(*r.step(0.05), 0.05)
        seen.append(pose)
    assert len({p for p in seen if p.startswith('w')}) == 12
    assert abs(yaw - math.pi / 2) < 1e-6
    for _ in range(20):
        pose, _ = w.update(*r.step(0.05), 0.05, pose='raiseleft')
    assert pose == 'raiseleft' and (r.x, r.y) == (0, 3)


def test_a_jump_is_not_a_step():
    """Being placed somewhere else does not turn them or start a walk."""
    w = Walker('f', yaw=1.0)
    w.update(0, 0, 0.1)
    assert w.update(5, 5, 0.1) == ('stand', 1.0)
