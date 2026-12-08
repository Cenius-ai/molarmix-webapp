# MolarMix output design

MolarMix has no stylesheet — the terminal is the surface. This file is the committed design
source of truth for that surface, so the output cannot drift into generic defaults.

## Palette tokens

| Token | Value | Use |
| --- | --- | --- |
| `--mm-accent` | `oklch(0.58 0.12 192)` | The single accent. Reserved for the primary status in any future colour context (a status word, a highlighted result). |
| `--mm-accent-hex` | `#00908d` | The same accent for any non-CSS consumer (chart/canvas/native theming) that cannot parse `oklch()`. |
| `--mm-surface` | terminal dark | The only honest CLI surface: the user's own terminal background. MolarMix paints no background. |
| `--mm-text` | terminal default foreground | Body text is whatever the terminal renders; MolarMix never sets a foreground colour. |
| `--mm-muted` | plain ASCII punctuation | Hierarchy comes from spacing and column alignment, not from colour or dimming. |
| `--mm-rule` | `+`, `-`, `|` | Box-drawing separators for every tabular surface. |
| `--mm-type` | terminal monospace | No font is shipped or loaded: the terminal's monospace face is the type ramp. |

## Rules this output follows

* **No colour, ever.** No ANSI escapes, so `NO_COLOR` is trivially honoured and piped output
  is byte-identical to terminal output. Signal is carried by words, alignment and exit codes,
  never by colour alone.
* **Aligned columns.** Tabular data (the dilution step table) is one fixed-width ASCII box:
  header row, rule, right-aligned numeric cells, closing rule. Widths follow the content, so
  the table is deterministic for identical arguments.
* **Help first.** `--help` is the richest view of the product: commands, units, examples and
  the exit-code contract in one screen, in the committed reading order
  (what it is → usage → commands → options → examples → contract).
* **Compact density.** One blank line at most between sections; no banners, no ASCII art, no
  progress output — every command is synchronous and instant.
* **One accent-bearing status per line.** A result line is `value unit`; a diagnostic line is
  `molarmix: <cause>`; a hint line names the flags to supply.
* **Shape language.** No chrome, no borders around prose, one box style used for every
  tabular surface, no elevation, no decoration.
* **Deterministic.** Same arguments → byte-identical stdout (asserted by the test suite).
