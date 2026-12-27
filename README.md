# mujoco-people

People for MuJoCo robot simulations: they look like people to a real vision
stack, stand, sit, raise a hand, point, lie down, and **walk**. Made for
`mujoco_ros2_control` (ROS 2 Humble); the scene part needs no ROS.

Two people: `m` and `f` (Microsoft Rocketbox avatars, MIT). 18 poses each:
`stand raiseright raiseleft pointright pointleft sit` and a 12-frame walk cycle.

## How it works

Each person is a flipbook: one skinned mesh per pose, all on **one free-joint
body**, 50 m apart below it. Lifting the body by 50 m × k shows pose k and
leaves the others past the camera's far plane and the lidar's range. So a
person costs 6 joints, and a step (new pose + new place) is one atomic call of
`SetFreeJointState`. The walk phase follows the distance walked.

## Use

Add them when the scene is built:

```python
from mujoco_people.mjcf import add_people
add_people(worldbody, asset, yaml.safe_load(open('config/people_two.yaml'))['people'])
```

`shirt:` recolours the shirt: `red blue green orange white black` (none = the avatar's own).

Then move them:

```bash
scripts/people_walker.py config/people_two.yaml                  # routes from the file
scripts/people_walker.py config/people_two.yaml --topic /people  # or places from a topic
```

`/people` is `std_msgs/String`, a JSON list of
`{"name", "x", "y"[, "yaw", "pose", "lying", "z"]}` in metres, map frame.
Time is `/clock`, so they keep their speed when the simulator runs slow.

## Checked

- The scene builder and the walk: `python3 -m pytest tests`.
- Our detectors on 384 rendered pictures (2 people, 6 poses, 1 / 1.5 / 2.5 / 4 m, front / 35° /
  side / back, 320×240 and 640×480): YOLO11s found exactly one person in every
  one; the InsightFace detector found the face in every one not taken from behind.
- Running in `mujoco_ros2_control` with a full robot stack on a CPU-only
  scene: 0.81× real time with one person walking, 0.97× with nobody moving (one 12–18 s
  reading each, on a shared machine).
- The lidar sees them: with the robot still, 133 of 720 beams changed by more than
  0.3 m while one person walked, 1 of 720 with nobody moving.

## Limits

- Visual only: no collision, a robot drives through them.
- Face recognition is weaker than on photos: at 320×240 the same avatar seen
  from different sides scores a median cosine of 0.43, two different ones up to 0.39.
- Two faces only. Lying is the standing pose laid on its back.

## Rebuild the assets

```bash
tools/fetch.sh /tmp/rocketbox      # about 85 MB from microsoft/Microsoft-Rocketbox at a fixed commit, checked against SHA256SUMS
tools/bake.sh /tmp/rocketbox       # g++, libassimp-dev, python3-pil, python3-numpy
```

`assets/` is made from Microsoft Rocketbox, © 2020 Microsoft, MIT
(`licenses/Microsoft-Rocketbox.md`).

What changed in each release, and where its files come from: [CHANGELOG.md](CHANGELOG.md).
