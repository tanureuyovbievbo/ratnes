#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
case "${1:-}" in
structural)
  for test in baseline checkspeed_tests coverage_tests routing_tests; do
    python3 -I -B "$test.py"
  done
  ;;
coverage)
  : "${F7_BOOK:?Set F7_BOOK to the absolute path of f7-frames.rltj}"
  cfg=../../outdoors-1/settings/f7.cfg.gz
  printf '%s  %s\n' 532f6950ca5f57ed166ad2243de59e2e56c41359a70481858f69929b6b705ac8 "$cfg" d5064d25b134a55461ba82ce72469de5d5994d8a127371bfd4e03dc842642b9b "$F7_BOOK" | sha256sum -c --status
  work=$(mktemp -d)
  trap 'rm -rf -- "$work"' EXIT
  mkdir -p "$work/joint" "$work/fall/g"
  ln -s joint "$work/tools"
  cp ../dying/cls.py ../dying/routines.txt "$work/fall/g/"
  for f in ../tools/*.py mkdie.py; do
    sed "s|[$]WORK|$work|g" "$f" > "$work/joint/$(basename "$f")"
  done
  gzip -dc "$cfg" > "$work/f7.cfg"
  status=0
  for lane in K F; do
    echo "Lane $lane"
    python3 -I -B -u "$work/joint/mkdie.py" "$work/f7.cfg" "$F7_BOOK" "$work/$lane.cfg" "$lane" gate=1 bits=0 || status=1
  done
  exit "$status"
  ;;
liftcheck)
  echo 'BLOCKED. No certified inputs or candidate books. liftcheck did not run.' >&2
  exit 2 ;;
*) echo 'Usage: ./verify.sh structural|coverage|liftcheck' >&2; exit 2 ;;
esac
