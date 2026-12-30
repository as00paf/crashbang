#!/usr/bin/env bash
# Puts the balance figures of Tools/course.py (AI_SKILL, RIVALS, MEDALS, AVALANCHE; CB-13) on the five mountains and on the
# test copies of the straight Bluebird (CB-27).
set -euo pipefail
mkdir -p .work; : > .work/balance.jsonl
for x in bluebird:Bluebird greyrock:Greyrock yellowpine:Yellowpine frostbite:Frostbite crashbang:CrashBang straight:Test_Race straight:Test_Trial straight:Test_NetRace; do
  python3 Tools/course.py balance .work/s.jsonl "${x%%:*}" "${x##*:}" > /dev/null
  cat .work/s.jsonl >> .work/balance.jsonl
done
skate batch . .work/balance.jsonl | tail -1
