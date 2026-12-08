# MolarMix — complete Full-stack app command-line tool example app

This repository contains the complete source for **MolarMix**, an open-source command-line tool built with Full-stack app. MolarMix is a single-file, standard-library-only Python CLI for bench chemists and students that does three things from the terminal: solves for the one missing value among mass, molar mass, volume and concentration,…. Everything MolarMix needs to run is here — code, seed data, install scripts. Apache-2.0-licensed — use MolarMix commercially, self-host it, or [remix MolarMix on cenius.ai](https://cenius.ai/marketplace/p/molarmix?ref=gh&utm_campaign=molarmix-webapp) to make it yours.


[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE) ![Stack](https://img.shields.io/badge/Stack-Full--stack%20app-3b82f6) [![Built with cenius.ai](https://img.shields.io/badge/Built%20with-cenius.ai-8b5cf6)](https://cenius.ai)

[![Open in cenius.ai](https://img.shields.io/badge/▶%20Open%20%26%20edit%20in-cenius.ai-8b5cf6?style=for-the-badge)](https://cenius.ai/marketplace/p/molarmix?ref=gh&utm_campaign=molarmix-webapp)

> **▶ [Open & edit in cenius.ai](https://cenius.ai/marketplace/p/molarmix?ref=gh&utm_campaign=molarmix-webapp)** — one click to an editable workspace: describe changes in plain English, get an instant preview, one-click deploy and host. Modifications made on the platform come with full rebrand & relicense rights.

_Local clone? See [Quick start](#quick-start) below. cenius.ai is the zero-setup path._

## Demo

![MolarMix demo — command-line tool built with Full-stack app](.github/media/hero.gif)

📽 **[Demo video on cenius.ai](https://cenius.ai/marketplace/p/molarmix?ref=gh&utm_campaign=molarmix-webapp)** — the complete run-through · [MP4](.github/media/demo.mp4)

## Screenshots

<img src=".github/media/shot-1.png" width="32%" alt="MolarMix command-line tool screenshot 1"/> <img src=".github/media/shot-2.png" width="32%" alt="MolarMix command-line tool screenshot 2"/>

## Quick start

```bash
./install.sh   # installs dependencies + seeds demo data
```

See [`INSTALL.md`](INSTALL.md) for full setup and usage instructions.

## Features

- Solution concentration solver
- Dilution step table
- Molar mass quick lookup

## Architecture

Folder layout: `tests/`. One command (`./install.sh`) covers dependency setup and demo-data seeding. Built in Full-stack app (23 files). Full setup details: [`INSTALL.md`](INSTALL.md).

## Usage guide

Three tasks, one file. `python3 molarmix.py --help` lists them; `--help` after any command
shows its flags, units and examples.

The whole numeric contract: **exactly three of the four quantities in `solve`**, results to
**four significant figures** with an explicit unit on **stdout**, failures as **one line on
stderr** with **exit code 1**.

### 1. Work out a concentration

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

### 2. Build a dilution series

One step from 1 M stock to 100 mL of 0.1 M:

_Full guide: [`USAGE.md`](USAGE.md)_

## FAQ

### Can I deploy MolarMix on my own infrastructure?

It runs entirely on your own machine. Clone, run `./install.sh`, and follow [`INSTALL.md`](INSTALL.md) — the whole stack is in this repo, no external dependencies required.

### What powers MolarMix under the hood?

Full-stack app end-to-end. Every file you need to run the app is here in this repository — code, configuration, seed data. Highlights include molar mass quick lookup.

### Can I use MolarMix in a commercial project?

Yes — Apache-2.0-licensed, so commercial use, modification, and distribution are all permitted. Read the full terms in [LICENSE](LICENSE).

### Is it possible to white-label MolarMix for a client?

White-labeling is supported: fork the MIT-licensed source and rebrand it yourself, or use [cenius.ai](https://cenius.ai/marketplace/p/molarmix?ref=gh&utm_campaign=molarmix-webapp) to make changes in a guided workspace — platform modifications come with full rebrand rights.

### What if I want to add features to MolarMix without coding?

Describe what you want changed on [cenius.ai](https://cenius.ai/marketplace/p/molarmix?ref=gh&utm_campaign=molarmix-webapp) — no code editing needed; the platform produces a fresh build you can download and deploy.

## License & rebranding

Released under the [Apache License 2.0](LICENSE) (© 2026 Cenius AI) — free for personal and commercial use. The Cenius name/logo are trademarks (see NOTICE).

**Need a customized version?** [Remix this app on cenius.ai](https://cenius.ai/marketplace/p/molarmix?ref=gh&utm_campaign=molarmix-webapp) — modifications made on the platform come with **full rebrand & relicense rights** over your derivative.

## Built with cenius.ai

This entire application — code, design, seeded demo data — was generated on **[cenius.ai](https://cenius.ai)** from a plain-English description.

- 🚀 [Build your own app on cenius.ai](https://cenius.ai)
- 🎛️ [Remix MolarMix on the marketplace](https://cenius.ai/marketplace/p/molarmix?ref=gh&utm_campaign=molarmix-webapp) — open it in a workspace, prompt for changes, and ship your own version.

More open-source apps: [the Cenius-ai catalog](https://github.com/Cenius-ai) · [showcase index](https://github.com/Cenius-ai/showcase)
