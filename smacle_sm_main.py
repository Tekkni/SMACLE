# Copyright (C) 2026 TheTekknician. Licensed under the GNU Affero General Public License v3 (see LICENSE).
# SMACLE for Stability Matrix (experiment): this file takes the place of ComfyUI's main.py in a
# ComfyUI package folder. Stability Matrix starts it as if it were ComfyUI; it runs smacle_sm.py from
# SMACLE's folder (the first folder above this package that has it), which opens a tunnel to ComfyUI
# on your Vast.ai instance. ComfyUI's own main.py is kept next to it as main_comfyui.py (rename it back
# to undo this).
import runpy
import sys
from pathlib import Path

for folder in Path(__file__).resolve().parents:
    found = folder / "smacle_sm.py"
    if found.is_file():
        sys.argv[0] = str(found)
        runpy.run_path(str(found), run_name="__main__")
        break
else:
    sys.exit("SMACLE for Stability Matrix: smacle_sm.py was not found in a folder above this package.")
