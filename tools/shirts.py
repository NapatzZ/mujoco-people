#!/usr/bin/env python3
"""Write assets/<m|f>_body_<colour>.png: the same person in a shirt of another colour (numpy, PIL)."""
import pathlib

import numpy as np
from PIL import Image

ASSETS = pathlib.Path(__file__).resolve().parent.parent / 'assets'
COLOURS = {'red': (200, 25, 30), 'blue': (30, 70, 190), 'green': (30, 140, 50), 'orange': (240, 120, 20),
           'white': (235, 235, 235), 'black': (28, 28, 30)}


def shirt_mask(model, rgb):
    """Return where the shirt is in the body texture (by colour for f, by place and colour for m)."""
    hsv = np.asarray(Image.fromarray(rgb).convert('HSV')).astype(int)
    hue, sat, val = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    if model == 'f':
        return (((hue > 225) | (hue < 5)) & (sat > 60) & (val > 25)).astype(float)
    n = rgb.shape[0]
    y, x = np.mgrid[0:n, 0:n] / n
    torso = (x > .32) & (x < .68) & (y < .92)
    sleeves = ((x < .315) | (x > .685)) & (y > .435) & (y < .625)
    return ((torso | sleeves) & (sat < 110)).astype(float)


def main():
    """Write every colour of both people."""
    for model in 'mf':
        rgb = np.asarray(Image.open(ASSETS / f'{model}_body.png').convert('RGB'))
        mask = shirt_mask(model, rgb)
        light = rgb.max(axis=2) / 255.0
        folds = np.clip(light / np.percentile(light[mask > 0], 80), 0, 1.15)[..., None]   # keep the creases
        if model == 'm':
            folds = .55 + .45 * folds                                                   # and soften the stripes
        for name, colour in COLOURS.items():
            new = np.clip(np.array(colour) * folds, 0, 255)
            out = rgb * (1 - mask[..., None]) + new * mask[..., None]
            Image.fromarray(out.astype(np.uint8)).save(ASSETS / f'{model}_body_{name}.png', optimize=True)


if __name__ == '__main__':
    main()
