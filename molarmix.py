#!/usr/bin/env python3
"""MolarMix - solution concentration solver, dilution step table and molar mass lookup.

A single-file, standard-library-only command line tool.

    python molarmix.py solve --mass 5.844 --molar-mass 58.44 --volume 0.5
    python molarmix.py dilutions --stock 1.0 --target 0.1 --volume 100
    python molarmix.py molar-mass glucose

Results are written to stdout, every rejection is exactly one line on stderr and
the exit code is 0 on success and 1 on any rejected input.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, localcontext
from typing import Dict, List, NoReturn, Optional, Sequence, Tuple

__version__ = "1.0.0"

#: Every numeric result is rendered with this many significant figures (D4).
SIG_FIGS = 4

#: A serial plan longer than this is almost certainly a typo, and printing it
#: would bury the terminal in rows.
MAX_SERIAL_STEPS = 1000

# --------------------------------------------------------------------------
# Chemistry data
# --------------------------------------------------------------------------

# Standard atomic weights in g/mol (IUPAC 2021 conventional values). Elements
# without a natural isotopic composition use the mass number of their most
# stable isotope. Kept as strings so the exact decimal value reaches Decimal
# arithmetic without a binary-float round trip.
ATOMIC_WEIGHTS: Dict[str, str] = {
    "H": "1.008", "He": "4.0026", "Li": "6.94", "Be": "9.0122", "B": "10.81",
    "C": "12.011", "N": "14.007", "O": "15.999", "F": "18.998", "Ne": "20.180",
    "Na": "22.990", "Mg": "24.305", "Al": "26.982", "Si": "28.085", "P": "30.974",
    "S": "32.06", "Cl": "35.45", "Ar": "39.948", "K": "39.098", "Ca": "40.078",
    "Sc": "44.956", "Ti": "47.867", "V": "50.942", "Cr": "51.996", "Mn": "54.938",
    "Fe": "55.845", "Co": "58.933", "Ni": "58.693", "Cu": "63.546", "Zn": "65.38",
    "Ga": "69.723", "Ge": "72.630", "As": "74.922", "Se": "78.971", "Br": "79.904",
    "Kr": "83.798", "Rb": "85.468", "Sr": "87.62", "Y": "88.906", "Zr": "91.224",
    "Nb": "92.906", "Mo": "95.95", "Tc": "98", "Ru": "101.07", "Rh": "102.91",
    "Pd": "106.42", "Ag": "107.87", "Cd": "112.41", "In": "114.82", "Sn": "118.71",
    "Sb": "121.76", "Te": "127.60", "I": "126.90", "Xe": "131.29", "Cs": "132.91",
    "Ba": "137.33", "La": "138.91", "Ce": "140.12", "Pr": "140.91", "Nd": "144.24",
    "Pm": "145", "Sm": "150.36", "Eu": "151.96", "Gd": "157.25", "Tb": "158.93",
    "Dy": "162.50", "Ho": "164.93", "Er": "167.26", "Tm": "168.93", "Yb": "173.05",
    "Lu": "174.97", "Hf": "178.49", "Ta": "180.95", "W": "183.84", "Re": "186.21",
    "Os": "190.23", "Ir": "192.22", "Pt": "195.08", "Au": "196.97", "Hg": "200.59",
    "Tl": "204.38", "Pb": "207.2", "Bi": "208.98", "Po": "209", "At": "210",
    "Rn": "222", "Fr": "223", "Ra": "226", "Ac": "227", "Th": "232.04",
    "Pa": "231.04", "U": "238.03", "Np": "237", "Pu": "244", "Am": "243",
    "Cm": "247", "Bk": "247", "Cf": "251", "Es": "252", "Fm": "257",
    "Md": "258", "No": "259", "Lr": "266", "Rf": "267", "Db": "268",
    "Sg": "269", "Bh": "270", "Hs": "277", "Mt": "278", "Ds": "281",
    "Rg": "282", "Cn": "285", "Nh": "286", "Fl": "289", "Mc": "290",
    "Lv": "293", "Ts": "294", "Og": "294",
}

ATOMIC_MASS: Dict[str, Decimal] = {
    symbol: Decimal(weight) for symbol, weight in ATOMIC_WEIGHTS.items()
}


@dataclass(frozen=True)
class Compound:
    """One built-in reagent: its display name, formula and the names people use."""

    name: str
    formula: str
    aliases: Tuple[str, ...] = ()


# ~40 common bench reagents. Molar masses are never written here: they are all
# derived from the element table at load time (D3), so a table entry and a
# typed formula can never disagree.
COMPOUND_TABLE: Tuple[Compound, ...] = (
    Compound("water", "H2O"),
    Compound("sodium chloride", "NaCl", ("table salt",)),
    Compound("glucose", "C6H12O6", ("dextrose",)),
    Compound("sucrose", "C12H22O11", ("table sugar",)),
    Compound("sodium hydroxide", "NaOH", ("lye",)),
    Compound("potassium hydroxide", "KOH"),
    Compound("hydrochloric acid", "HCl"),
    Compound("sulfuric acid", "H2SO4"),
    Compound("nitric acid", "HNO3"),
    Compound("acetic acid", "CH3COOH", ("ethanoic acid",)),
    Compound("phosphoric acid", "H3PO4"),
    Compound("boric acid", "H3BO3"),
    Compound("ammonia", "NH3"),
    Compound("ammonium chloride", "NH4Cl"),
    Compound("ammonium acetate", "C2H7NO2"),
    Compound("sodium acetate", "C2H3NaO2"),
    Compound("sodium bicarbonate", "NaHCO3", ("baking soda",)),
    Compound("sodium carbonate", "Na2CO3", ("washing soda",)),
    Compound("sodium sulfate", "Na2SO4"),
    Compound("sodium thiosulfate", "Na2S2O3"),
    Compound("sodium dihydrogen phosphate", "NaH2PO4"),
    Compound("sodium fluoride", "NaF"),
    Compound("sodium dodecyl sulfate", "C12H25NaO4S", ("sds",)),
    Compound("potassium chloride", "KCl"),
    Compound("potassium iodide", "KI"),
    Compound("potassium permanganate", "KMnO4"),
    Compound("potassium dichromate", "K2Cr2O7"),
    Compound("potassium hydrogen phthalate", "C8H5KO4", ("khp",)),
    Compound("copper(II) sulfate", "CuSO4", ("copper sulfate", "cupric sulfate")),
    Compound("iron(II) sulfate", "FeSO4", ("ferrous sulfate", "iron sulfate")),
    Compound("iron(III) chloride", "FeCl3", ("ferric chloride",)),
    Compound("magnesium sulfate", "MgSO4", ("epsom salt",)),
    Compound("calcium chloride", "CaCl2"),
    Compound("calcium carbonate", "CaCO3"),
    Compound("barium chloride", "BaCl2"),
    Compound("zinc sulfate", "ZnSO4"),
    Compound("nickel(II) chloride", "NiCl2", ("nickel chloride",)),
    Compound("silver nitrate", "AgNO3"),
    Compound("urea", "CH4N2O"),
    Compound("ethanol", "C2H6O", ("ethyl alcohol",)),
    Compound("methanol", "CH4O", ("methyl alcohol",)),
    Compound("acetone", "C3H6O", ("propanone",)),
    Compound("citric acid", "C6H8O7"),
    Compound("ascorbic acid", "C6H8O6", ("vitamin c",)),
    Compound("glycine", "C2H5NO2"),
    Compound("tris base", "C4H11NO3", ("tris", "tromethamine")),
    Compound("EDTA disodium", "C10H14N2Na2O8", ("edta",)),
)

# --------------------------------------------------------------------------
# Faults
# --------------------------------------------------------------------------


class MolarMixError(Exception):
    """A user-facing fault: rendered as exactly one line on stderr, exit 1."""


def reject(message: str) -> NoReturn:
    raise MolarMixError(message)


# --------------------------------------------------------------------------
# Formula parsing
# --------------------------------------------------------------------------

# One element symbol and its optional count, e.g. "Na" or "C6".
FORMULA_TOKEN = r"([A-Z][a-z]?)(\d*)"


def parse_formula(formula: str) -> Dict[str, int]:
    """Turn a plain formula such as 'C6H12O6' into {element: count}.

    Symbols and counts only - parentheses, charges and hydrates are out of
    scope for the MVP and are rejected as unparsable.
    """
    if not formula:
        reject("the formula is empty")
    counts: Dict[str, int] = {}
    position = 0
    while position < len(formula):
        match = re.match(FORMULA_TOKEN, formula[position:])
        if match is None:
            rest = formula[position:]
            reject(
                "cannot parse '%s' in formula '%s': expected an element symbol "
                "such as Na or Cl followed by an optional count" % (rest, formula)
            )
        symbol, digits = match.group(1), match.group(2)
        if symbol not in ATOMIC_MASS:
            reject("unknown element '%s' in formula '%s'" % (symbol, formula))
        count = int(digits) if digits else 1
        if count < 1:
            reject(
                "element count must be 1 or more, got '%s%s' in formula '%s'"
                % (symbol, digits, formula)
            )
        counts[symbol] = counts.get(symbol, 0) + count
        position += match.end()
    return counts


def formula_mass(counts: Dict[str, int]) -> Decimal:
    """Sum the atomic masses of the given element counts, exactly."""
    total = Decimal(0)
    for symbol, count in counts.items():
        total += ATOMIC_MASS[symbol] * count
    return total


def canonical_formula(counts: Dict[str, int]) -> str:
    """Re-emit counts in Hill-free input order, dropping the count of one."""
    return "".join(
        "%s%d" % (symbol, count) if count > 1 else symbol for symbol, count in counts.items()
    )


# --------------------------------------------------------------------------
# Compound lookup
# --------------------------------------------------------------------------


def _build_compound_index() -> Dict[str, Compound]:
    index: Dict[str, Compound] = {}
    for compound in COMPOUND_TABLE:
        for key in (compound.name,) + compound.aliases + (compound.formula,):
            index.setdefault(key.lower(), compound)
    return index


COMPOUND_INDEX: Dict[str, Compound] = _build_compound_index()

_COMPOUND_MASS_CACHE: Dict[str, Decimal] = {}


def compound_molar_mass(compound: Compound) -> Decimal:
    """Molar mass of a table entry, derived from its formula once per process."""
    cached = _COMPOUND_MASS_CACHE.get(compound.formula)
    if cached is None:
        cached = formula_mass(parse_formula(compound.formula))
        _COMPOUND_MASS_CACHE[compound.formula] = cached
    return cached


@dataclass(frozen=True)
class CompoundLookup:
    """What a name-or-formula token resolved to."""

    name: str
    formula: str
    molar_mass: Decimal


def resolve_compound(token: str) -> CompoundLookup:
    """Resolve a compound name, a table formula or any typed formula.

    A token that starts with a capital letter is treated as a formula, so
    'Xx2' complains about the element Xx rather than about an unknown compound;
    anything else must be a name the built-in table knows.
    """
    stripped = token.strip()
    if not stripped:
        reject("the compound is empty")
    compound = COMPOUND_INDEX.get(stripped.lower())
    if compound is not None:
        return CompoundLookup(compound.name, compound.formula, compound_molar_mass(compound))
    if stripped[:1].isupper():
        counts = parse_formula(stripped)
        return CompoundLookup(stripped, canonical_formula(counts), formula_mass(counts))
    reject(
        "unknown compound '%s': not in the built-in table and not a parsable formula"
        % stripped
    )


# Fail loudly at import if a table entry is not a parsable formula.
for _entry in COMPOUND_TABLE:
    compound_molar_mass(_entry)


# --------------------------------------------------------------------------
# Number formatting (D4: one rule for every command)
# --------------------------------------------------------------------------


def format_sig_figs(value: float, sig_figs: int = SIG_FIGS) -> str:
    """Render a value with exactly sig_figs significant digits.

    Decimal arithmetic on the shortest round-trip repr keeps the output stable
    for values the binary float cannot hold exactly (0.1 * 100 and friends).
    """
    if value == 0:
        return "0." + "0" * (sig_figs - 1)
    with localcontext() as context:
        context.prec = 60
        decimal_value = Decimal(repr(value))
        exponent = decimal_value.adjusted()
        decimals = sig_figs - 1 - exponent
        if decimals >= 0:
            quantum = Decimal(1).scaleb(-decimals)
            return format(decimal_value.quantize(quantum, rounding=ROUND_HALF_UP), "f")
        quantum = Decimal(1).scaleb(exponent - sig_figs + 1)
        rounded = decimal_value.quantize(quantum, rounding=ROUND_HALF_UP)
        return format(rounded, "." + str(sig_figs - 1) + "e")


def format_molar_mass(mass: Decimal) -> str:
    """Molar masses are always printed to two decimals (F3)."""
    return format(mass.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")


def format_compact(value: float) -> str:
    """Short form for small whole numbers such as a fold factor of 10."""
    return str(int(value)) if float(value).is_integer() else format_sig_figs(value)


# --------------------------------------------------------------------------
# Input parsing
# --------------------------------------------------------------------------


def parse_number(flag: str, raw: Optional[str]) -> Optional[float]:
    """Parse one numeric flag, naming the flag in every rejection."""
    if raw is None:
        return None
    try:
        value = float(raw)
    except ValueError:
        reject("%s expects a number, got '%s'" % (flag, raw))
    if not math.isfinite(value):
        reject("%s expects a finite number, got '%s'" % (flag, raw))
    if value < 0:
        reject("%s must not be negative, got '%s'" % (flag, raw))
    return value


def require_positive(flag: str, value: float) -> None:
    if value <= 0:
        reject("%s must be greater than zero, got '%s'" % (flag, format_compact(value)))


def require_divisor(flag: str, value: float, quantity: str) -> None:
    if value == 0:
        reject("%s is zero: cannot divide by it to find the %s" % (flag, quantity))


# --------------------------------------------------------------------------
# solve (F1)
# --------------------------------------------------------------------------

SOLVE_HINT = (
    "solve needs exactly three of --mass, --molar-mass, --volume or "
    "--concentration (or --compound <name|formula> instead of --molar-mass); "
    "see 'molarmix.py solve --help'"
)

UNITS = {"mass": "g", "molar mass": "g/mol", "volume": "L", "concentration": "M"}


@dataclass(frozen=True)
class SolveResult:
    """The missing quantity, ready to print."""

    quantity: str
    value: float

    @property
    def unit(self) -> str:
        return UNITS[self.quantity]

    @property
    def formatted(self) -> str:
        return "%s %s" % (format_sig_figs(self.value), self.unit)


def solve_missing(
    mass: Optional[float],
    molar_mass: Optional[float],
    volume: Optional[float],
    concentration: Optional[float],
) -> SolveResult:
    """n = m / M and c = n / V, rearranged for whichever value is absent."""
    if concentration is None:
        require_divisor("--molar-mass", molar_mass or 0.0, "concentration")
        require_divisor("--volume", volume or 0.0, "concentration")
        return SolveResult("concentration", (mass / molar_mass) / volume)  # type: ignore[operator]
    if mass is None:
        return SolveResult("mass", concentration * volume * molar_mass)  # type: ignore[operator]
    if volume is None:
        require_divisor("--molar-mass", molar_mass or 0.0, "volume")
        require_divisor("--concentration", concentration, "volume")
        return SolveResult("volume", (mass / molar_mass) / concentration)  # type: ignore[operator]
    require_divisor("--concentration", concentration, "molar mass")
    require_divisor("--volume", volume or 0.0, "molar mass")
    return SolveResult("molar mass", mass / (concentration * volume))  # type: ignore[operator]


def cmd_solve(argv: Sequence[str]) -> int:
    args = _build_solve_parser().parse_args(list(argv))
    if (
        args.mass is None
        and args.molar_mass is None
        and args.volume is None
        and args.concentration is None
        and args.compound is None
    ):
        reject(SOLVE_HINT)

    mass = parse_number("--mass", args.mass)
    volume = parse_number("--volume", args.volume)
    concentration = parse_number("--concentration", args.concentration)
    molar_mass = parse_number("--molar-mass", args.molar_mass)
    if args.compound is not None:
        if molar_mass is not None:
            reject("--compound and --molar-mass both set the molar mass: use one of them")
        molar_mass = float(resolve_compound(args.compound).molar_mass)

    supplied = [
        flag
        for flag, value in (
            ("--mass", mass),
            ("--molar-mass", molar_mass),
            ("--volume", volume),
            ("--concentration", concentration),
        )
        if value is not None
    ]
    if len(supplied) != 3:
        reject(
            "exactly three of --mass, --molar-mass, --volume or --concentration "
            "are needed (or --compound instead of --molar-mass), got %d" % len(supplied)
        )

    result = solve_missing(mass, molar_mass, volume, concentration)
    print(result.formatted)
    return 0


# --------------------------------------------------------------------------
# dilutions (F2)
# --------------------------------------------------------------------------

DILUTIONS_HINT = (
    "dilutions needs --stock, --target and --volume for one step, or --stock, "
    "--volume, --steps and --fold for a serial plan; see "
    "'molarmix.py dilutions --help'"
)

TARGET_ABOVE_STOCK = (
    "--target %s M cannot exceed --stock %s M: a dilution only lowers concentration"
)


@dataclass(frozen=True)
class DilutionStep:
    """One row of the dilution table."""

    step: int
    transfer_volume_ml: float
    diluent_volume_ml: float
    final_volume_ml: float
    resulting_concentration_m: float


def single_step_plan(stock: float, target: float, final_volume_ml: float) -> List[DilutionStep]:
    """One C1V1 = C2V2 row: take transfer from the stock, top up with diluent."""
    transfer = target * final_volume_ml / stock
    return [
        DilutionStep(
            step=1,
            transfer_volume_ml=transfer,
            diluent_volume_ml=final_volume_ml - transfer,
            final_volume_ml=final_volume_ml,
            resulting_concentration_m=target,
        )
    ]


def serial_plan(
    stock: float, final_volume_ml: float, steps: int, fold: float
) -> List[DilutionStep]:
    """Each step takes 1/fold of the previous solution into the same final volume."""
    plan: List[DilutionStep] = []
    concentration = stock
    for step in range(1, steps + 1):
        next_concentration = concentration / fold
        transfer = final_volume_ml / fold
        plan.append(
            DilutionStep(
                step=step,
                transfer_volume_ml=transfer,
                diluent_volume_ml=final_volume_ml - transfer,
                final_volume_ml=final_volume_ml,
                resulting_concentration_m=next_concentration,
            )
        )
        concentration = next_concentration
    return plan


def render_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> List[str]:
    """ASCII box table with every column right-aligned (aligned terminal columns)."""

    def cell_widths() -> List[int]:
        widths = [len(header) for header in headers]
        for row in rows:
            for position, cell in enumerate(row):
                widths[position] = max(widths[position], len(cell))
        return widths

    widths = cell_widths()
    border = "+" + "+".join("-" * (width + 2) for width in widths) + "+"

    def render_row(cells: Sequence[str]) -> str:
        padded = [" %s " % cell.rjust(width) for cell, width in zip(cells, widths)]
        return "|" + "|".join(padded) + "|"

    lines = [border, render_row(headers), border]
    lines.extend(render_row([str(cell) for cell in row]) for row in rows)
    lines.append(border)
    return lines


def render_dilution_table(plan: Sequence[DilutionStep]) -> List[str]:
    headers = ["step", "transfer (mL)", "diluent (mL)", "final volume (mL)", "resulting conc. (M)"]
    rows = [
        [
            str(step.step),
            format_sig_figs(step.transfer_volume_ml),
            format_sig_figs(step.diluent_volume_ml),
            format_sig_figs(step.final_volume_ml),
            format_sig_figs(step.resulting_concentration_m),
        ]
        for step in plan
    ]
    return render_table(headers, rows)


def cmd_dilutions(argv: Sequence[str]) -> int:
    args = _build_dilutions_parser().parse_args(list(argv))
    if (
        args.stock is None
        and args.target is None
        and args.volume is None
        and args.steps is None
        and args.fold is None
    ):
        reject(DILUTIONS_HINT)

    stock = parse_number("--stock", args.stock)
    target = parse_number("--target", args.target)
    volume = parse_number("--volume", args.volume)
    if stock is None:
        reject("--stock is required: the concentration you are diluting from, in mol/L")
    require_positive("--stock", stock)
    if volume is None:
        reject("--volume is required: the final volume of each solution, in mL")
    require_positive("--volume", volume)

    serial = args.steps is not None or args.fold is not None
    if serial:
        if args.steps is None:
            reject("--steps is required when --fold is given")
        steps = parse_steps(args.steps)
        if args.fold is None:
            reject("--fold is required when --steps is given")
        fold = parse_number("--fold", args.fold) or 0.0
        if fold <= 1:
            reject("--fold must be greater than 1, got '%s'" % format_compact(fold))
        if target is not None and target > stock:
            reject(TARGET_ABOVE_STOCK % (format_sig_figs(target), format_sig_figs(stock)))
        plan = serial_plan(stock, volume, steps, fold)
        summary = "stock %s M -> %d step%s at 1:%s fold, final volume %s mL each" % (
            format_sig_figs(stock),
            steps,
            "" if steps == 1 else "s",
            format_compact(fold),
            format_sig_figs(volume),
        )
    else:
        if target is None:
            reject(
                "--target is required with --stock and --volume "
                "(or use --steps and --fold for a serial plan)"
            )
        if target > stock:
            reject(TARGET_ABOVE_STOCK % (format_sig_figs(target), format_sig_figs(stock)))
        plan = single_step_plan(stock, target, volume)
        summary = "stock %s M -> target %s M, final volume %s mL" % (
            format_sig_figs(stock),
            format_sig_figs(target),
            format_sig_figs(volume),
        )

    print(summary)
    for line in render_dilution_table(plan):
        print(line)
    return 0


def parse_steps(raw: str) -> int:
    try:
        steps = int(raw)
    except ValueError:
        reject("--steps expects a whole number, got '%s'" % raw)
    if steps < 1:
        reject("--steps must be 1 or more, got '%s'" % raw)
    if steps > MAX_SERIAL_STEPS:
        reject("--steps must be %d or fewer, got '%s'" % (MAX_SERIAL_STEPS, raw))
    return steps


# --------------------------------------------------------------------------
# molar-mass (F3)
# --------------------------------------------------------------------------

MOLAR_MASS_HINT = (
    "molar-mass needs a compound name or formula, for example 'glucose' or "
    "'NaCl'; see 'molarmix.py molar-mass --help'"
)


def cmd_molar_mass(argv: Sequence[str]) -> int:
    args = _build_molar_mass_parser().parse_args(list(argv))
    if args.compound is None:
        reject(MOLAR_MASS_HINT)
    lookup = resolve_compound(args.compound)
    print("%s  %s  %s g/mol" % (lookup.name, lookup.formula, format_molar_mass(lookup.molar_mass)))
    return 0


# --------------------------------------------------------------------------
# Argument parsers
# --------------------------------------------------------------------------

TOP_HELP = """\
MolarMix {version} - solution concentration solver, dilution step table and
molar mass quick lookup. Pure standard library, no installation.

usage:
  python molarmix.py <command> [flags]
  python molarmix.py <command> --help

commands:
  solve        work out the one missing quantity among mass (g), molar mass
               (g/mol), volume (L) and concentration (mol/L) from the other
               three; --compound supplies the molar mass by name or formula
  dilutions    print a C1V1 = C2V2 step table, either one step or a numbered
               serial plan
  molar-mass   look up a compound by name or formula, or sum any typed
               formula, in g/mol to two decimals

options:
  -h, --help   show this help and exit
  --version    show the version and exit

examples:
  python molarmix.py solve --mass 5.844 --molar-mass 58.44 --volume 0.5
  python molarmix.py solve --mass 5.844 --volume 0.5 --concentration 0.2
  python molarmix.py solve --compound glucose --mass 5.844 --volume 0.5
  python molarmix.py dilutions --stock 1.0 --target 0.1 --volume 100
  python molarmix.py dilutions --stock 1.0 --volume 100 --steps 2 --fold 10
  python molarmix.py molar-mass glucose
  python molarmix.py molar-mass NaCl

Results go to stdout, one result line per invocation. Every rejected input
prints exactly one line on stderr and exits 1.
""".format(version=__version__)

SOLVE_EPILOG = """\
units:          --mass g, --molar-mass g/mol, --volume L, --concentration mol/L
result:         the missing quantity, four significant figures plus its unit
examples:
  python molarmix.py solve --mass 5.844 --molar-mass 58.44 --volume 0.5
  python molarmix.py solve --molar-mass 58.44 --volume 0.5 --concentration 0.2
  python molarmix.py solve --mass 5.844 --volume 0.5 --concentration 0.2
  python molarmix.py solve --mass 5.844 --molar-mass 58.44 --concentration 0.2
  python molarmix.py solve --compound glucose --mass 5.844 --volume 0.5
contract:       result on stdout with exit 0; any rejected input is one line
                on stderr with exit 1
"""

DILUTIONS_EPILOG = """\
units:          --stock and --target mol/L, --volume mL
single step:    --stock, --target and --volume
serial plan:    --stock, --volume, --steps and --fold (--target is not used)
examples:
  python molarmix.py dilutions --stock 1.0 --target 0.1 --volume 100
  python molarmix.py dilutions --stock 1.0 --volume 100 --steps 2 --fold 10
contract:       result on stdout with exit 0; any rejected input is one line
                on stderr with exit 1
"""

MOLAR_MASS_EPILOG = """\
examples:
  python molarmix.py molar-mass glucose
  python molarmix.py molar-mass C6H12O6
  python molarmix.py molar-mass nacl
  python molarmix.py molar-mass XeF4
contract:       result on stdout with exit 0; any rejected input is one line
                on stderr with exit 1
"""


class CommandParser(argparse.ArgumentParser):
    """Argparse parser whose faults are one stderr line and exit 1 (D5)."""

    def error(self, message: str) -> NoReturn:
        reject(message)


def _base_parser(name: str, description: str, epilog: str) -> CommandParser:
    return CommandParser(
        prog="molarmix.py %s" % name,
        description=description,
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )


def _build_solve_parser() -> CommandParser:
    parser = _base_parser(
        "solve",
        "Find the one missing quantity among mass, molar mass, volume and concentration.",
        SOLVE_EPILOG,
    )
    parser.add_argument("--mass", metavar="G", help="mass of solute in grams")
    parser.add_argument("--molar-mass", metavar="G/MOL", help="molar mass in g/mol")
    parser.add_argument("--volume", metavar="L", help="volume of solution in litres")
    parser.add_argument("--concentration", metavar="MOL/L", help="concentration in mol/L")
    parser.add_argument(
        "--compound",
        metavar="NAME|FORMULA",
        help="compound name or formula whose molar mass replaces --molar-mass",
    )
    return parser


def _build_dilutions_parser() -> CommandParser:
    parser = _base_parser(
        "dilutions",
        "Print the C1V1 = C2V2 dilution steps for one step or for a serial plan.",
        DILUTIONS_EPILOG,
    )
    parser.add_argument("--stock", metavar="MOL/L", help="stock concentration in mol/L")
    parser.add_argument("--target", metavar="MOL/L", help="target concentration in mol/L")
    parser.add_argument("--volume", metavar="ML", help="final volume of each solution in mL")
    parser.add_argument("--steps", metavar="N", help="number of serial steps (1 or more)")
    parser.add_argument("--fold", metavar="X", help="fold dilution per serial step, e.g. 10")
    return parser


def _build_molar_mass_parser() -> CommandParser:
    parser = _base_parser(
        "molar-mass",
        "Look up a compound's molar mass by name or formula, or sum a typed formula.",
        MOLAR_MASS_EPILOG,
    )
    parser.add_argument(
        "compound",
        nargs="?",
        metavar="NAME|FORMULA",
        help="compound name (glucose) or formula (C6H12O6, NaCl, XeF4)",
    )
    return parser


# --------------------------------------------------------------------------
# Dispatch
# --------------------------------------------------------------------------

NO_COMMAND = (
    "no command given: expected solve, dilutions or molar-mass "
    "(try 'molarmix.py --help')"
)


def fail(message: str) -> int:
    print("molarmix: %s" % message, file=sys.stderr)
    return 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        return fail(NO_COMMAND)
    command_name = arguments[0]
    if command_name in ("-h", "--help"):
        print(TOP_HELP)
        return 0
    if command_name in ("-V", "--version"):
        print("MolarMix %s" % __version__)
        return 0
    command = {
        "solve": cmd_solve,
        "dilutions": cmd_dilutions,
        "molar-mass": cmd_molar_mass,
    }.get(command_name)
    if command is None:
        return fail(
            "'%s' is not a known command: expected solve, dilutions or molar-mass "
            "(try 'molarmix.py --help')" % command_name
        )
    try:
        return command(arguments[1:])
    except MolarMixError as fault:
        return fail(str(fault))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:  # piping into head/less closed the pipe first
        sys.exit(1)
