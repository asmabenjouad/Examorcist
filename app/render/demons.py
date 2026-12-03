"""Pure SVG generation for the demons that haunt study spots."""

from __future__ import annotations

from html import escape

from markupsafe import Markup

_BODIES = {
    "spectre": (
        '<path d="M30 100V58a30 30 0 0 1 60 0v42l-10-8-10 8-10-8-10 8-10-8z" '
        'fill="#f3ebff" stroke="#b57cff" stroke-width="3"/>'
        '<circle cx="50" cy="60" r="5" fill="#1b1030"/>'
        '<circle cx="70" cy="60" r="5" fill="#1b1030"/>'
        '<ellipse cx="60" cy="76" rx="5" ry="6" fill="#1b1030"/>'
    ),
    "phantom": (
        '<path d="M24 108V62a36 36 0 0 1 72 0v46l-9-9-9 9-9-9-9 9-9-9-9 9-9-9z" '
        'fill="#2a1747" stroke="#b57cff" stroke-width="3"/>'
        '<ellipse cx="60" cy="62" rx="22" ry="24" fill="#0a0512"/>'
        '<circle cx="51" cy="60" r="5" fill="#e9d5ff"/>'
        '<circle cx="69" cy="60" r="5" fill="#e9d5ff"/>'
    ),
    "ghoul": (
        '<path d="M34 108c0-26 6-40 26-40s26 14 26 40z" fill="#3a2560" '
        'stroke="#b57cff" stroke-width="3"/>'
        '<circle cx="60" cy="46" r="24" fill="#d9c7f0" stroke="#b57cff" stroke-width="3"/>'
        '<circle cx="51" cy="44" r="6" fill="#0a0512"/>'
        '<circle cx="69" cy="44" r="6" fill="#0a0512"/>'
        '<path d="M46 58l5 6 5-6 4 6 5-6 5 6" fill="none" stroke="#0a0512" '
        'stroke-width="3" stroke-linejoin="round"/>'
        '<path d="M30 92l-12 14M34 98l-8 16M90 92l12 14M86 98l8 16" '
        'stroke="#e9d5ff" stroke-width="3" stroke-linecap="round"/>'
    ),
    "demon": (
        '<path d="M8 96L30 52l14 40zM112 96L90 52l-14 40z" fill="#3a2560" '
        'stroke="#b57cff" stroke-width="2"/>'
        '<path d="M34 112c0-30 8-42 26-42s26 12 26 42z" fill="#1d1033" '
        'stroke="#b57cff" stroke-width="3"/>'
        '<circle cx="60" cy="48" r="24" fill="#2a1747" stroke="#b57cff" stroke-width="3"/>'
        '<path d="M42 32l-8-20 16 12zM78 32l8-20-16 12z" fill="#ffffff"/>'
        '<ellipse cx="51" cy="48" rx="5" ry="3" fill="#ffffff"/>'
        '<ellipse cx="69" cy="48" rx="5" ry="3" fill="#ffffff"/>'
        '<path d="M50 60h20l-4 8-6-5-6 5z" fill="#ffffff"/>'
    ),
}


def demon_svg(name: str, level: int = 1, size: int = 96) -> Markup:
    """Return the SVG of a spot's demon. Empty string when level <= 0."""
    if level <= 0:
        return Markup("")
    level = min(5, level)
    body = _BODIES.get(str(name).lower(), _BODIES["phantom"])
    aura = (
        f'<circle cx="60" cy="68" r="{40 + level * 4}" fill="#b57cff" '
        f'opacity="{0.06 + 0.05 * level:.2f}"/>'
    )
    pips = "".join(
        f'<circle cx="{40 + 10 * i}" cy="124" r="3.5" '
        f'fill="{"#ffffff" if i < level else "#3a2560"}"/>'
        for i in range(5)
    )
    label = escape(f"{name}, level {level}")
    glow = 2 + level * 3
    return Markup(
        f'<svg class="demon-art" width="{size}" height="{round(size * 1.08)}" '
        f'viewBox="0 0 120 130" role="img" aria-label="{label}" '
        f'style="filter:drop-shadow(0 0 {glow}px rgba(181,124,255,.8))">'
        f"{aura}{body}{pips}</svg>"
    )
