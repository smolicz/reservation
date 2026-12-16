"""Round 59: a soft glow (Rulings 1501-1510; the builder check, 1521-1536, binds)."""
from dataclasses import replace
from itertools import product

import pytest

from theming.palette import (
    BLACK, DARK_BG, GLOW_DARK_PERCENTS, GLOW_LIGHT_PERCENTS, LIGHT_BG, TEXT_MIN, UI_MIN, WHITE,
    Palette, _shades, _with_glow, build_palettes, contrast, mix, step_until,
)
from theming.presets import PRESETS

# --- the palettes without a glow, byte for byte (Ruling 1524) ----------------------------------

# Every ready-made style's colours (its second colour too), black, white, pure yellow and pure
# green; as build_palettes(accent, tinted, coloured_header, second) gave them before round 59.
# Each palette is its sixteen fields in order, "True"/"False" for adjusted. Generated once by a
# script before any change and pasted in.
BEFORE = {
    ("#1f6f5c", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1f6f5c #ffffff #1f6f5c #1f6f5c #ffffff #1b2327 #d7e5e2 False #1f6f5c #ffffff #1f6f5c",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #599486 #0b0f10 #599486 #599486 #1b2225 #e7ecea #263736 True #599486 #0b0f10 #599486",
    ),
    ("#1f6f5c", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1f6f5c #ffffff #1f6f5c #1f6f5c #1f6f5c #ffffff #3c8271 False #1f6f5c #ffffff #1f6f5c",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #599486 #0b0f10 #599486 #599486 #16312d #e7ecea #405653 True #599486 #0b0f10 #599486",
    ),
    ("#1f6f5c", "", True, False): (
        "#f2f6f5 #ffffff #1b2327 #56636a #7b878c #1f6f5c #ffffff #1f6f5c #1f6f5c #ffffff #1b2327 #d7e5e2 False #1f6f5c #ffffff #1f6f5c",
        "#131e1e #1b2225 #e7ecea #a3b0b3 #7d8a8e #599486 #0b0f10 #599486 #599486 #1b2225 #e7ecea #263736 True #599486 #0b0f10 #599486",
    ),
    ("#1f6f5c", "", True, True): (
        "#f2f6f5 #ffffff #1b2327 #56636a #7b878c #1f6f5c #ffffff #1f6f5c #1f6f5c #1f6f5c #ffffff #3c8271 False #1f6f5c #ffffff #1f6f5c",
        "#131e1e #1b2225 #e7ecea #a3b0b3 #7d8a8e #599486 #0b0f10 #599486 #599486 #173631 #e7ecea #415a56 True #599486 #0b0f10 #599486",
    ),
    ("#1d5fa8", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #ffffff #1b2327 #d6e2ef False #1d5fa8 #ffffff #1d5fa8",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5c8cc0 #0b0f10 #5c8cc0 #5c8cc0 #1b2225 #e7ecea #273541 True #5c8cc0 #0b0f10 #5c8cc0",
    ),
    ("#1d5fa8", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #1d5fa8 #ffffff #4179b6 False #1d5fa8 #ffffff #1d5fa8",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5c8cc0 #0b0f10 #5c8cc0 #5c8cc0 #152d44 #e7ecea #3f5366 True #5c8cc0 #0b0f10 #5c8cc0",
    ),
    ("#1d5fa8", "", True, False): (
        "#f1f5fa #ffffff #1b2327 #56636a #7b878c #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #ffffff #1b2327 #d6e2ef False #1d5fa8 #ffffff #1d5fa8",
        "#131d24 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5c8cc0 #0b0f10 #5c8cc0 #5c8cc0 #1b2225 #e7ecea #273541 True #5c8cc0 #0b0f10 #5c8cc0",
    ),
    ("#1d5fa8", "", True, True): (
        "#f1f5fa #ffffff #1b2327 #56636a #7b878c #1d5fa8 #ffffff #1d5fa8 #1d5fa8 #1d5fa8 #ffffff #4179b6 False #1d5fa8 #ffffff #1d5fa8",
        "#131d24 #1b2225 #e7ecea #a3b0b3 #7d8a8e #5c8cc0 #0b0f10 #5c8cc0 #5c8cc0 #16314c #e7ecea #40566c True #5c8cc0 #0b0f10 #5c8cc0",
    ),
    ("#a23b72", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #a23b72 #ffffff #a23b72 #a23b72 #ffffff #1b2327 #eedce6 False #a23b72 #ffffff #a23b72",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #bc7299 #0b0f10 #bc7299 #bc7299 #1b2225 #e7ecea #38303a True #bc7299 #0b0f10 #bc7299",
    ),
    ("#a23b72", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #a23b72 #ffffff #a23b72 #a23b72 #a23b72 #ffffff #b05887 False #a23b72 #ffffff #a23b72",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #bc7299 #0b0f10 #bc7299 #bc7299 #3d2234 #e7ecea #604a59 True #bc7299 #0b0f10 #bc7299",
    ),
    ("#a23b72", "", True, False): (
        "#f9f3f7 #ffffff #1b2327 #56636a #7b878c #a23b72 #ffffff #a23b72 #a23b72 #ffffff #1b2327 #eedce6 False #a23b72 #ffffff #a23b72",
        "#1e1a20 #1b2225 #e7ecea #a3b0b3 #7d8a8e #bc7299 #0b0f10 #bc7299 #bc7299 #1b2225 #e7ecea #38303a True #bc7299 #0b0f10 #bc7299",
    ),
    ("#a23b72", "", True, True): (
        "#f9f3f7 #ffffff #1b2327 #56636a #7b878c #a23b72 #ffffff #a23b72 #a23b72 #a23b72 #ffffff #b05887 False #a23b72 #ffffff #a23b72",
        "#1e1a20 #1b2225 #e7ecea #a3b0b3 #7d8a8e #bc7299 #0b0f10 #bc7299 #bc7299 #462439 #e7ecea #674b5d True #bc7299 #0b0f10 #bc7299",
    ),
    ("#f2b705", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #8c6a03 #b38704 #ffffff #1b2327 #eae4d2 True #f2b705 #0b0f10 #b38704",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #1b2225 #e7ecea #423d1f False #f2b705 #0b0f10 #f2b705",
    ),
    ("#f2b705", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #8c6a03 #b38704 #f2b705 #0b0f10 #c69604 True #f2b705 #0b0f10 #b38704",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #554713 #e7ecea #74683d False #f2b705 #0b0f10 #f2b705",
    ),
    ("#f2b705", "", True, False): (
        "#fefbf0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #916e03 #b88b04 #ffffff #1b2327 #ebe5d2 True #f2b705 #0b0f10 #b88b04",
        "#242417 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #1b2225 #e7ecea #423d1f False #f2b705 #0b0f10 #f2b705",
    ),
    ("#f2b705", "", True, True): (
        "#fefbf0 #ffffff #1b2327 #56636a #7b878c #f2b705 #0b0f10 #916e03 #b88b04 #f2b705 #0b0f10 #c69604 True #f2b705 #0b0f10 #b88b04",
        "#242417 #1b2225 #e7ecea #a3b0b3 #7d8a8e #f2b705 #0b0f10 #f2b705 #f2b705 #625012 #e7ecea #776935 False #f2b705 #0b0f10 #f2b705",
    ),
    ("#e4572e", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #e4572e #0b0f10 #c04927 #e4572e #ffffff #1b2327 #f4ded8 True #e4572e #0b0f10 #e4572e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #e55e36 #0b0f10 #e55e36 #e55e36 #1b2225 #e7ecea #3f2d28 True #e55e36 #0b0f10 #e55e36",
    ),
    ("#e4572e", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #e4572e #0b0f10 #c04927 #e4572e #e4572e #0b0f10 #e97554 True #e4572e #0b0f10 #e4572e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #e55e36 #0b0f10 #e55e36 #e55e36 #512a1f #e7ecea #705047 True #e55e36 #0b0f10 #e55e36",
    ),
    ("#e4572e", "", True, False): (
        "#fdf5f2 #ffffff #1b2327 #56636a #7b878c #e4572e #0b0f10 #c04927 #e4572e #ffffff #1b2327 #f4ded8 True #e4572e #0b0f10 #e4572e",
        "#231c1b #1b2225 #e7ecea #a3b0b3 #7d8a8e #e55e36 #0b0f10 #e55e36 #e55e36 #1b2225 #e7ecea #3f2d28 True #e55e36 #0b0f10 #e55e36",
    ),
    ("#e4572e", "", True, True): (
        "#fdf5f2 #ffffff #1b2327 #56636a #7b878c #e4572e #0b0f10 #c04927 #e4572e #e4572e #0b0f10 #e97554 True #e4572e #0b0f10 #e4572e",
        "#231c1b #1b2225 #e7ecea #a3b0b3 #7d8a8e #e55e36 #0b0f10 #e55e36 #e55e36 #5d2e21 #e7ecea #7a5449 True #e55e36 #0b0f10 #e55e36",
    ),
    ("#3d4a5c", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #3d4a5c #ffffff #3d4a5c #3d4a5c #ffffff #1b2327 #dcdee2 False #3d4a5c #ffffff #3d4a5c",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #838b97 #0b0f10 #838b97 #838b97 #1b2225 #e7ecea #2e353a True #838b97 #0b0f10 #838b97",
    ),
    ("#3d4a5c", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #3d4a5c #ffffff #3d4a5c #3d4a5c #3d4a5c #ffffff #606b79 False #3d4a5c #ffffff #3d4a5c",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #838b97 #0b0f10 #838b97 #838b97 #232a31 #e7ecea #4b5056 True #838b97 #0b0f10 #838b97",
    ),
    ("#3d4a5c", "", True, False): (
        "#f3f4f5 #ffffff #1b2327 #56636a #7b878c #3d4a5c #ffffff #3d4a5c #3d4a5c #ffffff #1b2327 #dcdee2 False #3d4a5c #ffffff #3d4a5c",
        "#151b1e #1b2225 #e7ecea #a3b0b3 #7d8a8e #838b97 #0b0f10 #838b97 #838b97 #1b2225 #e7ecea #2e353a True #838b97 #0b0f10 #838b97",
    ),
    ("#3d4a5c", "", True, True): (
        "#f3f4f5 #ffffff #1b2327 #56636a #7b878c #3d4a5c #ffffff #3d4a5c #3d4a5c #3d4a5c #ffffff #606b79 False #3d4a5c #ffffff #3d4a5c",
        "#151b1e #1b2225 #e7ecea #a3b0b3 #7d8a8e #838b97 #0b0f10 #838b97 #838b97 #252d35 #e7ecea #4c5359 True #838b97 #0b0f10 #838b97",
    ),
    ("#1f4e8c", "#d52b1e", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1f4e8c #ffffff #1f4e8c #1f4e8c #ffffff #1b2327 #d7dfea False #d52b1e #ffffff #d52b1e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #6b8ab3 #0b0f10 #6b8ab3 #6b8ab3 #1b2225 #e7ecea #29353f True #d52b1e #ffffff #d52b1e",
    ),
    ("#1f4e8c", "#d52b1e", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #1f4e8c #ffffff #1f4e8c #1f4e8c #1f4e8c #ffffff #476ea1 False #d52b1e #ffffff #d52b1e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #6b8ab3 #0b0f10 #6b8ab3 #6b8ab3 #16283c #e7ecea #404f5f True #d52b1e #ffffff #d52b1e",
    ),
    ("#1f4e8c", "#d52b1e", True, False): (
        "#f2f4f8 #ffffff #1b2327 #56636a #7b878c #1f4e8c #ffffff #1f4e8c #1f4e8c #ffffff #1b2327 #d7dfea False #d52b1e #ffffff #d52b1e",
        "#131b22 #1b2225 #e7ecea #a3b0b3 #7d8a8e #6b8ab3 #0b0f10 #6b8ab3 #6b8ab3 #1b2225 #e7ecea #29353f True #d52b1e #ffffff #d52b1e",
    ),
    ("#1f4e8c", "#d52b1e", True, True): (
        "#f2f4f8 #ffffff #1b2327 #56636a #7b878c #1f4e8c #ffffff #1f4e8c #1f4e8c #1f4e8c #ffffff #476ea1 False #d52b1e #ffffff #d52b1e",
        "#131b22 #1b2225 #e7ecea #a3b0b3 #7d8a8e #6b8ab3 #0b0f10 #6b8ab3 #6b8ab3 #1c2e46 #e7ecea #455467 True #d52b1e #ffffff #d52b1e",
    ),
    ("#2e7d32", "#f4a300", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #2e7d32 #ffffff #2e7d32 #2e7d32 #ffffff #1b2327 #d9e8da False #f4a300 #0b0f10 #be7f00",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #58975b #0b0f10 #58975b #58975b #1b2225 #e7ecea #26372f True #f4a300 #0b0f10 #f4a300",
    ),
    ("#2e7d32", "#f4a300", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #2e7d32 #ffffff #2e7d32 #2e7d32 #2e7d32 #ffffff #266729 False #f4a300 #0b0f10 #be7f00",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #58975b #0b0f10 #58975b #58975b #1a3620 #e7ecea #435a48 True #f4a300 #0b0f10 #f4a300",
    ),
    ("#2e7d32", "#f4a300", True, False): (
        "#f2f7f3 #ffffff #1b2327 #56636a #7b878c #2e7d32 #ffffff #2e7d32 #2e7d32 #ffffff #1b2327 #d9e8da False #f4a300 #0b0f10 #be7f00",
        "#141f1b #1b2225 #e7ecea #a3b0b3 #7d8a8e #58975b #0b0f10 #58975b #58975b #1b2225 #e7ecea #26372f True #f4a300 #0b0f10 #f4a300",
    ),
    ("#2e7d32", "#f4a300", True, True): (
        "#f2f7f3 #ffffff #1b2327 #56636a #7b878c #2e7d32 #ffffff #2e7d32 #2e7d32 #2e7d32 #ffffff #266729 False #f4a300 #0b0f10 #be7f00",
        "#141f1b #1b2225 #e7ecea #a3b0b3 #7d8a8e #58975b #0b0f10 #58975b #58975b #1c3b22 #e7ecea #455e4a True #f4a300 #0b0f10 #f4a300",
    ),
    ("#0e6f7c", "#e4572e", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #0e6f7c #ffffff #0e6f7c #0e6f7c #ffffff #1b2327 #d4e5e7 False #e4572e #0b0f10 #e4572e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #48929b #0b0f10 #48929b #48929b #1b2225 #e7ecea #23363a True #e4572e #0b0f10 #e4572e",
    ),
    ("#0e6f7c", "#e4572e", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #0e6f7c #ffffff #0e6f7c #0e6f7c #0e6f7c #ffffff #0b5b66 False #e4572e #0b0f10 #e4572e",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #48929b #0b0f10 #48929b #48929b #113137 #e7ecea #3c565b True #e4572e #0b0f10 #e4572e",
    ),
    ("#0e6f7c", "#e4572e", True, False): (
        "#f1f6f7 #ffffff #1b2327 #56636a #7b878c #0e6f7c #ffffff #0e6f7c #0e6f7c #ffffff #1b2327 #d4e5e7 False #e4572e #0b0f10 #e4572e",
        "#121e21 #1b2225 #e7ecea #a3b0b3 #7d8a8e #48929b #0b0f10 #48929b #48929b #1b2225 #e7ecea #23363a True #e4572e #0b0f10 #e4572e",
    ),
    ("#0e6f7c", "#e4572e", True, True): (
        "#f1f6f7 #ffffff #1b2327 #56636a #7b878c #0e6f7c #ffffff #0e6f7c #0e6f7c #0e6f7c #ffffff #0b5b66 False #e4572e #0b0f10 #e4572e",
        "#121e21 #1b2225 #e7ecea #a3b0b3 #7d8a8e #48929b #0b0f10 #48929b #48929b #11363c #e7ecea #3c5a5f True #e4572e #0b0f10 #e4572e",
    ),
    ("#000000", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #000000 #ffffff #000000 #000000 #ffffff #1b2327 #d1d1d1 False #000000 #ffffff #000000",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #8a8a8a #0b0f10 #8a8a8a #8a8a8a #1b2225 #e7ecea #2f3537 True #8a8a8a #0b0f10 #8a8a8a",
    ),
    ("#000000", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #000000 #ffffff #000000 #000000 #000000 #ffffff #2e2e2e False #000000 #ffffff #000000",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #8a8a8a #0b0f10 #8a8a8a #8a8a8a #25282a #e7ecea #4c4f50 True #8a8a8a #0b0f10 #8a8a8a",
    ),
    ("#000000", "", True, False): (
        "#f0f0f0 #ffffff #1b2327 #56636a #7b878c #000000 #ffffff #000000 #000000 #ffffff #1b2327 #d1d1d1 False #000000 #ffffff #000000",
        "#111517 #1b2225 #e7ecea #a3b0b3 #7d8a8e #8a8a8a #0b0f10 #8a8a8a #8a8a8a #1b2225 #e7ecea #2f3537 True #8a8a8a #0b0f10 #8a8a8a",
    ),
    ("#000000", "", True, True): (
        "#f0f0f0 #ffffff #1b2327 #56636a #7b878c #000000 #ffffff #000000 #000000 #000000 #ffffff #2e2e2e False #000000 #ffffff #000000",
        "#111517 #1b2225 #e7ecea #a3b0b3 #7d8a8e #8a8a8a #0b0f10 #8a8a8a #8a8a8a #242728 #e7ecea #4b4e4f True #8a8a8a #0b0f10 #8a8a8a",
    ),
    ("#ffffff", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #707070 #8a8a8a #ffffff #1b2327 #e5e5e5 True #ffffff #0b0f10 #8a8a8a",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #1b2225 #e7ecea #444a4c False #ffffff #0b0f10 #ffffff",
    ),
    ("#ffffff", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #707070 #8a8a8a #ffffff #0b0f10 #d1d1d1 True #ffffff #0b0f10 #8a8a8a",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #595d5e #e7ecea #494c4d False #ffffff #0b0f10 #ffffff",
    ),
    ("#ffffff", "", True, False): (
        "#ffffff #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #757575 #949494 #ffffff #1b2327 #e6e6e6 True #ffffff #0b0f10 #949494",
        "#252a2b #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #1b2225 #e7ecea #444a4c False #ffffff #0b0f10 #ffffff",
    ),
    ("#ffffff", "", True, True): (
        "#ffffff #ffffff #1b2327 #56636a #7b878c #ffffff #0b0f10 #757575 #949494 #ffffff #0b0f10 #d1d1d1 True #ffffff #0b0f10 #949494",
        "#252a2b #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffffff #0b0f10 #ffffff #ffffff #666a6b #e7ecea #545758 False #ffffff #0b0f10 #ffffff",
    ),
    ("#ffff00", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #707000 #8f8f00 #ffffff #1b2327 #e5e5d1 True #ffff00 #0b0f10 #8f8f00",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #1b2225 #e7ecea #444a1e False #ffff00 #0b0f10 #ffff00",
    ),
    ("#ffff00", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #707000 #8f8f00 #ffff00 #0b0f10 #d1d100 True #ffff00 #0b0f10 #8f8f00",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #595d12 #e7ecea #6a6e2c False #ffff00 #0b0f10 #ffff00",
    ),
    ("#ffff00", "", True, False): (
        "#fffff0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #7a7a00 #999900 #ffffff #1b2327 #e7e7d1 True #ffff00 #0b0f10 #999900",
        "#252a17 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #1b2225 #e7ecea #444a1e False #ffff00 #0b0f10 #ffff00",
    ),
    ("#ffff00", "", True, True): (
        "#fffff0 #ffffff #1b2327 #56636a #7b878c #ffff00 #0b0f10 #7a7a00 #999900 #ffff00 #0b0f10 #d1d100 True #ffff00 #0b0f10 #999900",
        "#252a17 #1b2225 #e7ecea #a3b0b3 #7d8a8e #ffff00 #0b0f10 #ffff00 #ffff00 #666a10 #e7ecea #54570d False #ffff00 #0b0f10 #ffff00",
    ),
    ("#00ff00", "", False, False): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #008000 #00a300 #ffffff #1b2327 #d1e8d1 True #00ff00 #0b0f10 #00a300",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #1b2225 #e7ecea #164a1e False #00ff00 #0b0f10 #00ff00",
    ),
    ("#00ff00", "", False, True): (
        "#f7f5f0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #008000 #00a300 #00ff00 #0b0f10 #00d100 True #00ff00 #0b0f10 #00a300",
        "#121719 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #0d5d12 #e7ecea #347739 False #00ff00 #0b0f10 #00ff00",
    ),
    ("#00ff00", "", True, False): (
        "#f0fff0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #008500 #00a800 #ffffff #1b2327 #d1e9d1 True #00ff00 #0b0f10 #00a800",
        "#112a17 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #1b2225 #e7ecea #164a1e False #00ff00 #0b0f10 #00ff00",
    ),
    ("#00ff00", "", True, True): (
        "#f0fff0 #ffffff #1b2327 #56636a #7b878c #00ff00 #0b0f10 #008500 #00a800 #00ff00 #0b0f10 #00d100 True #00ff00 #0b0f10 #00a800",
        "#112a17 #1b2225 #e7ecea #a3b0b3 #7d8a8e #00ff00 #0b0f10 #00ff00 #00ff00 #0c6a10 #e7ecea #0a570d False #00ff00 #0b0f10 #00ff00",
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


# --- the glow's palettes (Rulings 1503, 1522, 1523) --------------------------------------------

GRID = ["#%02x%02x%02x" % c for c in product(range(0, 256, 51), repeat=3)]
# The colours above, the grid, and second colours from black to white on a few club colours.
GLOW_COLOURS = COLOURS + [(accent, "") for accent in GRID] + [
    (accent, second) for accent in ("#1f6f5c", "#f2b705", "#000000", "#ffffff")
    for second in ("#000000", "#ffffff", "#ffff00", "#0000ff", "#777777", "#e07a2e")]
LIGHT, DARK = (LIGHT_BG, BLACK, range(16, 5, -1)), (DARK_BG, WHITE, range(14, 5, -1))


def glows(accent, second, base, percent):
    return mix(accent, base, percent / 100), mix(second or accent, base, percent / 100)


def drawn(glow_a, glow_b, base) -> list[str]:
    """Every colour the two gradients draw, from each glow to the page (Ruling 1540f)."""
    return list(dict.fromkeys(_shades(glow_a, base) + _shades(glow_b, base)))


def readable(palette, glow_a, glow_b) -> bool:
    return all(contrast(fg, g) >= TEXT_MIN for fg in (palette.text, palette.muted)
               for g in drawn(glow_a, glow_b, palette.bg))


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
        # The page, the cards, both glows and every shade between them (Ruling 1540f).
        backgrounds = [palette.card, *drawn(palette.glow_a, palette.glow_b, palette.bg)]
        assert {palette.bg, palette.glow_a, palette.glow_b} <= set(backgrounds)
        for background in backgrounds:
            for fg in (palette.text, palette.muted, palette.link):
                assert contrast(fg, background) >= TEXT_MIN, (fg, background)
            for line in (palette.border, palette.edge, palette.second_edge):
                assert contrast(line, background) >= UI_MIN, (line, background)
        # The same rule as without a glow, with the glows' colours as backgrounds too (Rulings
        # 1523, 1540f).
        assert palette.link == step_until(accent, towards, backgrounds)
        assert palette.border == step_until(plain.border, towards, backgrounds, UI_MIN)
        assert palette.edge == step_until(plain.accent, towards, backgrounds, UI_MIN)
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
def test_the_shades_are_every_colour_a_gradient_draws(glow, base):
    """A browser draws round(t * glow + (1 - t) * page) per channel for every t from 1 at the
    corner to 0 where the glow ends: _shades finds each of those colours, the glow first."""
    shades = _shades(glow, base)
    assert (shades[0], shades[-1]) == (glow, base) and len(set(shades)) == len(shades)
    assert {mix(glow, base, i / 20000) for i in range(20001)} <= set(shades)
    # Nothing outside the box between the two ends, and at most one colour per crossing.
    for shade in shades:
        assert all(min(g, b) <= c <= max(g, b) for c, g, b in zip(*(
            [int(colour[i:i + 2], 16) for i in (1, 3, 5)] for colour in (shade, glow, base))))
    crossings = sum(abs(int(glow[i:i + 2], 16) - int(base[i:i + 2], 16)) for i in (1, 3, 5))
    assert len(shades) <= 2 * crossings + 1


def test_a_shade_between_page_and_glow_can_be_darker_than_both():
    """Why Ruling 1540f checks every shade: for a pale, very bright colour the green channel
    rises while red falls, and a shade in between is darker than the page and the glow. With
    only the two (Ruling 1523 as written) this link has 4.49:1 there."""
    light, _dark = build_palettes("#ccffff", glow=True)
    only_two = step_until("#ccffff", BLACK, [light.bg, light.card, light.glow_a, light.glow_b])
    shade = "#f5f5f0"
    assert shade in _shades(light.glow_a, light.bg)
    assert contrast(only_two, light.bg) >= TEXT_MIN and contrast(only_two, light.glow_a) >= TEXT_MIN
    assert contrast(only_two, shade) < TEXT_MIN
    assert light.link != only_two and contrast(light.link, shade) >= TEXT_MIN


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
    assert Appearance.Background.values == ["plain", "tinted", "glow"]
    assert (field.max_length, field.default) == (10, "plain")
    with translation.override("en"):
        assert [str(label) for label in Appearance.Background.labels] == ["Plain", "Tinted", "Soft glow"]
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
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == [
        ("plain", "Plain"), ("tinted", "Tinted"), ("glow", "Soft glow")]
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
            "dark_mode": "auto", "edge": "straight"}
    code = look_code(look)
    # Re-pinned by Ruling 1726 (round 61): look2/, the edge last.
    assert code == "look2/1f4e8c/d52b1e/glow/modern/classic/soft/soft/none/colour/none/list/standard/auto/straight"
    assert read_look_code(code) == look


@pytest.mark.django_db
def test_an_earlier_look_with_a_glow_says_so(admin_client):
    from django.utils import timezone
    from tests.test_earlier_looks import MODERN, labels
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "background": "glow"}, used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · Background with a soft glow"]
