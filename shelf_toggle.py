"""Shelf entry. Keep this next to clarisse_spacemouse_fly.py."""
import os
import sys

import ix

script = globals().get("__file__") or sys._getframe().f_code.co_filename
folder = os.path.dirname(os.path.abspath(script))
if not os.path.isfile(os.path.join(folder, "clarisse_spacemouse_fly.py")):
    folder = os.path.join(os.environ["APPDATA"], "Isotropix", "Clarisse", "5.0", "SpaceMouseFly")
if folder not in sys.path:
    sys.path.insert(0, folder)
from clarisse_spacemouse_fly import toggle

toggle(ix)
