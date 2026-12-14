#!/bin/bash
# The v7 scripts use fixed paths under /home/user. Make them on the GitHub runner.
set -e
HERE=$(cd "$(dirname "$0")/.." && pwd)
sudo mkdir -p /home/user && sudo chown "$(id -u)":"$(id -g)" /home/user
mkdir -p /home/user/scripts /home/user/audio7 /home/user/render/frames7 /home/user/render/frames_vfx7
cp "$HERE"/*.py "$HERE"/*.sh "$HERE"/ci/*.py /home/user/scripts/
[ -e /home/user/audio7/timeline.json ] || cp "$HERE"/data/timeline.json /home/user/audio7/timeline.json
echo "paths ready"
# Inter Black font for the timer, pop-ups and captions (SIL Open Font License)
if [ ! -e /usr/share/fonts/opentype/inter/Inter-Black.otf ]; then
  sudo mkdir -p /usr/share/fonts/opentype/inter && sudo cp "$HERE"/data/Inter-Black.otf /usr/share/fonts/opentype/inter/
fi
