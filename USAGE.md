# Using MolarMix

Three tasks, one file. `python3 molarmix.py --help` lists them; `--help` after any command
shows its flags, units and examples.

The whole numeric contract: **exactly three of the four quantities in `solve`**, results to
**four significant figures** with an explicit unit on **stdout**, failures as **one line on
stderr** with **exit code 1**.

## 1. Work out a concentration

You weighed 5.844 g of NaCl (M = 58.44 g/mol) and made it up to 500 mL. What is it?

```
$ python3 molarmix.py solve --mass 5.844 --molar-mass 58.44 --volume 0.5
0.2000 M
```

You can name the reagent instead of typing the molar mass — the built-in table resolves it:

```
$ python3 molarmix.py solve --compound glucose --mass 5.844 --volume 0.5
0.06488 M
```

Missing volume? Missing mass? Same command, different flags:

```
$ python3 molarmix.py solve --mass 5.844 --molar-mass 58.44 --concentration 0.2
0.5000 L
$ python3 molarmix.py solve --molar-mass 58.44 --volume 0.5 --concentration 0.2
5.844 g
$ python3 molarmix.py solve --mass 5.844 --volume 0.5 --concentration 0.2
58.44 g/mol
```

Forgot an argument, supplied four, supplied zero of the divisors, or typed `abc`? One
diagnostic line naming the flag, exit 1, nothing on stdout:

```
$ python3 molarmix.py solve --mass 5.844 --volume 0.5
molarmix: exactly three of --mass, --molar-mass, --volume or --concentration are needed (or --compound instead of --molar-mass), got 2
```

## 2. Build a dilution series

One step from 1 M stock to 100 mL of 0.1 M:

```
$ python3 molarmix.py dilutions --stock 1.0 --target 0.1 --volume 100
stock 1.000 M -> target 0.1000 M, final volume 100.0 mL
+------+---------------+--------------+-------------------+---------------------+
| step | transfer (mL) | diluent (mL) | final volume (mL) | resulting conc. (M) |
+------+---------------+--------------+-------------------+---------------------+
|    1 |         10.00 |        90.00 |             100.0 |              0.1000 |
+------+---------------+--------------+-------------------+---------------------+
```

Read a row as: transfer that many mL of the previous solution into that many mL of diluent,
and you end up at the stated final volume and concentration.

A tenfold series, three tubes, 50 mL each:

```
$ python3 molarmix.py dilutions --stock 1.0 --volume 50 --steps 3 --fold 10
stock 1.000 M -> 3 steps at 1:10 fold, final volume 50.00 mL each
+------+---------------+--------------+-------------------+---------------------+
| step | transfer (mL) | diluent (mL) | final volume (mL) | resulting conc. (M) |
+------+---------------+--------------+-------------------+---------------------+
|    1 |         5.000 |        45.00 |             50.00 |              0.1000 |
|    2 |         5.000 |        45.00 |             50.00 |             0.01000 |
|    3 |         5.000 |        45.00 |             50.00 |            0.001000 |
+------+---------------+--------------+-------------------+---------------------+
```

A target above the stock is rejected — dilution cannot concentrate:

```
$ python3 molarmix.py dilutions --stock 0.1 --target 1.0 --volume 100
molarmix: --target 1.000 M cannot exceed --stock 0.1000 M: a dilution only lowers concentration
```

Units here are mol/L for `--stock`/`--target` and mL for `--volume`. In a serial plan
`--target` is not used; the rows follow from `--stock`, `--steps` and `--fold`.

## 3. Look up a molar mass

```
$ python3 molarmix.py molar-mass sucrose
sucrose  C12H22O11  342.30 g/mol
$ python3 molarmix.py molar-mass KHP
potassium hydrogen phthalate  C8H5KO4  204.22 g/mol
```

The table is keyed by name, by formula and by common synonym, all case-insensitively. A
formula that is not in the table is summed from the built-in element table, so the command
covers far more than the ~47 reagents it knows by name:

```
$ python3 molarmix.py molar-mass XeF4
XeF4  XeF4  207.28 g/mol
```

Typos are named:

```
$ python3 molarmix.py molar-mass Xx2
molarmix: unknown element 'Xx' in formula 'Xx2'
$ python3 molarmix.py molar-mass unobtainium
molarmix: unknown compound 'unobtainium': not in the built-in table and not a parsable formula
```

## Scripting

Results are plain text on stdout with exit 0, so ordinary shell works:

```
dose=$(python3 molarmix.py solve --mass 1.0 --molar-mass 58.44 --volume 0.25)
echo "that solution is $dose (mol/L)"
```

Nothing is read from stdin, written to disk, or fetched from the network; two identical
invocations always print identical bytes.

## What MolarMix does not do

Density/temperature/activity corrections, gravimetric dilution, hydrate formulas, isotopes,
pH and stoichiometry, concentration units other than g, g/mol, L and mol/L, colour output,
accounts. See "Scope" in `README.md`.
