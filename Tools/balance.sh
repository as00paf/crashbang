#!/usr/bin/env bash
# Puts the balance figures of Tools/course.py (AI_SKILL, RIVALS, MEDALS, AVALANCHE; CB-13) on the five mountains and their test copies.
set -euo pipefail
mkdir -p .work; : > .work/balance.jsonl
for x in bluebird:Bluebird greyrock:Greyrock yellowpine:Yellowpine frostbite:Frostbite crashbang:CrashBang bluebird:Test_Race bluebird:Test_Trial bluebird:Test_NetRace; do
  python3 Tools/course.py balance .work/s.jsonl "${x%%:*}" "${x##*:}" > /dev/null
  cat .work/s.jsonl >> .work/balance.jsonl
done
skate batch . .work/balance.jsonl | tail -1
