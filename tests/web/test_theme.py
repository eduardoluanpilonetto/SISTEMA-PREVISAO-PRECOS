"""Tema: contraste WCAG AA dos tokens de cor (RNF-012, US-092)."""

import re
from pathlib import Path

import pytest

CSS = (Path(__file__).resolve().parents[2] / "src/market_signals/web/static/css/app.css").read_text(
    encoding="utf-8"
)
TOKENS = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})\s*;", CSS))


def _luminance(hex_color: str) -> float:
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


FOREGROUNDS = [
    "text",
    "text-muted",
    "accent",
    "pos",
    "neg",
    "warn",
    "nature-simulado",
    "nature-real",
    "nature-sombra",
    "nature-preliminar",
]


@pytest.mark.parametrize("background", ["bg", "surface", "surface-2"])
@pytest.mark.parametrize("foreground", FOREGROUNDS)
def test_text_tokens_meet_wcag_aa(foreground: str, background: str) -> None:
    ratio = contrast(TOKENS[foreground], TOKENS[background])
    assert ratio >= 4.5, f"{foreground} sobre {background}: {ratio:.2f}"


@pytest.mark.parametrize(
    ("fg", "bg"),
    [
        ("danger-text", "danger-bg"),
        ("info-text", "info-bg"),
        ("on-accent", "accent"),
        ("on-accent", "pos"),
        ("on-accent", "neg"),
        ("on-accent", "warn"),
    ],
)
def test_filled_components_meet_wcag_aa(fg: str, bg: str) -> None:
    assert contrast(TOKENS[fg], TOKENS[bg]) >= 4.5
