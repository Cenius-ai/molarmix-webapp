#!/usr/bin/env bash
# MolarMix setup: installs the test dependency and exits.
# The tool itself needs nothing but a Python 3.8+ interpreter - no system
# packages, no services, no network at runtime.
set -euo pipefail
cd "$(dirname "$0")"

if python3 -c "import pytest" >/dev/null 2>&1; then
    echo "pytest already available - skipping the test dependency install."
else
    # Plain install first; fall back to a per-user install when the system
    # site-packages is read-only (the usual case for an unprivileged user).
    if ! python3 -m pip install --upgrade pip setuptools wheel; then
        echo "retrying the tooling upgrade for the current user" >&2
        python3 -m pip install --user --upgrade pip setuptools wheel
    fi
    if ! python3 -m pip install -r requirements.txt; then
        echo "retrying the dependency install for the current user" >&2
        python3 -m pip install --user -r requirements.txt
    fi
fi

# Cheap self-checks so an incomplete environment fails here, not at first use.
python3 -c "import molarmix"
python3 molarmix.py --version
python3 molarmix.py molar-mass NaCl >/dev/null

echo "MolarMix is ready. Try: python3 molarmix.py --help"
