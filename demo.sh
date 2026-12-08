#!/usr/bin/env bash
# Non-interactive end-to-end demo of MolarMix. Nothing to configure, no prompts.
set -euo pipefail
cd "$(dirname "$0")"

show() {
    printf '\n$ python3 molarmix.py'
    printf ' %s' "$@"
    printf '\n'
    python3 molarmix.py "$@"
}

printf 'MolarMix demo - solution maths in the terminal\n'
show --version

printf '\n-- molar mass lookup --------------------------------------------------\n'
show molar-mass glucose
show molar-mass NaCl
show molar-mass "table salt"
show molar-mass XeF4

printf '\n-- solve the missing quantity -----------------------------------------\n'
show solve --mass 5.844 --molar-mass 58.44 --volume 0.5
show solve --molar-mass 58.44 --volume 0.5 --concentration 0.2
show solve --mass 5.844 --volume 0.5 --concentration 0.2
show solve --mass 5.844 --molar-mass 58.44 --concentration 0.2
show solve --compound glucose --mass 5.844 --volume 0.5

printf '\n-- dilution step tables -----------------------------------------------\n'
show dilutions --stock 1.0 --target 0.1 --volume 100
show dilutions --stock 1.0 --volume 100 --steps 2 --fold 10

printf '\n-- rejected input: one stderr line, exit code 1 -----------------------\n'
printf '\n$ python3 molarmix.py molar-mass unobtainium\n'
if python3 molarmix.py molar-mass unobtainium; then
    echo "demo failure: an invalid token was accepted" >&2
    exit 1
else
    echo "  (exit code 1 as expected)"
fi

printf '\nDemo complete. Full help: python3 molarmix.py --help\n'
