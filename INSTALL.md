# Installing and running MolarMix

MolarMix is one Python file with no third-party runtime dependencies. "Installing" means
having a Python 3.8+ interpreter and the file on disk.

## 1. Prerequisites

| Requirement | Check | Notes |
| --- | --- | --- |
| Python 3.8 or newer | `python3 --version` | System interpreter is fine; no venv needed. |
| pip (tests only) | `python3 -m pip --version` | Only used to install `pytest` for the test suite. |

No system packages, compilers, database, service or network access is required or used.

## 2. Install (one command, then it exits)

```
bash install.sh
```

It installs the test dependency if it is missing (`pytest`, pinned in `requirements.txt`),
then runs two self-checks (`import molarmix`, `--version`) and exits. Re-running it is safe.
It never starts anything in the foreground and never touches system packages.

If `pytest` is already available the script skips the download entirely, so setup also works
on an offline machine.

## 3. Run

There is nothing to start and no state to initialise: each invocation is pure arithmetic.

```
python3 molarmix.py --help
python3 molarmix.py molar-mass glucose
python3 molarmix.py solve --mass 5.844 --molar-mass 58.44 --volume 0.5
python3 molarmix.py dilutions --stock 1.0 --target 0.1 --volume 100
```

Optional: make it feel like a command of its own.

```
alias molarmix='python3 /path/to/molarmix.py'
```

## 4. Demo

```
bash demo.sh
```

Runs the three commands end to end, non-interactively, and prints one rejected input to show
the stderr / exit-code contract.

## 5. Tests

```
python3 -m pytest -q
```

The suite (`tests/test_molarmix.py`) drives the real script through `subprocess`, so it
asserts exactly what a caller sees: stdout, stderr and exit codes — including every example
quoted in `README.md`.

## 6. Uninstall

Delete the directory. MolarMix writes no configuration, cache or data files.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `molarmix: --mass expects a number, got 'abc'` | Values are plain numbers or floats; `abc`, `5 g` and `1,5` are rejected. |
| `molarmix: exactly three of ... , got 2` | `solve` needs exactly three of the four quantities; `--compound` counts as the molar mass. |
| `molarmix: --molar-mass is zero: cannot divide by it ...` | A supplied quantity used as a divisor is zero; change it. |
| `molarmix: unknown element 'Xx' in formula 'Xx2'` | The element table covers real element symbols only; element symbols are case sensitive (`Co` cobalt vs `CO` carbon + oxygen). |
| `python3: command not found` | Use `python` or install Python 3.8+; see prerequisites. |
