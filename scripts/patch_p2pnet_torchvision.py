#!/usr/bin/env python3
"""
Fix CrowdCounting-P2PNet compatibility issues for local demos.

Upstream uses float(torchvision.__version__[:3]) < 0.7, which mis-parses
0.22.x as 0.2 and imports removed private APIs (_new_empty_tensor).
Upstream also forces pretrained=True in backbone.py, which can point to
non-portable hardcoded checkpoint paths in some forks.
Run after: git clone ... third_party/CrowdCounting-P2PNet
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MISC = ROOT / "third_party" / "CrowdCounting-P2PNet" / "util" / "misc.py"
BACKBONE = ROOT / "third_party" / "CrowdCounting-P2PNet" / "models" / "backbone.py"

OLD_BLOCK = """# needed due to empty tensor bug in pytorch and torchvision 0.5
import torchvision
if float(torchvision.__version__[:3]) < 0.7:
    from torchvision.ops import _new_empty_tensor
    from torchvision.ops.misc import _output_size"""

NEW_BLOCK = """# needed due to empty tensor bug in pytorch and torchvision 0.5
import torchvision


def _torchvision_version_tuple():
    \"\"\"Parse torchvision version; float(__version__[:3]) breaks for e.g. 0.22.x (reads as 0.2).\"\"\"
    v = torchvision.__version__.split(\"+\")[0].strip()
    parts = v.split(\".\")
    nums = []
    for p in parts[:3]:
        p = \"\".join(c for c in p if c.isdigit())
        nums.append(int(p) if p else 0)
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


_TV_LT_0_7 = _torchvision_version_tuple() < (0, 7, 0)

if _TV_LT_0_7:
    from torchvision.ops import _new_empty_tensor
    from torchvision.ops.misc import _output_size"""

OLD_INTERPOLATE = """    if float(torchvision.__version__[:3]) < 0.7:"""
NEW_INTERPOLATE = """    if _TV_LT_0_7:"""


def main() -> int:
    if not MISC.is_file():
        print(f"Not found: {MISC}\nClone P2PNet first (see README).", file=sys.stderr)
        return 1
    text = MISC.read_text(encoding="utf-8")
    if "_TV_LT_0_7" not in text:
        if OLD_BLOCK not in text:
            print("Unexpected misc.py contents; patch manually or open an issue.", file=sys.stderr)
            return 1
        text = text.replace(OLD_BLOCK, NEW_BLOCK, 1)
        if OLD_INTERPOLATE not in text:
            print("Could not find interpolate version check.", file=sys.stderr)
            return 1
        text = text.replace(OLD_INTERPOLATE, NEW_INTERPOLATE, 1)
        MISC.write_text(text, encoding="utf-8")
        print("Patched:", MISC)
    else:
        print("Already patched:", MISC)

    if not BACKBONE.is_file():
        print(f"Not found: {BACKBONE}", file=sys.stderr)
        return 1
    btxt = BACKBONE.read_text(encoding="utf-8")
    b_old1 = "backbone = models.vgg16_bn(pretrained=True)"
    b_old2 = "backbone = models.vgg16(pretrained=True)"
    changed = False
    if b_old1 in btxt:
        btxt = btxt.replace(b_old1, "backbone = models.vgg16_bn(pretrained=False)", 1)
        changed = True
    if b_old2 in btxt:
        btxt = btxt.replace(b_old2, "backbone = models.vgg16(pretrained=False)", 1)
        changed = True
    if changed:
        BACKBONE.write_text(btxt, encoding="utf-8")
        print("Patched:", BACKBONE)
    else:
        print("Already patched:", BACKBONE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
