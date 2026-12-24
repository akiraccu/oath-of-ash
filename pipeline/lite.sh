#!/bin/bash
# lite.sh <name> [extra paths relative to game/ ...] : sync a light private Godot project (code + stand-in mannequin + a few assets) to SCRATCH/lite/<name>, prints its path.
# Fast imports, no fighting over the main project's import lock. Re-run after every edit. Then: gd.sh import <path>; gd.sh check <path>; gd.sh run 30 res://tests/x.tscn <path> -- args
exec ./scratch/tools/py/Scripts/python.exe "$(dirname "$0")/lite.py" "$@"
