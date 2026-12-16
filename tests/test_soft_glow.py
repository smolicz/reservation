"""Round 59: a soft glow (Rulings 1501-1510; the builder check, 1521-1536, binds)."""
from dataclasses import replace
from itertools import product

import pytest

from theming.palette import (
    BLACK, DARK_BG, GLOW_DARK_PERCENTS, GLOW_LIGHT_PERCENTS, LIGHT_BG, TEXT_MIN, UI_MIN, WHITE,
    Palette, _with_glow, build_palettes, contrast, mix, step_until,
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


def readable(palette, glow_a, glow_b) -> bool:
    return all(contrast(fg, g) >= TEXT_MIN for fg in (palette.text, palette.muted) for g in (glow_a, glow_b))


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
        backgrounds = [palette.bg, palette.card, palette.glow_a, palette.glow_b]
        for background in backgrounds:
            for fg in (palette.text, palette.muted, palette.link):
                assert contrast(fg, background) >= TEXT_MIN, (fg, background)
            for line in (palette.border, palette.edge, palette.second_edge):
                assert contrast(line, background) >= UI_MIN, (line, background)
        # The same rule as without a glow, with two more backgrounds (Ruling 1523).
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
