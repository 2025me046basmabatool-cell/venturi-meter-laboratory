"""
core/config_loader.py
=====================
WHAT THIS FILE DOES
  Reads the two JSON files in the config/ folder (geometry + fluids).
  Paths are built from the location of this file, so the program works from any
  folder or drive (for example E:\\Virtual_Venturi_Lab).
"""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_FOLDER = PROJECT_ROOT / "config"


def _load_json(file_name):
    """Open one JSON file; give a clear message if it is missing or has a typo."""
    path = CONFIG_FOLDER / file_name
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError("Missing configuration file: " + str(path))
    except json.JSONDecodeError as error:
        raise ValueError("Syntax error in " + str(path) + ": " + str(error))


def load_geometry_config():
    """The whole geometry_config.json as a dictionary (all lengths in mm)."""
    return _load_json("geometry_config.json")


def load_fluids():
    """Fluid tables without the '_comment' entry."""
    data = _load_json("fluids.json")
    return {name: table for name, table in data.items() if not name.startswith("_")}
