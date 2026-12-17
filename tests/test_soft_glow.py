"""Round 59: a soft glow (Rulings 1501-1510; the builder check, 1521-1536, and the code review,
1542, bind)."""
from dataclasses import replace
from itertools import product

import pytest

from theming.palette import (
    BLACK, DARK_BG, GLOW_DARK_PERCENTS, GLOW_LIGHT_PERCENTS, LIGHT_BG, TEXT_MIN, UI_MIN, WHITE,
    Palette, _luminance, _with_glow, build_palettes, contrast, lift_until, mix, step_until,
)
from theming.presets import PRESETS

# --- the palettes without a glow, byte for byte (Ruling 1524) ----------------------------------

# Every ready-made style's colours (its second colour too), black, white, pure yellow and pure
# green; as build_palettes(accent, tinted, coloured_header, second) gave them before round 59.
# Each palette is its sixteen fields in order, "True"/"False" for adjusted. Generated once by a
# script before any change and pasted in. Re-pinned for Ruling 3701 (round 82) by regenerating:
# a diff field by field shows only the coloured header's dark header and pattern changed.
# Re-pinned for Ruling 4701 (round 92) by regenerating (Ruling 4760b): field by field only the dark
# link, accent and edge moved (36 of 52), the second colour's two where there is none (24), and
# the light header's pattern, a tone of the link (18). Then for Ruling 4702: sunshine's and pure
# yellow's coloured header stays light with ink words (#6d5000 and #595900 before), its pattern too.
BEFORE = {
    ("#1f6f5c", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1f6f5c #ffffff #1f6f5c #1f6f5c #ffffff #1b2327 #d7e5e2 False #1f6f5c #ffffff #1f6f5c",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #499580 #0b0f10 #499580 #499580 #1b2225 #e7ecea #233735 True #499580 #0b0f10 #499580",
    ),
    ("#1f6f5c", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1f6f5c #ffffff #1f6f5c #1f6f5c #1f6f5c #ffffff #3c8271 False #1f6f5c #ffffff #1f6f5c",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #499580 #0b0f10 #499580 #499580 #0d6451 #e7ecea #297665 True #499580 #0b0f10 #499580",
    ),
    ("#1f6f5c", "", True, False): (
        "#f2f6f5 #ffffff #1b2327 #56636a #7b878c #1f6f5c #ffffff #1f6f5c #1f6f5c #ffffff #1b2327 #d7e5e2 False #1f6f5c #ffffff #1f6f5c",
        "#131e1e #1b2225 #e7ecea #a3b0b3 #7d8a8e #499580 #0b0f10 #499580 #499580 #1b2225 #e7ecea #233735 True #499580 #0b0f10 #499580",
    ),
    ("#1f6f5c", "", True, True): (
        "#f2f6f5 #ffffff #1b2327 #56636a #7b878c #1f6f5c #ffffff #1f6f5c #1f6f5c #1f6f5c #ffffff #3c8271 False #1f6f5c #ffffff #1f6f5c",
        "#131e1e #1b2225 #e7ecea #a3b0b3 #7d8a8e #499580 #0b0f10 #499580 #499580 #0d6451 #e7ecea #297665 True #499580 #0b0f10 #499580",
    ),
    ("#1d5fa8", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #ffffff #1b2327 #d6e2ef False #1d5fa8 #ffffff #1d5fa8",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #498ad6 #0b0f10 #498ad6 #498ad6 #1b2225 #e7ecea #233545 True #498ad6 #0b0f10 #498ad6",
    ),
    ("#1d5fa8", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #1d5fa8 #ffffff #4179b6 False #1d5fa8 #ffffff #1d5fa8",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #498ad6 #0b0f10 #498ad6 #498ad6 #10559d #e7ecea #316dab True #498ad6 #0b0f10 #498ad6",
    ),
    ("#1d5fa8", "", True, False): (
        "#f1f5fa #ffffff #1b2327 #56636a #7b878c #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #ffffff #1b2327 #d6e2ef False #1d5fa8 #ffffff #1d5fa8",
        "#131d24 #1b2225 #e7ecea #a3b0b3 #7d8a8e #498ad6 #0b0f10 #498ad6 #498ad6 #1b2225 #e7ecea #233545 True #498ad6 #0b0f10 #498ad6",
    ),
    ("#1d5fa8", "", True, True): (
        "#f1f5fa #ffffff #1b2327 #56636a #7b878c #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #1d5fa8 #ffffff #4179b6 False #1d5fa8 #ffffff #1d5fa8",
        "#131d24 #1b2225 #e7ecea #a3b0b3 #7d8a8e #498ad6 #0b0f10 #498ad6 #498ad6 #10559d #e7ecea #316dab True #498ad6 #0b0f10 #498ad6",
    ),
    ("#a23b72", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #a23b72 #ffffff #a23b72 #a23b72 #ffffff #1b2327 #eedce6 False #a23b72 #ffffff #a23b72",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ce6399 #0b0f10 #ce6399 #ce6399 #1b2225 #e7ecea #3b2e3a True #ce6399 #0b0f10 #ce6399",
    ),
    ("#a23b72", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #a23b72 #ffffff #a23b72 #a23b72 #a23b72 #ffffff #b05887 False #a23b72 #ffffff #a23b72",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ce6399 #0b0f10 #ce6399 #ce6399 #8d2760 #e7ecea #a04c7b True #ce6399 #0b0f10 #ce6399",
    ),
    ("#a23b72", "", True, False): (
        "#f9f3f7 #ffffff #1b2327 #56636a #7b878c #a23b72 #ffffff #a23b72 #a23b72 #ffffff #1b2327 #eedce6 False #a23b72 #ffffff #a23b72",
        "#1e1a20 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ce6399 #0b0f10 #ce6399 #ce6399 #1b2225 #e7ecea #3b2e3a True #ce6399 #0b0f10 #ce6399",
    ),
    ("#a23b72", "", True, True): (
        "#f9f3f7 #ffffff #1b2327 #56636a #7b878c #a23b72 #ffffff #a23b72 #a23b72 #a23b72 #ffffff #b05887 False #a23b72 #ffffff #a23b72",
        "#1e1a20 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ce6399 #0b0f10 #ce6399 #ce6399 #8d2760 #e7ecea #a04c7b True #ce6399 #0b0f10 #ce6399",
    ),
    ("#f2b705", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #8c6a03 #b38704 #ffffff #1b2327 #eae4d2 True #f2b705 #0b0f10 #b38704",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #1b2225 #e7ecea #423d1f False #f2b705 #0b0f10 #f2b705",
    ),
    ("#f2b705", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #8c6a03 #b38704 #f2b705 #0b0f10 #c69604 True #f2b705 #0b0f10 #b38704",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #e6ad00 #0b0f10 #bd8e00 False #f2b705 #0b0f10 #f2b705",
    ),
    ("#f2b705", "", True, False): (
        "#fefbf0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #916e03 #b88b04 #ffffff #1b2327 #ebe5d2 True #f2b705 #0b0f10 #b88b04",
        "#242417 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #1b2225 #e7ecea #423d1f False #f2b705 #0b0f10 #f2b705",
    ),
    ("#f2b705", "", True, True): (
        "#fefbf0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #916e03 #b88b04 #f2b705 #0b0f10 #c69604 True #f2b705 #0b0f10 #b88b04",
        "#242417 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #e6ad00 #0b0f10 #bd8e00 False #f2b705 #0b0f10 #f2b705",
    ),
    ("#e4572e", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #e4572e #0b0f10 #c04927 #e4572e #ffffff #1b2327 #f4ded8 True #e4572e #0b0f10 #e4572e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #e75930 #0b0f10 #e75930 #e75930 #1b2225 #e7ecea #402c27 True #e75930 #0b0f10 #e75930",
    ),
    ("#e4572e", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #e4572e #0b0f10 #c04927 #e4572e #e4572e #0b0f10 #e97554 True #e4572e #0b0f10 #e4572e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #e75930 #0b0f10 #e75930 #e75930 #972800 #e7ecea #aa4f2e True #e75930 #0b0f10 #e75930",
    ),
    ("#e4572e", "", True, False): (
        "#fdf5f2 #ffffff #1b2327 #56636a #7b878c #e4572e #0b0f10 #c04927 #e4572e #ffffff #1b2327 #f4ded8 True #e4572e #0b0f10 #e4572e",
        "#231c1b #1b2225 #e7ecea #a3b0b3 #7d8a8e #e75930 #0b0f10 #e75930 #e75930 #1b2225 #e7ecea #402c27 True #e75930 #0b0f10 #e75930",
    ),
    ("#e4572e", "", True, True): (
        "#fdf5f2 #ffffff #1b2327 #56636a #7b878c #e4572e #0b0f10 #c04927 #e4572e #e4572e #0b0f10 #e97554 True #e4572e #0b0f10 #e4572e",
        "#231c1b #1b2225 #e7ecea #a3b0b3 #7d8a8e #e75930 #0b0f10 #e75930 #e75930 #972800 #e7ecea #aa4f2e True #e75930 #0b0f10 #e75930",
    ),
    ("#3d4a5c", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #3d4a5c #ffffff #3d4a5c #3d4a5c #ffffff #1b2327 #dcdee2 False #3d4a5c #ffffff #3d4a5c",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #7a899d #0b0f10 #7a899d #7a899d #1b2225 #e7ecea #2c353b True #7a899d #0b0f10 #7a899d",
    ),
    ("#3d4a5c", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #3d4a5c #ffffff #3d4a5c #3d4a5c #3d4a5c #ffffff #606b79 False #3d4a5c #ffffff #3d4a5c",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #7a899d #0b0f10 #7a899d #7a899d #3d4a5c #e7ecea #606b79 True #7a899d #0b0f10 #7a899d",
    ),
    ("#3d4a5c", "", True, False): (
        "#f3f4f5 #ffffff #1b2327 #56636a #7b878c #3d4a5c #ffffff #3d4a5c #3d4a5c #ffffff #1b2327 #dcdee2 False #3d4a5c #ffffff #3d4a5c",
        "#151b1e #1b2225 #e7ecea #a3b0b3 #7d8a8e #7a899d #0b0f10 #7a899d #7a899d #1b2225 #e7ecea #2c353b True #7a899d #0b0f10 #7a899d",
    ),
    ("#3d4a5c", "", True, True): (
        "#f3f4f5 #ffffff #1b2327 #56636a #7b878c #3d4a5c #ffffff #3d4a5c #3d4a5c #3d4a5c #ffffff #606b79 False #3d4a5c #ffffff #3d4a5c",
        "#151b1e #1b2225 #e7ecea #a3b0b3 #7d8a8e #7a899d #0b0f10 #7a899d #7a899d #3d4a5c #e7ecea #606b79 True #7a899d #0b0f10 #7a899d",
    ),
    ("#1f4e8c", "#d52b1e", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1f4e8c #ffffff #1f4e8c #1f4e8c #ffffff #1b2327 #d7dfea False #d52b1e #ffffff #d52b1e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5889cc #0b0f10 #5889cc #5889cc #1b2225 #e7ecea #263543 True #d52b1e #ffffff #d52b1e",
    ),
    ("#1f4e8c", "#d52b1e", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1f4e8c #ffffff #1f4e8c #1f4e8c #1f4e8c #ffffff #476ea1 False #d52b1e #ffffff #d52b1e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5889cc #0b0f10 #5889cc #5889cc #1f4e8c #e7ecea #456ca0 True #d52b1e #ffffff #d52b1e",
    ),
    ("#1f4e8c", "#d52b1e", True, False): (
        "#f2f4f8 #ffffff #1b2327 #56636a #7b878c #1f4e8c #ffffff #1f4e8c #1f4e8c #ffffff #1b2327 #d7dfea False #d52b1e #ffffff #d52b1e",
        "#131b22 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5889cc #0b0f10 #5889cc #5889cc #1b2225 #e7ecea #263543 True #d52b1e #ffffff #d52b1e",
    ),
    ("#1f4e8c", "#d52b1e", True, True): (
        "#f2f4f8 #ffffff #1b2327 #56636a #7b878c #1f4e8c #ffffff #1f4e8c #1f4e8c #1f4e8c #ffffff #476ea1 False #d52b1e #ffffff #d52b1e",
        "#131b22 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5889cc #0b0f10 #5889cc #5889cc #1f4e8c #e7ecea #456ca0 True #d52b1e #ffffff #d52b1e",
    ),
    ("#2e7d32", "#f4a300", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #2e7d32 #ffffff #2e7d32 #2e7d32 #ffffff #1b2327 #d9e8da False #f4a300 #0b0f10 #be7f00",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #4a984c #0b0f10 #4a984c #4a984c #1b2225 #e7ecea #23372c True #f4a300 #0b0f10 #f4a300",
    ),
    ("#2e7d32", "#f4a300", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #2e7d32 #ffffff #2e7d32 #2e7d32 #2e7d32 #ffffff #266729 False #f4a300 #0b0f10 #be7f00",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #4a984c #0b0f10 #4a984c #4a984c #12671b #e7ecea #2e7936 True #f4a300 #0b0f10 #f4a300",
    ),
    ("#2e7d32", "#f4a300", True, False): (
        "#f2f7f3 #ffffff #1b2327 #56636a #7b878c #2e7d32 #ffffff #2e7d32 #2e7d32 #ffffff #1b2327 #d9e8da False #f4a300 #0b0f10 #be7f00",
        "#141f1b #1b2225 #e7ecea #a3b0b3 #7d8a8e #4a984c #0b0f10 #4a984c #4a984c #1b2225 #e7ecea #23372c True #f4a300 #0b0f10 #f4a300",
    ),
    ("#2e7d32", "#f4a300", True, True): (
        "#f2f7f3 #ffffff #1b2327 #56636a #7b878c #2e7d32 #ffffff #2e7d32 #2e7d32 #2e7d32 #ffffff #266729 False #f4a300 #0b0f10 #be7f00",
        "#141f1b #1b2225 #e7ecea #a3b0b3 #7d8a8e #4a984c #0b0f10 #4a984c #4a984c #12671b #e7ecea #2e7936 True #f4a300 #0b0f10 #f4a300",
    ),
    ("#0e6f7c", "#e4572e", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #0e6f7c #ffffff #0e6f7c #0e6f7c #ffffff #1b2327 #d4e5e7 False #e4572e #0b0f10 #e4572e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #3f93a0 #0b0f10 #3f93a0 #3f93a0 #1b2225 #e7ecea #21363b True #e4572e #0b0f10 #e4572e",
    ),
    ("#0e6f7c", "#e4572e", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #0e6f7c #ffffff #0e6f7c #0e6f7c #0e6f7c #ffffff #0b5b66 False #e4572e #0b0f10 #e4572e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #3f93a0 #0b0f10 #3f93a0 #3f93a0 #00616d #e7ecea #1f747f True #e4572e #0b0f10 #e4572e",
    ),
    ("#0e6f7c", "#e4572e", True, False): (
        "#f1f6f7 #ffffff #1b2327 #56636a #7b878c #0e6f7c #ffffff #0e6f7c #0e6f7c #ffffff #1b2327 #d4e5e7 False #e4572e #0b0f10 #e4572e",
        "#121e21 #1b2225 #e7ecea #a3b0b3 #7d8a8e #3f93a0 #0b0f10 #3f93a0 #3f93a0 #1b2225 #e7ecea #21363b True #e4572e #0b0f10 #e4572e",
    ),
    ("#0e6f7c", "#e4572e", True, True): (
        "#f1f6f7 #ffffff #1b2327 #56636a #7b878c #0e6f7c #ffffff #0e6f7c #0e6f7c #0e6f7c #ffffff #0b5b66 False #e4572e #0b0f10 #e4572e",
        "#121e21 #1b2225 #e7ecea #a3b0b3 #7d8a8e #3f93a0 #0b0f10 #3f93a0 #3f93a0 #00616d #e7ecea #1f747f True #e4572e #0b0f10 #e4572e",
    ),
    ("#000000", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #000000 #ffffff #000000 #000000 #ffffff #1b2327 #d1d1d1 False #000000 #ffffff #000000",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #888888 #0b0f10 #888888 #888888 #1b2225 #e7ecea #2f3437 True #888888 #0b0f10 #888888",
    ),
    ("#000000", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #000000 #ffffff #000000 #000000 #000000 #ffffff #2e2e2e False #000000 #ffffff #000000",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #888888 #0b0f10 #888888 #888888 #3e3e3e #e7ecea #616161 True #888888 #0b0f10 #888888",
    ),
    ("#000000", "", True, False): (
        "#f0f0f0 #ffffff #1b2327 #56636a #7b878c #000000 #ffffff #000000 #000000 #ffffff #1b2327 #d1d1d1 False #000000 #ffffff #000000",
        "#111517 #1b2225 #e7ecea #a3b0b3 #7d8a8e #888888 #0b0f10 #888888 #888888 #1b2225 #e7ecea #2f3437 True #888888 #0b0f10 #888888",
    ),
    ("#000000", "", True, True): (
        "#f0f0f0 #ffffff #1b2327 #56636a #7b878c #000000 #ffffff #000000 #000000 #000000 #ffffff #2e2e2e False #000000 #ffffff #000000",
        "#111517 #1b2225 #e7ecea #a3b0b3 #7d8a8e #888888 #0b0f10 #888888 #888888 #3e3e3e #e7ecea #616161 True #888888 #0b0f10 #888888",
    ),
    ("#ffffff", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #707070 #8a8a8a #ffffff #1b2327 #e5e5e5 True #ffffff #0b0f10 #8a8a8a",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #1b2225 #e7ecea #444a4c False #ffffff #0b0f10 #ffffff",
    ),
    ("#ffffff", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #707070 #8a8a8a #ffffff #0b0f10 #d1d1d1 True #ffffff #0b0f10 #8a8a8a",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #555555 #e7ecea #696a6a False #ffffff #0b0f10 #ffffff",
    ),
    ("#ffffff", "", True, False): (
        "#ffffff #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #757575 #949494 #ffffff #1b2327 #e6e6e6 True #ffffff #0b0f10 #949494",
        "#252a2b #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #1b2225 #e7ecea #444a4c False #ffffff #0b0f10 #ffffff",
    ),
    ("#ffffff", "", True, True): (
        "#ffffff #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #757575 #949494 #ffffff #0b0f10 #d1d1d1 True #ffffff #0b0f10 #949494",
        "#252a2b #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #555555 #e7ecea #696a6a False #ffffff #0b0f10 #ffffff",
    ),
    ("#ffff00", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #707000 #8f8f00 #ffffff #1b2327 #e5e5d1 True #ffff00 #0b0f10 #8f8f00",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #1b2225 #e7ecea #444a1e False #ffff00 #0b0f10 #ffff00",
    ),
    ("#ffff00", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #707000 #8f8f00 #ffff00 #0b0f10 #d1d100 True #ffff00 #0b0f10 #8f8f00",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #bfbf00 #0b0f10 #9d9d00 False #ffff00 #0b0f10 #ffff00",
    ),
    ("#ffff00", "", True, False): (
        "#fffff0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #7a7a00 #999900 #ffffff #1b2327 #e7e7d1 True #ffff00 #0b0f10 #999900",
        "#252a17 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #1b2225 #e7ecea #444a1e False #ffff00 #0b0f10 #ffff00",
    ),
    ("#ffff00", "", True, True): (
        "#fffff0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #7a7a00 #999900 #ffff00 #0b0f10 #d1d100 True #ffff00 #0b0f10 #999900",
        "#252a17 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #bfbf00 #0b0f10 #9d9d00 False #ffff00 #0b0f10 #ffff00",
    ),
    ("#00ff00", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #008000 #00a300 #ffffff #1b2327 #d1e8d1 True #00ff00 #0b0f10 #00a300",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #1b2225 #e7ecea #164a1e False #00ff00 #0b0f10 #00ff00",
    ),
    ("#00ff00", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #008000 #00a300 #00ff00 #0b0f10 #00d100 True #00ff00 #0b0f10 #00a300",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #006900 #e7ecea #005600 False #00ff00 #0b0f10 #00ff00",
    ),
    ("#00ff00", "", True, False): (
        "#f0fff0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #008500 #00a800 #ffffff #1b2327 #d1e9d1 True #00ff00 #0b0f10 #00a800",
        "#112a17 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #1b2225 #e7ecea #164a1e False #00ff00 #0b0f10 #00ff00",
    ),
    ("#00ff00", "", True, True): (
        "#f0fff0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #008500 #00a800 #00ff00 #0b0f10 #00d100 True #00ff00 #0b0f10 #00a800",
        "#112a17 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #006900 #e7ecea #005600 False #00ff00 #0b0f10 #00ff00",
    ),
}

COLOURS = [(preset["accent"], preset["second_colour"]) for preset in PRESETS] + [
    ("#000000", ""), ("#ffffff", ""), ("#ffff00", ""), ("#00ff00", "")]


def palette_of(line: str) -> Palette:
    values = line.split()
    values[12] = values[12] == "True"  # adjusted
    return Palette(*values)


def test_the_pin_covers_every_colour_with_and_without_tint_and_header():
    assert len(COLOURS) == 13
    assert set(BEFORE) == {(accent, second, tinted, header) for (accent, second), tinted, header
                           in product(COLOURS, (False, True), (False, True))}


@pytest.mark.parametrize("key", list(BEFORE), ids=lambda key: "-".join(map(str, key)))
def test_plain_and_tinted_palettes_are_as_before(key):
    accent, second, tinted, header = key
    light, dark = BEFORE[key]
    assert build_palettes(accent, tinted, header, second or None) == (palette_of(light), palette_of(dark))


def test_the_glow_fields_are_last_and_empty_without_a_glow():
    names = list(Palette.__dataclass_fields__)
    assert names[-3:] == ["second_edge", "glow_a", "glow_b"]
    assert Palette.__dataclass_fields__["glow_a"].default == ""
    assert Palette.__dataclass_fields__["glow_b"].default == ""
    for (accent, second), tinted, header in product(COLOURS, (False, True), (False, True)):
        palettes = build_palettes(accent, tinted, header, second or None)
        assert build_palettes(accent, tinted, header, second or None, glow=False) == palettes
        for palette in palettes:
            assert palette.glow_a == palette.glow_b == ""


# --- the glow's palettes (Rulings 1503, 1522, 1523, 1542) --------------------------------------

GRID = ["#%02x%02x%02x" % c for c in product(range(0, 256, 51), repeat=3)]
# The colours above, the grid, and second colours from black to white on a few club colours.
GLOW_COLOURS = COLOURS + [(accent, "") for accent in GRID] + [
    (accent, second) for accent in ("#1f6f5c", "#f2b705", "#000000", "#ffffff")
    for second in ("#000000", "#ffffff", "#ffff00", "#0000ff", "#777777", "#e07a2e")]
LIGHT, DARK = (LIGHT_BG, BLACK, range(16, 5, -1)), (DARK_BG, WHITE, range(14, 5, -1))


def glows(accent, second, base, percent):
    return mix(accent, base, percent / 100), mix(second or accent, base, percent / 100)


def channels(colour: str) -> list[int]:
    return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]


def inside(colour: str, glow: str, base: str) -> bool:
    """Whether ``colour`` lies in the box between a glow and the page: each channel between the
    glow's and the page's."""
    return all(min(g, b) <= c <= max(g, b) for c, g, b in zip(channels(colour), channels(glow), channels(base)))


def corners(glow: str, base: str) -> tuple[str, str]:
    """The two corners of the box between a glow and the page (Ruling 1542): per channel the
    lower of the two, then the higher. Luminance rises with each channel, so they are the box's
    darkest and lightest colours."""
    pairs = list(zip(channels(glow), channels(base)))
    return ("#%02x%02x%02x" % tuple(min(pair) for pair in pairs),
            "#%02x%02x%02x" % tuple(max(pair) for pair in pairs))


def boxes(glow_a, glow_b, base) -> list[str]:
    """The corners of both glows' boxes: every colour a browser draws for the glows lies in one
    of them (Ruling 1542)."""
    return list(dict.fromkeys(corners(glow_a, base) + corners(glow_b, base)))


def readable(palette, glow_a, glow_b) -> bool:
    return all(contrast(fg, corner) >= TEXT_MIN for fg in (palette.text, palette.muted)
               for corner in boxes(glow_a, glow_b, palette.bg))


def strength_of(palette, accent, second, base, percents):
    """The percentage the palette's glows were mixed at, or None for no glow."""
    if not palette.glow_a:
        assert palette.glow_b == ""
        return None
    [percent] = [p for p in percents if glows(accent, second, base, p) == (palette.glow_a, palette.glow_b)][:1]
    return percent


@pytest.mark.parametrize("accent, second", GLOW_COLOURS)
def test_the_glow_is_the_strongest_that_text_and_muted_read_on(accent, second):
    for palette, (base, _towards, percents) in zip(build_palettes(accent, second=second or None, glow=True),
                                                   (LIGHT, DARK)):
        assert palette.bg == base  # a glow look's page is the plain one
        percent = strength_of(palette, accent, second, base, percents)
        stronger = [p for p in percents if percent is None or p > percent]
        for p in stronger:  # every stronger glow fails text or muted
            assert not readable(palette, *glows(accent, second, base, p)), (p, percent)
        if percent is not None:
            assert readable(palette, palette.glow_a, palette.glow_b)


@pytest.mark.parametrize("accent, second", GLOW_COLOURS)
def test_links_lines_and_edges_are_stepped_against_the_glows(accent, second):
    for palette, plain, (_base, towards, _percents) in zip(
        build_palettes(accent, second=second or None, glow=True),
        build_palettes(accent, second=second or None), (LIGHT, DARK),
    ):
        assert palette.glow_a  # every colour has a glow (Ruling 1540c)
        # The cards and the corners of both glows' boxes, which hold the page, the glows and
        # everything a browser draws between them (Ruling 1542).
        backgrounds = [palette.card, *boxes(palette.glow_a, palette.glow_b, palette.bg)]
        assert all(inside(colour, glow, palette.bg) for glow in (palette.glow_a, palette.glow_b)
                   for colour in (glow, palette.bg, *corners(glow, palette.bg)))
        for background in backgrounds:
            for fg in (palette.text, palette.muted, palette.link):
                assert contrast(fg, background) >= TEXT_MIN, (fg, background)
            for line in (palette.border, palette.edge, palette.second_edge):
                assert contrast(line, background) >= UI_MIN, (line, background)
        # The same rule as without a glow, with the boxes' corners as backgrounds too (Rulings
        # 1523, 1542); on a dark page the link is lifted in the club's hue (Ruling 4701), and so is a
        # second colour's edge in its own (Ruling 4761b).
        reach = lift_until(accent, backgrounds) if towards == WHITE else step_until(accent, towards, backgrounds)
        assert palette.link == reach
        assert palette.border == step_until(plain.border, towards, backgrounds, UI_MIN)
        assert palette.edge == step_until(plain.accent, towards, backgrounds, UI_MIN)
        if towards == WHITE and second:
            assert palette.second_edge == lift_until(plain.second, backgrounds, UI_MIN)
        else:
            assert palette.second_edge == step_until(plain.second, towards, backgrounds, UI_MIN)


@pytest.mark.parametrize("accent, second", GLOW_COLOURS)
@pytest.mark.parametrize("header", [False, True])
def test_the_rest_of_the_palette_is_the_plain_ones(accent, second, header):
    """The header and its pattern keep their colours (the header is opaque and above the glow),
    and so do the page, the cards, the text, the buttons and the second colour."""
    kept = ("bg", "card", "text", "muted", "accent", "on_accent", "header", "on_header", "pattern",
            "second", "on_second")
    for glow, plain in zip(build_palettes(accent, False, header, second or None, glow=True),
                           build_palettes(accent, False, header, second or None)):
        assert {name: getattr(glow, name) for name in kept} == {name: getattr(plain, name) for name in kept}


@pytest.mark.parametrize("accent, second", GLOW_COLOURS)
def test_without_a_second_colour_both_glows_are_the_club_colours(accent, second):
    for palette, (base, _towards, percents) in zip(build_palettes(accent, second=second or None, glow=True),
                                                   (LIGHT, DARK)):
        percent = strength_of(palette, accent, second, base, percents)
        assert palette.glow_a == mix(accent, base, percent / 100)
        assert palette.glow_b == mix(second or accent, base, percent / 100)
        if not second:
            assert palette.glow_a == palette.glow_b


@pytest.mark.parametrize("glow, base", [
    ("#d4e0d8", LIGHT_BG), ("#f0f7f2", LIGHT_BG), ("#f3f7ea", LIGHT_BG), ("#312d16", DARK_BG),
    ("#2d1a1a", DARK_BG), (LIGHT_BG, LIGHT_BG), ("#000000", "#ffffff"),
])
def test_every_colour_a_gradient_draws_lies_in_its_box(glow, base):
    """The exact colour of a gradient is round(t * glow + (1 - t) * page) per channel, for t from 1
    in the page's top corner to 0 where the glow ends. A browser does not draw exactly that: Chromium
    dithers, moving pixels by 1 per channel either way around the exact mix, while staying in the
    box between the glow and the page (Ruling 1542). The box's two corners are its darkest and its
    lightest colours, so they bound every pixel, exact or dithered."""
    dark_corner, light_corner = corners(glow, base)
    exact = {mix(glow, base, i / 2000) for i in range(2001)}
    moved = ([c + d for c, d in zip(channels(colour), step)]
             for colour in exact for step in product((-1, 0, 1), repeat=3))
    drawn = {"#%02x%02x%02x" % tuple(colour) for colour in moved if all(0 <= c <= 255 for c in colour)}
    drawn = {colour for colour in drawn if inside(colour, glow, base)}  # the exact mixes too
    assert {glow, base} <= exact <= drawn
    assert inside(dark_corner, glow, base) and inside(light_corner, glow, base)
    for colour in drawn:
        assert _luminance(dark_corner) <= _luminance(colour) <= _luminance(light_corner), colour


def test_a_pixel_can_be_darker_than_both_ends_and_than_every_exact_mix():
    """Why Ruling 1542 checks the corners of the glow's box. For a pale, very bright colour the
    green channel rises from the page to the glow while red falls, so an exact mix in between is
    darker than both ends: with only the two (Ruling 1523 as written) #ccffff's link has 4.49:1
    there (Ruling 1540f). And a browser dithers: for #ddffcc, Chromium drew #f5f5ed on the home
    page (light, row 82, at 390 and 1280 wide), darker than every exact mix, where the link that
    was stepped against the exact mixes (1540f) has 4.487:1. The box's dark corner is darker
    still, and the link now keeps 4.5:1 on it."""
    light, _dark = build_palettes("#ccffff", glow=True)
    only_two = step_until("#ccffff", BLACK, [light.bg, light.card, light.glow_a, light.glow_b])
    shade = "#f5f5f0"
    assert shade in {mix(light.glow_a, light.bg, i / 2000) for i in range(2001)}
    assert contrast(only_two, light.bg) >= TEXT_MIN and contrast(only_two, light.glow_a) >= TEXT_MIN
    assert contrast(only_two, shade) < TEXT_MIN
    assert light.link != only_two and contrast(light.link, shade) >= TEXT_MIN

    light, _dark = build_palettes("#ddffcc", glow=True)
    exact = {mix(light.glow_a, light.bg, i / 2000) for i in range(2001)}
    pixel, stepped_on_the_mixes = "#f5f5ed", "#66755e"
    assert pixel not in exact and inside(pixel, light.glow_a, light.bg)
    assert all(_luminance(pixel) < _luminance(colour) for colour in exact)
    assert min(contrast(stepped_on_the_mixes, colour) for colour in exact) >= TEXT_MIN
    assert contrast(stepped_on_the_mixes, pixel) < TEXT_MIN
    dark_corner = corners(light.glow_a, light.bg)[0]
    assert _luminance(dark_corner) <= _luminance(pixel)
    assert light.link != stepped_on_the_mixes
    assert contrast(light.link, dark_corner) >= TEXT_MIN and contrast(light.link, pixel) >= TEXT_MIN


def test_the_measured_strengths():
    """What the loop finds for the ready-made colours and the extremes (Ruling 1522; black is
    the one below 14 % in light, Ruling 1540c)."""
    found = {}
    for accent, second in COLOURS:
        light, dark = build_palettes(accent, second=second or None, glow=True)
        found[accent] = (strength_of(light, accent, second, *LIGHT[::2]),
                         strength_of(dark, accent, second, *DARK[::2]))
    assert found == {
        "#1f6f5c": (16, 14), "#1d5fa8": (16, 14), "#a23b72": (15, 14), "#f2b705": (16, 14),
        "#e4572e": (16, 14), "#3d4a5c": (14, 14), "#1f4e8c": (14, 14), "#2e7d32": (16, 14),
        "#0e6f7c": (16, 14), "#000000": (10, 14), "#ffffff": (16, 14), "#ffff00": (16, 14),
        "#00ff00": (16, 14),
    }


def test_below_six_percent_there_is_no_glow():
    """No fixed text colour fails down to 6 % today (black passes at 10 % in light, white at
    14 % in dark), so the floor is shown with a muted colour that no glow keeps."""
    light, dark = build_palettes("#1f6f5c")
    for plain, (base, towards, percents) in ((light, LIGHT), (dark, DARK)):
        # The faintest muted that still reads on the page itself.
        faint = replace(plain, muted=step_until(base, plain.muted, [base]))
        assert contrast(faint.muted, base) >= TEXT_MIN
        # 6 % still fails, so no glow at all and the palette is the plain one.
        assert not readable(faint, *glows("#1f6f5c", "", base, 6))
        assert _with_glow(faint, "#1f6f5c", None, base, towards, percents) == faint
    # The strengths tried: 16 % (light) and 14 % (dark) down to 6 %, in 1 % steps.
    assert (GLOW_LIGHT_PERCENTS, GLOW_DARK_PERCENTS) == (range(16, 5, -1), range(14, 5, -1))
    assert (LIGHT[2], DARK[2]) == (GLOW_LIGHT_PERCENTS, GLOW_DARK_PERCENTS)


def test_adjusted_says_whether_the_club_colour_was_changed_for_buttons_or_links():
    """Ruling 1540b: the meaning it has without a glow, with the glow's link."""
    for accent, second in GLOW_COLOURS:
        light, dark = build_palettes(accent, second=second or None, glow=True)
        assert light.adjusted == (light.accent != accent or light.link != accent)
        assert dark.adjusted == (dark.link != accent)


# --- the glow's box: the code review (Ruling 1542) ---------------------------------------------

# What the review of round 59 found short in Chromium, which dithers the gradients: the club
# colour, the colour that fell short and, where the review named it, the pixel it fell short on.
REVIEWED = [
    ("#ddffcc", "link", "#f5f5ed"), ("#aaff66", "link", "#edf6dd"), ("#aaffaa", "edge", None),
    *[("#bbff%02x" % blue, "edge", None) for blue in range(0, 0x56, 0x11)],
    ("#eeff66", "edge", None), ("#eeff77", "link", None), ("#eeff88", "link", None),
    ("#99ffaa", "link", None), ("#66ffee", "link", None), ("#ff0022", "muted", None),
]
NEEDS = {"text": TEXT_MIN, "muted": TEXT_MIN, "link": TEXT_MIN,
         "border": UI_MIN, "edge": UI_MIN, "second_edge": UI_MIN}


def short_of_the_box(palette) -> list:
    """Every colour on the page that falls short of its ratio against a corner of either glow's
    box, or whose luminance lies between the box's corners (then the corners would not bound it)."""
    short = []
    for glow in (palette.glow_a, palette.glow_b):
        dark_corner, light_corner = corners(glow, palette.bg)
        for name, minimum in NEEDS.items():
            colour = getattr(palette, name)
            if min(contrast(colour, dark_corner), contrast(colour, light_corner)) < minimum or (
                    _luminance(dark_corner) < _luminance(colour) < _luminance(light_corner)):
                short.append((name, colour, glow))
    return short


@pytest.mark.parametrize("accent, name, pixel", REVIEWED, ids=lambda value: str(value))
def test_what_the_review_found_reaches_its_ratio_on_both_corners(accent, name, pixel):
    for palette in build_palettes(accent, glow=True):
        assert palette.glow_a and short_of_the_box(palette) == []
    if pixel:
        light, _dark = build_palettes(accent, glow=True)
        assert inside(pixel, light.glow_a, light.bg)
        assert contrast(getattr(light, name), pixel) >= NEEDS[name]


@pytest.mark.parametrize("red", range(0, 256, 17))
def test_every_colour_of_the_17_step_grid_reaches_its_ratios_on_both_corners(red):
    """The 4096 colours of a 17-step grid, as the club colour, light and dark: every colour on the
    page keeps its ratio against both corners of each glow's box, and so against every colour in
    the box, dithered or not (Ruling 1542)."""
    for green, blue in product(range(0, 256, 17), repeat=2):
        accent = "#%02x%02x%02x" % (red, green, blue)
        for palette in build_palettes(accent, glow=True):
            assert short_of_the_box(palette) == [], accent


# The glow's palettes of every colour pinned above (the ready-made styles, black, white, pure
# yellow and pure green), with and without the coloured header, as build_palettes(accent, False,
# coloured_header, second, glow=True) gave them before Ruling 1542: the sixteen fields of the
# pin above, then glow_a and glow_b. Generated by a script before the change and pasted in.
# Re-pinned for Ruling 3701 as BEFORE: only the coloured header's dark header and pattern changed.
# Re-pinned for Ruling 4701 as BEFORE (Ruling 4760b): only the dark link, accent and edge (18 of 26),
# the second colour's two where there is none (12) and the light header's pattern (9) moved; then
# for Ruling 4702 sunshine's and pure yellow's coloured header, its words and its pattern.
GLOW_BEFORE = {
    ("#1f6f5c", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #1f6f5c #ffffff #1e6d5a #1f6f5c #ffffff #1b2327 #d7e5e2 True #1f6f5c #ffffff #1f6f5c #d4e0d8 #d4e0d8",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #499580 #0b0f10 #499580 #499580 #1b2225 #e7ecea #233735 True #499580 #0b0f10 #499580 #142322 #142322",
    ),
    ("#1f6f5c", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #1f6f5c #ffffff #1e6d5a #1f6f5c #1f6f5c #ffffff #3c8271 True #1f6f5c #ffffff #1f6f5c #d4e0d8 #d4e0d8",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #499580 #0b0f10 #499580 #499580 #0d6451 #e7ecea #297665 True #499580 #0b0f10 #499580 #142322 #142322",
    ),
    ("#1d5fa8", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #717c81 #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #ffffff #1b2327 #d6e2ef False #1d5fa8 #ffffff #1d5fa8 #d4dde4 #d4dde4",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #498ad6 #0b0f10 #498ad6 #498ad6 #1b2225 #e7ecea #233545 True #498ad6 #0b0f10 #498ad6 #14212d #14212d",
    ),
    ("#1d5fa8", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #717c81 #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #1d5fa8 #ffffff #4179b6 False #1d5fa8 #ffffff #1d5fa8 #d4dde4 #d4dde4",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #498ad6 #0b0f10 #498ad6 #498ad6 #10559d #e7ecea #316dab True #498ad6 #0b0f10 #498ad6 #14212d #14212d",
    ),
    ("#a23b72", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #a23b72 #ffffff #a23b72 #a23b72 #ffffff #1b2327 #eedce6 False #a23b72 #ffffff #a23b72 #ead9dd #ead9dd",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ce6399 #0b0f10 #ce6399 #ce6399 #1b2225 #e7ecea #3b2e3a True #ce6399 #0b0f10 #ce6399 #261c25 #261c25",
    ),
    ("#a23b72", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #a23b72 #ffffff #a23b72 #a23b72 #a23b72 #ffffff #b05887 False #a23b72 #ffffff #a23b72 #ead9dd #ead9dd",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ce6399 #0b0f10 #ce6399 #ce6399 #8d2760 #e7ecea #a04c7b True #ce6399 #0b0f10 #ce6399 #261c25 #261c25",
    ),
    ("#f2b705", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #836303 #a98004 #ffffff #1b2327 #eae4d2 True #f2b705 #0b0f10 #a98004 #f6ebca #f6ebca",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #1b2225 #e7ecea #423d1f False #f2b705 #0b0f10 #f2b705 #312d16 #312d16",
    ),
    ("#f2b705", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #836303 #a98004 #f2b705 #0b0f10 #c69604 True #f2b705 #0b0f10 #a98004 #f6ebca #f6ebca",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #e6ad00 #0b0f10 #bd8e00 False #f2b705 #0b0f10 #f2b705 #312d16 #312d16",
    ),
    ("#e4572e", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #768286 #e4572e #0b0f10 #a94022 #db542c #ffffff #1b2327 #f4ded8 True #e4572e #0b0f10 #db542c #f4dcd1 #f4dcd1",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #e75930 #0b0f10 #ea5c33 #e75930 #1b2225 #e7ecea #402c27 True #e75930 #0b0f10 #e75930 #2f201c #2f201c",
    ),
    ("#e4572e", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #768286 #e4572e #0b0f10 #a94022 #db542c #e4572e #0b0f10 #e97554 True #e4572e #0b0f10 #db542c #f4dcd1 #f4dcd1",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #e75930 #0b0f10 #ea5c33 #e75930 #972800 #e7ecea #aa4f2e True #e75930 #0b0f10 #e75930 #2f201c #2f201c",
    ),
    ("#3d4a5c", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #3d4a5c #ffffff #3d4a5c #3d4a5c #ffffff #1b2327 #dcdee2 False #3d4a5c #ffffff #3d4a5c #dddddb #dddddb",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #7a899d #0b0f10 #7a899d #7a899d #1b2225 #e7ecea #2c353b True #7a899d #0b0f10 #7a899d #181e22 #181e22",
    ),
    ("#3d4a5c", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #3d4a5c #ffffff #3d4a5c #3d4a5c #3d4a5c #ffffff #606b79 False #3d4a5c #ffffff #3d4a5c #dddddb #dddddb",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #7a899d #0b0f10 #7a899d #7a899d #3d4a5c #e7ecea #606b79 True #7a899d #0b0f10 #7a899d #181e22 #181e22",
    ),
    ("#1f4e8c", "#d52b1e", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #1f4e8c #ffffff #1f4e8c #1f4e8c #ffffff #1b2327 #d7dfea False #d52b1e #ffffff #d52b1e #d9dee2 #f2d9d3",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5889cc #0b0f10 #5889cc #5889cc #1b2225 #e7ecea #263543 True #d52b1e #ffffff #d52b1e #141f29 #2d1a1a",
    ),
    ("#1f4e8c", "#d52b1e", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #1f4e8c #ffffff #1f4e8c #1f4e8c #1f4e8c #ffffff #476ea1 False #d52b1e #ffffff #d52b1e #d9dee2 #f2d9d3",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5889cc #0b0f10 #5889cc #5889cc #1f4e8c #e7ecea #456ca0 True #d52b1e #ffffff #d52b1e #141f29 #2d1a1a",
    ),
    ("#2e7d32", "#f4a300", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #2e7d32 #ffffff #29702d #2e7d32 #ffffff #1b2327 #d9e8da True #f4a300 #0b0f10 #ab7200 #d7e2d2 #f7e8ca",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #4a984c #0b0f10 #55a356 #4a984c #1b2225 #e7ecea #23372c True #f4a300 #0b0f10 #f4a300 #16251c #322b16",
    ),
    ("#2e7d32", "#f4a300", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #2e7d32 #ffffff #29702d #2e7d32 #2e7d32 #ffffff #266729 True #f4a300 #0b0f10 #ab7200 #d7e2d2 #f7e8ca",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #4a984c #0b0f10 #55a356 #4a984c #12671b #e7ecea #2e7936 True #f4a300 #0b0f10 #f4a300 #16251c #322b16",
    ),
    ("#0e6f7c", "#e4572e", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #0e6f7c #ffffff #0d6b77 #0e6f7c #ffffff #1b2327 #d4e5e7 True #e4572e #0b0f10 #d6522b #d2e0dd #f4dcd1",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #3f93a0 #0b0f10 #4195a3 #3f93a0 #1b2225 #e7ecea #21363b True #e4572e #0b0f10 #e4572e #112327 #2f201c",
    ),
    ("#0e6f7c", "#e4572e", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #0e6f7c #ffffff #0d6b77 #0e6f7c #0e6f7c #ffffff #0b5b66 True #e4572e #0b0f10 #d6522b #d2e0dd #f4dcd1",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #3f93a0 #0b0f10 #4195a3 #3f93a0 #00616d #e7ecea #1f747f True #e4572e #0b0f10 #e4572e #112327 #2f201c",
    ),
    ("#000000", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #000000 #ffffff #000000 #000000 #ffffff #1b2327 #d1d1d1 False #000000 #ffffff #000000 #dedcd8 #dedcd8",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #888888 #0b0f10 #888888 #888888 #1b2225 #e7ecea #2f3437 True #888888 #0b0f10 #888888 #0f1416 #0f1416",
    ),
    ("#000000", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #747f84 #000000 #ffffff #000000 #000000 #000000 #ffffff #2e2e2e False #000000 #ffffff #000000 #dedcd8 #dedcd8",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #888888 #0b0f10 #888888 #888888 #3e3e3e #e7ecea #616161 True #888888 #0b0f10 #888888 #0f1416 #0f1416",
    ),
    ("#ffffff", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #707070 #8a8a8a #ffffff #1b2327 #e5e5e5 True #ffffff #0b0f10 #8a8a8a #f8f7f2 #f8f7f2",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #1b2225 #e7ecea #444a4c False #ffffff #0b0f10 #ffffff #333739 #333739",
    ),
    ("#ffffff", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #707070 #8a8a8a #ffffff #0b0f10 #d1d1d1 True #ffffff #0b0f10 #8a8a8a #f8f7f2 #f8f7f2",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #555555 #e7ecea #696a6a False #ffffff #0b0f10 #ffffff #333739 #333739",
    ),
    ("#ffff00", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #707000 #8f8f00 #ffffff #1b2327 #e5e5d1 True #ffff00 #0b0f10 #8f8f00 #f8f7ca #f8f7ca",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #1b2225 #e7ecea #444a1e False #ffff00 #0b0f10 #ffff00 #333716 #333716",
    ),
    ("#ffff00", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #707000 #8f8f00 #ffff00 #0b0f10 #d1d100 True #ffff00 #0b0f10 #8f8f00 #f8f7ca #f8f7ca",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #bfbf00 #0b0f10 #9d9d00 False #ffff00 #0b0f10 #ffff00 #333716 #333716",
    ),
    ("#00ff00", "", False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #007a00 #009e00 #ffffff #1b2327 #d1e8d1 True #00ff00 #0b0f10 #009e00 #cff7ca #cff7ca",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #1b2225 #e7ecea #164a1e False #00ff00 #0b0f10 #00ff00 #0f3716 #0f3716",
    ),
    ("#00ff00", "", True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #007a00 #009e00 #00ff00 #0b0f10 #00d100 True #00ff00 #0b0f10 #009e00 #cff7ca #cff7ca",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #006900 #e7ecea #005600 False #00ff00 #0b0f10 #00ff00 #0f3716 #0f3716",
    ),
}
# What Ruling 1542 changed among them: pure green's light edges, one step darker, since the box's
# dark corner #cff5ca (the glow's red and blue, the page's green) has 2.98:1 with #009e00.
MOVED = {("#00ff00", "", header): {"edge": "#009900", "second_edge": "#009900"} for header in (False, True)}


def test_the_glow_pin_covers_every_colour_with_and_without_header():
    assert set(GLOW_BEFORE) == {(accent, second, header) for (accent, second), header
                                in product(COLOURS, (False, True))}


@pytest.mark.parametrize("key", list(GLOW_BEFORE), ids=lambda key: "-".join(map(str, key)))
def test_the_glow_palettes_of_the_pinned_colours_are_as_before(key):
    accent, second, header = key
    light, dark = (palette_of(line) for line in GLOW_BEFORE[key])
    assert build_palettes(accent, False, header, second or None, glow=True) == (
        replace(light, **MOVED.get(key, {})), dark)


# --- the choice and the migration (Rulings 1501, 1531) -----------------------------------------

import importlib  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from io import StringIO  # noqa: E402
from pathlib import Path  # noqa: E402

from django.core.management import call_command  # noqa: E402
from django.utils import translation  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, EN, PREVIEW_URL, form_data, set_appearance  # noqa: E402
from tests.test_card_style import LOOKS, all_css  # noqa: E402
from theming.look_code import look_code, read_look_code  # noqa: E402
from theming.models import Appearance, EarlierLook, PlannedLook, SavedStyle  # noqa: E402
from theming.theme import GLOW_CSS, Theme, _colours, current_theme, theme_from  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GLOW_RULE = (
    "html body{background:"
    "radial-gradient(min(70vw, 60rem) 45rem at 0 0, var(--glow-a), transparent 70%) no-repeat,"
    "radial-gradient(min(70vw, 60rem) 45rem at 100% 0, var(--glow-b), transparent 70%) no-repeat,"
    "var(--bg)}"
)
COMFORT_RULE = "@media (prefers-contrast: more), (forced-colors: active), print{html body{background:var(--bg)}}"
# Alpine: a second colour, so the two glows differ.
ALPINE = {"accent": "#1f4e8c", "second_colour": "#d52b1e", "font": "modern", "heading_font": "classic",
          "header": "colour", "background": "glow"}


def test_soft_glow_is_the_third_background():
    field = Appearance._meta.get_field("background")
    assert Appearance.Background.GLOW == "glow"
    # Re-pinned by Ruling 2324 (round 67): paper after it, so four.
    assert Appearance.Background.values == ["plain", "tinted", "glow", "paper"]
    assert (field.max_length, field.default) == (10, "plain")
    with translation.override("en"):
        assert [str(label) for label in Appearance.Background.labels] == ["Plain", "Tinted", "Soft glow", "Paper"]
        assert str(field.verbose_name) == "Background"


def test_the_stored_looks_keep_it_as_they_keep_any_value():
    for model in (EarlierLook, SavedStyle, PlannedLook):
        field = model._meta.get_field("background")
        assert (field.max_length, field.choices) == (10, None)


def test_the_migration_changes_only_the_choices():
    migration = importlib.import_module("theming.migrations.0024_background_glow").Migration
    assert migration.dependencies == [("theming", "0023_cover_style")]
    [operation] = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AlterField", "appearance", "background")
    assert operation.field.choices == [("plain", "Plain"), ("tinted", "Tinted"), ("glow", "Soft glow")]
    assert (operation.field.default, operation.field.max_length) == ("plain", 10)
    assert operation.field.verbose_name == "Background"


@pytest.mark.django_db
def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db
def test_the_editor_offers_and_saves_it(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    select = re.search(r'<select name="background".*?</select>', html, re.S).group(0)
    # Re-pinned by Ruling 2324 (round 67): paper after it.
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == [
        ("plain", "Plain"), ("tinted", "Tinted"), ("glow", "Soft glow"), ("paper", "Paper")]
    response = admin_client.post(CHANGE_URL, form_data(background="glow"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().background == "glow"


# --- the theme (Rulings 1505, 1524, 1525) ------------------------------------------------------

def test_the_theme_says_whether_the_page_glows():
    assert Theme.__dataclass_fields__["glow"].default is False
    for background, glow in (("plain", False), ("tinted", False), ("glow", True), ("aurora", False)):
        theme = theme_from(Appearance(background=background))
        assert theme.glow is glow
        assert bool(theme.light.glow_a) is glow and bool(theme.dark.glow_a) is glow


def test_theme_from_builds_the_glow_palettes():
    theme = theme_from(Appearance(**ALPINE))
    assert (theme.light, theme.dark) == build_palettes("#1f4e8c", False, True, "#d52b1e", glow=True)
    assert theme.light.glow_a != theme.light.glow_b  # the second colour's glow


@pytest.mark.parametrize("name", LOOKS)
def test_plain_and_tinted_write_no_glow(name):
    """Every CSS the theme writes for plain and tinted looks is as before (test_card_style and
    test_motion pin their bytes) and names no glow."""
    css = all_css(LOOKS[name])
    assert "--glow" not in css and "radial-gradient" not in css and "html body" not in css


def test_the_variables_are_declared_with_the_glow_only():
    light, dark = build_palettes("#1f6f5c", glow=True)
    assert _colours(light, glow=True).endswith(f"--glow-a:{light.glow_a};--glow-b:{light.glow_b};")
    assert _colours(dark, second=True, glow=True).endswith(
        f"--second-edge:{dark.second_edge};--glow-a:{dark.glow_a};--glow-b:{dark.glow_b};")
    assert "--glow" not in _colours(light) + _colours(dark, second=True)
    # A scheme whose loop found no glow (Ruling 1525): transparent, so the rule still works and
    # never shows the other scheme's glow.
    none = replace(dark, glow_a="", glow_b="")
    assert _colours(none, glow=True).endswith("--glow-a:transparent;--glow-b:transparent;")


def test_the_glow_css_is_the_rule_then_the_comfort_and_paper_fallback():
    assert GLOW_CSS == GLOW_RULE + COMFORT_RULE


def test_follow_the_device_carries_both_schemes_and_paper():
    theme = theme_from(Appearance(**ALPINE))
    light, dark = theme.light, theme.dark
    css = str(theme.page_css)
    assert css.count(GLOW_CSS) == 1
    root, rest = css.split("}", 1)
    assert f"--glow-a:{light.glow_a};--glow-b:{light.glow_b};" in root
    dark_block = re.search(r"@media \(prefers-color-scheme: dark\)\{:root\{(.*?)\}\}", rest).group(1)
    assert f"--glow-a:{dark.glow_a};--glow-b:{dark.glow_b};" in dark_block
    paper = re.search(r"@media print\{:root\{color-scheme:light;(.*?)\}\}", rest).group(1)
    assert f"--glow-a:{light.glow_a};--glow-b:{light.glow_b};" in paper
    # The comfort rule comes after the glow's, so it wins where both apply.
    assert css.index(GLOW_RULE) < css.index(COMFORT_RULE)


@pytest.mark.parametrize("dark_mode, mode", [("off", "light"), ("on", "dark")])
def test_always_light_and_always_dark_carry_their_scheme(dark_mode, mode):
    theme = theme_from(Appearance(**ALPINE, dark_mode=dark_mode))
    palette = getattr(theme, mode)
    css = str(theme.page_css)
    assert css == theme.css_for_mode(mode, only=True, text=True) + (
        f"@media print{{:root{{color-scheme:light;{_colours(theme.light, True, True)}}}}}")
    assert css.startswith(f":root{{color-scheme:only {mode};")
    assert f"--glow-a:{palette.glow_a};--glow-b:{palette.glow_b};" in css.split("}", 1)[0]
    assert css.count(GLOW_CSS) == 1


def test_the_previews_css_carries_the_rule_and_print_documents_do_not():
    """Ruling 1528: css_for_mode(text=True) is the editor's previews'; without text it is the
    poster's and the programme's, which never draw the glow."""
    theme = theme_from(Appearance(**ALPINE))
    for mode in ("light", "dark"):
        palette = getattr(theme, mode)
        for only in (False, True):
            with_text = str(theme.css_for_mode(mode, only=only, text=True))
            assert with_text.count(GLOW_CSS) == 1
            assert f"--glow-a:{palette.glow_a};--glow-b:{palette.glow_b};" in with_text
            assert "radial-gradient" not in theme.css_for_mode(mode, only=only)
    assert "radial-gradient" not in theme_from(Appearance(**{**ALPINE, "background": "plain"})).css_for_mode(
        "light", text=True)


@pytest.mark.django_db
@pytest.mark.parametrize("dark_mode", ["auto", "off", "on"])
def test_the_members_pages_wear_it(client, dark_mode):
    set_appearance(**ALPINE, dark_mode=dark_mode)
    for url in ("/", "/privacy/", "/my/"):
        style = re.search(r"<style>(.*?)</style>", client.get(url, **EN).content.decode(), re.S).group(1)
        assert style == current_theme().page_css
        assert style.count(GLOW_CSS) == 1


@pytest.mark.django_db
def test_site_css_is_unchanged_and_comes_after_the_theme(client):
    """The rule is in the page's own CSS, before site.css; `html body` beats site.css's `body`
    whatever the order (Ruling 1526)."""
    set_appearance(**ALPINE)
    html = client.get("/", **EN).content.decode()
    assert html.index("<style>") < html.index("signups/site.css")
    site = (ROOT / "signups/static/signups/site.css").read_text()
    assert "glow" not in site and "html body" not in site
    assert re.search(r"(?m)^body \{", site)  # one element: the theme's rule is more specific


@pytest.mark.django_db
def test_the_editor_previews_show_it(admin_client):
    set_appearance()
    for mode in ("light", "dark"):
        for page in ("home", "session"):
            response = admin_client.get(PREVIEW_URL, {"background": "glow", "mode": mode, "page": page}, **EN)
            style = re.search(r"<style>(.*?)</style>", response.content.decode(), re.S).group(1)
            theme = theme_from(Appearance(background="glow"))
            assert style == theme.css_for_mode(mode, text=True)
            assert GLOW_CSS in style


@pytest.mark.django_db
def test_a_previewed_look_on_a_phone_shows_it(client):
    """Round 54's cookie path uses the page CSS (Ruling 1528)."""
    from tests.test_look_code import DEFAULT
    from theming.look_preview import COOKIE, make_token
    set_appearance()
    client.cookies[COOKIE] = make_token(look_code({**DEFAULT, "background": "glow"}))[0]
    html = client.get("/", **EN).content.decode()
    assert GLOW_CSS in html and "look-preview-band" in html


@pytest.mark.django_db
def test_the_poster_and_the_programme_never_draw_it(admin_client):
    from tests.factories import make_session
    set_appearance(**ALPINE)
    session = make_session()
    for url in (f"/admin/signups/session/{session.pk}/poster/", "/admin/signups/session/programme/"):
        response = admin_client.get(url, **EN)
        assert response.status_code == 200
        assert "radial-gradient" not in response.content.decode()


@pytest.mark.django_db
def test_the_organiser_area_is_unaffected(admin_client):
    """Ruling 1508, 1540e: no glow, and its colours are the plain look's, though the glow steps
    the families' link."""
    glow, plain = theme_from(Appearance(**ALPINE)), theme_from(Appearance(**{**ALPINE, "background": "plain"}))
    forest = theme_from(Appearance(background="glow"))
    assert forest.light.link != theme_from(Appearance()).light.link  # the glow steps Forest's link
    assert forest.admin_css == theme_from(Appearance()).admin_css
    assert glow.admin_css == plain.admin_css
    set_appearance(background="glow")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "radial-gradient(min(70vw" not in html and "--glow-a" not in html


# --- emails, the manifest, the link card and the share picture (Rulings 1507, 1529) -----------

def test_no_picture_email_or_manifest_reads_the_glow():
    for path in ("signups/messages.py", "signups/link_card.py", "signups/share_picture.py",
                 "theming/icons.py", "theming/views.py", *map(str, (ROOT / "signups/templates/signups/email").glob("*"))):
        assert "glow" not in (ROOT / path).read_text(), path


@pytest.mark.django_db
def test_emails_keep_the_plain_background(settings):
    from signups import messages
    from tests.test_email_html import DEFAULT_NOTE, fixed_signup
    settings.LANGUAGE_CODE = "en"
    set_appearance(**ALPINE)
    html = messages.build_message(messages.CONFIRM, fixed_signup(), note=DEFAULT_NOTE).html
    bg = current_theme().light.bg
    assert f"background:{bg};" in html
    assert "gradient" not in html and current_theme().light.glow_a not in html


@pytest.mark.django_db
@pytest.mark.parametrize("dark_mode", ["auto", "on"])
def test_the_manifest_keeps_the_plain_background(client, dark_mode):
    set_appearance(**ALPINE, dark_mode=dark_mode)
    data = json.loads(client.get("/manifest.webmanifest").content.decode())
    theme = current_theme()
    assert data["background_color"] == (theme.dark if dark_mode == "on" else theme.light).bg
    assert data["background_color"] in ("#f7f5f0", "#121719")


# --- the look code and earlier looks (Rulings 1501, 1530) --------------------------------------

def test_the_look_code_writes_and_reads_glow():
    look = {"accent": "#1f4e8c", "second_colour": "#d52b1e", "background": "glow", "font": "modern",
            "heading_font": "classic", "corners": "soft", "card_style": "soft", "motion": "none",
            "header": "colour", "pattern": "none", "layout": "list", "text_size": "standard",
            "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}
    code = look_code(look)
    # Re-pinned by Ruling 1726 (round 61): look2/, the edge last; by Ruling 3926 (round 84): look3/, the buttons last;
# by Ruling 4338 (round 88): look4/, the headings' style last.
    assert code == "look4/1f4e8c/d52b1e/glow/modern/classic/soft/soft/none/colour/none/list/standard/auto/straight/filled/standard"
    assert read_look_code(code) == look


@pytest.mark.django_db
def test_an_earlier_look_with_a_glow_says_so(admin_client):
    from django.utils import timezone
    from tests.test_earlier_looks import MODERN, labels
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "background": "glow"}, used_until=timezone.now())
    assert labels(admin_client) == ["Background with a soft glow"]  # Ruling 4810 (round 93)
