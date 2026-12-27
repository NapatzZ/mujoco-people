"""Put people into a MuJoCo scene (standard library only).

MuJoCo cannot skin a character from ROS, so each person is a flipbook: one mesh
per pose. All poses hang on ONE free-joint body, pose k at SPACING * k below
its origin; showing pose k is lifting the body by SPACING * k. The other poses
are then 50 m or more away, past the camera's far plane and the lidar's range.
One body means 6 joints per person, and a pose change and a move are one write.
"""

import math
import pathlib
from xml.etree import ElementTree as ET

SPACING = 50.0
WALK_FRAMES = 12
WALK = [f'w{i:02d}' for i in range(WALK_FRAMES)]
FIXED = ['stand', 'raiseright', 'raiseleft', 'pointright', 'pointleft', 'sit']
POSES = FIXED + WALK
PARTS = ('body', 'head', 'opacity')
SHIRTS = ('red', 'blue', 'green', 'orange', 'white', 'black')  # tools/shirts.py; none = the avatar's own
STRIDE = {'m': 1.496, 'f': 1.597}  # metres walked in one cycle of WALK (tools/bake.cpp prints it)
ASSETS = pathlib.Path(__file__).resolve().parent.parent / 'assets'


def rpy_quat(roll, pitch, yaw):
    """Return (w, x, y, z) of roll-pitch-yaw."""
    cr, sr, cp, sp, cy, sy = (f(a / 2) for a in (roll, pitch, yaw) for f in (math.cos, math.sin))
    return (cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy)


def body_pose(pose, x, y, z=0.0, yaw=0.0, lying=False):
    """Return (position, quaternion wxyz) of the free body that shows `pose` with its feet at x, y, z.

    lying: on the back, the head towards -yaw and the back at height z.
    """
    w, i, j, k = q = rpy_quat(0.0, -math.pi / 2 if lying else 0.0, yaw)
    up = (2 * (i * k + w * j), 2 * (j * k - w * i), 1 - 2 * (i * i + j * j))  # the body's z axis
    s = SPACING * POSES.index(pose)
    return (x + s * up[0], y + s * up[1], z + s * up[2]), q


def body_name(name):
    """Return the MuJoCo body of the person called `name`."""
    return f'person_{name}'


def add_people(world, asset, people, assets=ASSETS):
    """Add `people` ([{name, model: m|f, shirt, x, y, yaw, pose}, ...]) to <worldbody> and <asset>.

    Visual only (no collision), but the lidar rays do hit them: alpha is 1.
    """
    assets = pathlib.Path(assets)
    fmt = lambda v: ' '.join(f'{c:.6g}' for c in v)  # noqa: E731
    looks = {(p.get('model', 'm'), '' if part != 'body' or not p.get('shirt') else '_' + p['shirt'], part)
             for p in people for part in PARTS}
    for m, shirt, part in sorted(looks):
        name = f'person_{m}_{part}{shirt}'
        ET.SubElement(asset, 'texture', name=name, type='2d', file=str(assets / f'{m}_{part}{shirt}.png'))
        material = ET.SubElement(asset, 'material', name=name, texture=name, specular='0', shininess='0')
        if shirt:   # a colour stays that colour in the shade: an orange shirt there was seen as brown
            material.set('emission', '0.3')
    for m in sorted({p.get('model', 'm') for p in people}):
        for part in PARTS:
            for pose in POSES:
                ET.SubElement(asset, 'mesh', name=f'person_{m}_{pose}_{part}', inertia='shell',
                              file=str(assets / f'{m}_{pose}_{part}.obj'))
    for p in people:
        m = p.get('model', 'm')
        pos, quat = body_pose(p.get('pose', 'stand'), p['x'], p['y'], p.get('z', 0.0), p.get('yaw', 0.0),
                              p.get('lying', False))
        body = ET.SubElement(world, 'body', name=body_name(p['name']), pos=fmt(pos), quat=fmt(quat), gravcomp='1')
        ET.SubElement(body, 'freejoint', name=body_name(p['name']) + '_joint')
        ET.SubElement(body, 'inertial', pos='0 0 0', mass='70', diaginertia='10 10 10')
        shirt = '_' + p['shirt'] if p.get('shirt') else ''
        for k, pose in enumerate(POSES):
            for part in PARTS:
                ET.SubElement(body, 'geom', type='mesh', mesh=f'person_{m}_{pose}_{part}', pos=fmt((0, 0, -SPACING * k)),
                              material=f'person_{m}_{part}' + (shirt if part == 'body' else ''), contype='0', conaffinity='0', group='1')
