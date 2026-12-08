"""End-to-end tests for MolarMix.

The CLI *is* the contract, so every test drives the real script in a subprocess and
asserts the three things a caller can observe: stdout, stderr and the exit code.
"""

from __future__ import annotations

import shlex
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "molarmix.py"
README = ROOT / "README.md"


def run(*args: str) -> subprocess.CompletedProcess:
    """Run the tool once with the given arguments."""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )


def ok(*args: str) -> str:
    """Run the tool, insist on a clean exit, and return stdout."""
    result = run(*args)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    return result.stdout


def rejected(result: subprocess.CompletedProcess) -> str:
    """Assert the one-line-stderr / silent-stdout / exit-1 contract."""
    assert result.returncode == 1
    assert result.stdout == ""
    stderr_lines = result.stderr.splitlines()
    assert len(stderr_lines) == 1, result.stderr
    assert stderr_lines[0].startswith("molarmix: ")
    return stderr_lines[0]


# ---------------------------------------------------------------------------
# T1 - skeleton: help, dispatch, exit codes
# ---------------------------------------------------------------------------


def test_help_lists_every_command() -> None:
    result = run("--help")
    assert result.returncode == 0
    assert result.stderr == ""
    for command in ("solve", "dilutions", "molar-mass"):
        assert command in result.stdout
    assert "usage:" in result.stdout


def test_version_is_reported() -> None:
    assert ok("--version").startswith("MolarMix ")


def test_no_command_prints_usage_line_on_stderr() -> None:
    message = rejected(run())
    assert "solve" in message and "dilutions" in message and "molar-mass" in message


def test_unknown_command_names_the_token() -> None:
    message = rejected(run("frobnicate"))
    assert "frobnicate" in message
    assert "not a known command" in message


def test_each_subcommand_help_exits_zero() -> None:
    for command in ("solve", "dilutions", "molar-mass"):
        result = run(command, "--help")
        assert result.returncode == 0
        assert "usage: molarmix.py %s" % command in result.stdout


# ---------------------------------------------------------------------------
# T2 - molar mass engine
# ---------------------------------------------------------------------------


def test_lookup_by_name() -> None:
    assert ok("molar-mass", "NaCl") == "sodium chloride  NaCl  58.44 g/mol\n"


def test_lookup_by_name_glucose() -> None:
    assert ok("molar-mass", "glucose") == "glucose  C6H12O6  180.16 g/mol\n"


def test_lookup_by_formula_matches_name_lookup() -> None:
    assert ok("molar-mass", "C6H12O6") == ok("molar-mass", "glucose")


def test_lookup_is_case_insensitive() -> None:
    assert ok("molar-mass", "nacl") == ok("molar-mass", "NaCl")
    assert ok("molar-mass", "GLUCOSE") == ok("molar-mass", "glucose")


def test_lookup_accepts_aliases() -> None:
    assert ok("molar-mass", "table salt") == ok("molar-mass", "sodium chloride")


def test_typed_formula_outside_the_table_is_summed() -> None:
    # Xe 131.29 + 4 * F 18.998 = 207.282
    assert ok("molar-mass", "XeF4") == "XeF4  XeF4  207.28 g/mol\n"


def test_molar_masses_are_two_decimals() -> None:
    assert ok("molar-mass", "sucrose").endswith("  342.30 g/mol\n")
    assert ok("molar-mass", "water").endswith("  18.02 g/mol\n")
    assert ok("molar-mass", "KMnO4").endswith("  158.03 g/mol\n")


def test_unknown_element_is_named() -> None:
    message = rejected(run("molar-mass", "Xx2"))
    assert "'Xx'" in message
    assert "unknown element" in message


def test_unknown_compound_is_named() -> None:
    message = rejected(run("molar-mass", "unobtainium"))
    assert "'unobtainium'" in message
    assert "unknown compound" in message


def test_zero_element_count_is_rejected() -> None:
    message = rejected(run("molar-mass", "C0H4"))
    assert "count must be 1 or more" in message


def test_bare_molar_mass_prints_flag_hint() -> None:
    message = rejected(run("molar-mass"))
    assert "compound name or formula" in message


# ---------------------------------------------------------------------------
# T3 - solve
# ---------------------------------------------------------------------------


def test_solve_finds_concentration() -> None:
    assert ok("solve", "--mass", "5.844", "--molar-mass", "58.44", "--volume", "0.5") == "0.2000 M\n"


def test_solve_finds_mass() -> None:
    assert ok("solve", "--molar-mass", "58.44", "--volume", "0.5", "--concentration", "0.2") == "5.844 g\n"


def test_solve_finds_molar_mass() -> None:
    assert ok("solve", "--mass", "5.844", "--volume", "0.5", "--concentration", "0.2") == "58.44 g/mol\n"


def test_solve_finds_volume() -> None:
    assert ok("solve", "--mass", "5.844", "--molar-mass", "58.44", "--concentration", "0.2") == "0.5000 L\n"


def test_solve_resolves_molar_mass_from_compound() -> None:
    assert ok("solve", "--compound", "glucose", "--mass", "5.844", "--volume", "0.5") == "0.06488 M\n"


def test_solve_rounds_to_four_significant_figures() -> None:
    assert ok("solve", "--mass", "5.0", "--molar-mass", "58.44", "--volume", "0.1234") == "0.6933 M\n"


def test_solve_keeps_four_significant_figures_on_small_values() -> None:
    # 0.001 g of a 1000 g/mol compound in 1 L -> 0.000001 mol / L
    assert ok("solve", "--mass", "0.001", "--molar-mass", "1000", "--volume", "1") == "0.000001000 M\n"


def test_solve_rejects_zero_molar_mass_divisor() -> None:
    message = rejected(run("solve", "--mass", "5.844", "--molar-mass", "0", "--volume", "0.5"))
    assert "--molar-mass" in message
    assert "zero" in message


def test_solve_rejects_zero_volume_divisor() -> None:
    message = rejected(run("solve", "--mass", "5.844", "--molar-mass", "58.44", "--volume", "0"))
    assert "--volume" in message
    assert "zero" in message


def test_solve_rejects_negative_value() -> None:
    message = rejected(run("solve", "--mass", "-1", "--molar-mass", "58.44", "--volume", "0.5"))
    assert "--mass" in message
    assert "negative" in message


def test_solve_rejects_non_numeric_value() -> None:
    message = rejected(run("solve", "--mass", "abc", "--volume", "1", "--concentration", "1"))
    assert "--mass" in message
    assert "expects a number" in message


def test_solve_rejects_too_few_quantities() -> None:
    message = rejected(run("solve", "--mass", "5.844", "--volume", "0.5"))
    assert "exactly three" in message


def test_solve_rejects_too_many_quantities() -> None:
    message = rejected(
        run("solve", "--mass", "1", "--molar-mass", "1", "--volume", "1", "--concentration", "1")
    )
    assert "exactly three" in message


def test_solve_rejects_compound_with_molar_mass() -> None:
    message = rejected(
        run("solve", "--compound", "glucose", "--molar-mass", "180", "--mass", "1", "--volume", "1")
    )
    assert "--compound" in message and "--molar-mass" in message


def test_bare_solve_prints_flag_hint() -> None:
    message = rejected(run("solve"))
    for flag in ("--mass", "--molar-mass", "--volume", "--concentration", "--compound"):
        assert flag in message


# ---------------------------------------------------------------------------
# T4 - dilutions
# ---------------------------------------------------------------------------


def test_single_step_row() -> None:
    output = ok("dilutions", "--stock", "1.0", "--target", "0.1", "--volume", "100")
    lines = output.splitlines()
    assert lines[0] == "stock 1.000 M -> target 0.1000 M, final volume 100.0 mL"
    rows = [line for line in lines if line.startswith("|") and "transfer" not in line]
    assert len(rows) == 1
    assert "10.00" in rows[0]
    assert "90.00" in rows[0]
    assert "0.1000" in rows[0]


def test_serial_plan_rows() -> None:
    output = ok("dilutions", "--stock", "1.0", "--volume", "100", "--steps", "2", "--fold", "10")
    lines = output.splitlines()
    assert lines[0] == "stock 1.000 M -> 2 steps at 1:10 fold, final volume 100.0 mL each"
    rows = [line for line in lines if line.startswith("|") and "transfer" not in line]
    assert len(rows) == 2
    assert rows[0].split("|")[1].strip() == "1"
    assert "10.00" in rows[0] and "0.1000" in rows[0]
    assert rows[1].split("|")[1].strip() == "2"
    assert "10.00" in rows[1] and "0.01000" in rows[1]


def test_serial_plan_concentrations_divide_by_fold() -> None:
    output = ok("dilutions", "--stock", "2.0", "--volume", "50", "--steps", "3", "--fold", "4")
    concentrations = [
        line.rsplit("|", 2)[1].strip()
        for line in output.splitlines()
        if line.startswith("|") and "transfer" not in line
    ]
    assert concentrations == ["0.5000", "0.1250", "0.03125"]


def test_dilutions_rejects_zero_steps() -> None:
    message = rejected(
        run("dilutions", "--stock", "1.0", "--target", "0.1", "--volume", "100", "--steps", "0", "--fold", "10")
    )
    assert "--steps must be 1 or more" in message


def test_dilutions_rejects_target_above_stock() -> None:
    message = rejected(run("dilutions", "--stock", "0.1", "--target", "1.0", "--volume", "100"))
    assert "--target" in message
    assert "cannot exceed --stock" in message


def test_dilutions_rejects_negative_volume() -> None:
    message = rejected(run("dilutions", "--stock", "1.0", "--target", "0.1", "--volume", "-100"))
    assert "--volume" in message


def test_bare_dilutions_prints_flag_hint() -> None:
    message = rejected(run("dilutions"))
    for flag in ("--stock", "--target", "--volume", "--steps", "--fold"):
        assert flag in message


def test_dilutions_rejects_fold_without_steps() -> None:
    assert "--steps is required" in rejected(run("dilutions", "--stock", "1", "--volume", "1", "--fold", "2"))


# ---------------------------------------------------------------------------
# T5 - streams, determinism, and the documented examples
# ---------------------------------------------------------------------------


ERROR_CASES: List[Tuple[str, ...]] = [
    ("frobnicate",),
    (),
    ("molar-mass", "Xx2"),
    ("molar-mass", "unobtainium"),
    ("solve", "--mass", "5.844", "--molar-mass", "0", "--volume", "0.5"),
    ("dilutions", "--stock", "1.0", "--target", "0.1", "--volume", "100", "--steps", "0", "--fold", "10"),
    ("dilutions", "--stock", "0.1", "--target", "1.0", "--volume", "100"),
]


@pytest.mark.parametrize("args", ERROR_CASES)
def test_errors_never_write_stdout(args: Tuple[str, ...]) -> None:
    rejected(run(*args))


@pytest.mark.parametrize(
    "args",
    [
        ("solve", "--mass", "5.844", "--molar-mass", "58.44", "--volume", "0.5"),
        ("dilutions", "--stock", "1.0", "--volume", "100", "--steps", "2", "--fold", "10"),
        ("molar-mass", "C12H22O11"),
    ],
)
def test_output_is_deterministic(args: Tuple[str, ...]) -> None:
    assert run(*args).stdout == run(*args).stdout


TRANSCRIPT_PROMPT = "$ python3 molarmix.py"
ERROR_ROW_PREFIX = "| `python3 molarmix.py "
ERROR_ROW_SUFFIX = "` |"
DOCS = [README, ROOT / "USAGE.md"]


def doc_transcripts(path: Path) -> List[Tuple[str, List[str], str]]:
    """Every `$ python3 molarmix.py ...` block in a doc, with the output quoted for it."""
    cases: List[Tuple[str, List[str], str]] = []
    in_fence = False
    args: List[str] = []
    expected: List[str] = []

    def flush() -> None:
        if args:
            cases.append((path.name, list(args), "\n".join(expected)))

    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            if in_fence:
                flush()
            in_fence = not in_fence
            args, expected = [], []
            continue
        if not in_fence:
            continue
        if line.startswith(TRANSCRIPT_PROMPT):
            flush()
            args = shlex.split(line[len(TRANSCRIPT_PROMPT) :])
            expected = []
        elif args:
            expected.append(line)
    flush()
    return cases


def parse_error_row(line: str) -> Optional[Tuple[List[str], str]]:
    """Split a `| `python3 molarmix.py ARGS` | `MESSAGE` |` doc row."""
    if not (line.startswith(ERROR_ROW_PREFIX) and line.endswith(ERROR_ROW_SUFFIX)):
        return None
    body = line[len(ERROR_ROW_PREFIX) : -len(ERROR_ROW_SUFFIX)]
    args_text, separator, message = body.partition("` | `")
    if not separator:
        return None
    return shlex.split(args_text), message.replace("\\|", "|")


def error_rows(path: Path) -> List[Tuple[str, List[str], str]]:
    """The quoted stderr line for every error example in a doc table."""
    rows: List[Tuple[str, List[str], str]] = []
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        parsed = parse_error_row(line)
        if parsed is not None:
            rows.append((path.name, parsed[0], parsed[1]))
    return rows


def all_transcripts() -> List[Tuple[str, List[str], str]]:
    return [case for path in DOCS for case in doc_transcripts(path)]


def all_error_rows() -> List[Tuple[str, List[str], str]]:
    return [row for path in DOCS for row in error_rows(path)]


def test_docs_quote_enough_examples() -> None:
    assert len(all_transcripts()) >= 12
    assert len(all_error_rows()) >= 8


@pytest.mark.parametrize("source,args,expected", all_transcripts(), ids=lambda value: str(value)[:60])
def test_documented_examples_are_reproducible(source: str, args: List[str], expected: str) -> None:
    result = run(*args)
    if expected.startswith("molarmix: "):
        # A rejected input quoted inside a transcript block.
        assert result.returncode == 1, result.stdout
        assert result.stdout == ""
        assert result.stderr.rstrip("\n") == expected
    else:
        assert result.returncode == 0, result.stderr
        assert result.stderr == ""
        assert result.stdout.rstrip("\n") == expected


@pytest.mark.parametrize(
    "source,args,expected", all_error_rows(), ids=lambda value: str(value)[:60]
)
def test_documented_error_messages_are_reproducible(
    source: str, args: List[str], expected: str
) -> None:
    result = run(*args)
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.rstrip("\n") == expected


def test_demo_script_runs_end_to_end() -> None:
    result = subprocess.run(
        ["bash", str(ROOT / "demo.sh")],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stderr
    assert "glucose  C6H12O6  180.16 g/mol" in result.stdout
    assert "0.2000 M" in result.stdout
    assert "resulting conc. (M)" in result.stdout
