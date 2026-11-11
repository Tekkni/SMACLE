# SMACLE for Stability Matrix (experiment): this file takes the place of ComfyUI's main.py in a
# ComfyUI package folder. Stability Matrix starts it as if it were ComfyUI; it runs the newest
# smacle_sm_v*.py from SMACLE's folder, which opens a tunnel to ComfyUI on your Vast.ai instance.
# ComfyUI's own main.py is kept next to it as main_comfyui.py (rename it back to undo this).
import re
import runpy
import sys
from pathlib import Path

for folder in Path(__file__).resolve().parents:
    found = sorted(folder.glob("smacle_sm_v*.py"),
                   key=lambda p: tuple(int(n) for n in re.findall(r"\d+", p.stem.split("_v")[-1])))
    if found:
        sys.argv[0] = str(found[-1])
        runpy.run_path(str(found[-1]), run_name="__main__")
        break
else:
    sys.exit("SMACLE for Stability Matrix: smacle_sm_v*.py was not found in a folder above this package.")
