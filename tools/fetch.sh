#!/bin/bash
# fetch.sh <dir>: the Microsoft Rocketbox files the assets are made from (MIT, about 85 MB)
set -eu
mkdir -p "$1"; cd "$1"
B=https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/Assets
A=Avatars/Adults
for p in $A/Male_Adult_01/Export/Male_Adult_01.fbx $A/Female_Adult_01/Export/Female_Adult_01.fbx \
  $A/Male_Adult_01/Textures/m002_{body,head,opacity}_color.tga \
  $A/Female_Adult_01/Textures/f001_{body,head,opacity}_color.tga \
  Animations/all_animations_max_motextr_xy/{m,f}_walk_neutral.max.fbx; do
  [ -s "$(basename "$p")" ] || curl -fsSL --retry 2 -o "$(basename "$p")" "$B/$p"
done
