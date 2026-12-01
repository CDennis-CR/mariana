# mariana

**A lightweight, scriptable CLI Swiss Army knife for prepping and augmenting data.**

Built in Python by the Comic Relief data engineering team, `mariana` handles repetitive data preparation tasks and powers rapid proof-of-concept (PoC) workflows. Its core design principle is **robustness through simplicity**.

## Philosophy & Open Source

`mariana` is an ad hoc utility created to remove friction from day-to-day data work—not another heavy, mandated platform or toolset that generates endless maintenance tickets. 

When we hit a problem, we write a tool for it and add it here; there is no roadmap or policy to actively build out features just for the sake of it. Every command you find in `mariana` exists because, at some point, it solved a real problem or eased a day-to-day annoyance, however large or small.

We open-sourced it from inception with the hope that generations of Comic Relief engineers (and anyone else who finds it useful) will fork it, add their own magic, and pass it on to fuel creative side projects and quick experiments.

## Installation & Distribution

The Comic Relief team primarily installs and updates `mariana` via `uv`, though the repository is also configured to compile into a standalone executable using `PyInstaller` for environments without Python.


## Getting started

### Installation

```sh
uv tool install https://github.com/CDennis-CR/mariana/archive/refs/heads/main.zip
```

> **Note:** that the above is used as this repo uses SHA256 which will be the standard in git 3.0, however, as of yet `uv` does not provide a flag or default for this and uses SHA1 exclusively. When `uv` catches up we can use the below for installation: 
> ```sh
> uv tool install git+https://github.com/CDennis-CR/mariana
> ```

### Update
```sh
uv tool install --reinstall https://github.com/CDennis-CR/mariana/archive/refs/heads/main.zip
```

> **Note:** as per the above `uv` issue with SHA256 repos, when that is resolved upgrades are possible with:
> ```sh
> uv tool upgrade mariana
> ```

### Usage
The available commands are light on the ground at launch but you can see what is available with:

```sh
mariana --help
```

#### Example: Easting & Northing --> Latitude & Longitude
Example for converting Easting and Northing (for example, from UK government datasets)

```sh
mariana latlon \
--file     input/uk_schools.csv \
--easting  Easting_Column \
--northing Northing_Column \
--verbose  true \
--output   output/uk_schools.csv
```
> Where `--easting` is the column in the csv that holds the easting input coords; and for `--northing` is the column that holds the northing input coords

The output file is a copy of the input file but with the longitude and latitude columns added and populated.

## Build with PyInstaller
```sh
uv run pyinstaller \
--onefile \
--collect-data pyproj \
--name mariana \
--noconfirm \
--clean \
--paths src \
run_mariana.py
```

This is simplified by the `scripts/compile` helper Shellscript.

## Project structure
```text
.
├── LICENSE
├── README.md
├── pyproject.toml
├── run_mariana.py
├── scripts
│   ├── compile
│   ├── gitignore.txt
│   ├── quickstart
│   └── run
└── src
    └── mariana
        ├── __init__.py
        ├── app.py
        └── latlon.py
```

> Created with `tree` 
> 
> **Install with:** `sudo apt update && sudo apt install tree -y`
>
> **Run with:** 
> `tree -R -L 3 -I "build|__pycache__|dist|dummy_data|mariana.spec|uv.lock"`

- *Licence:*
    MIT Licence

- *run_mariana.py:*
    A simply root run wrapper for pyInstaller

- *scripts/:*
    Handy bash scripts for common development and testing tasks

- *src/mariana/:*
    main function sits in `app.py`. Other single files contain a subcommand each - equalling a single well defined and tightly scoped use case per subcommand.

    A subcommand is interfaced in each file as a function such as:
    ```python
    def add_<subcommand_name>_args(parent_parser: argparse.ArgumentParser):
    sub_parser = parent_parser.add_subparsers(
        dest="<subcommand_name>_cmd",
        required=True,
        title="Topline group title for --help",
        description="Description of subcommand group for --help text",
    )
    parser = sub_parser.add_parser(
        "<subcommand_name>", help="Actual subcommand --help text"
    )

    parser.add_argument(<...>
    ```