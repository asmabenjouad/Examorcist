"""Pure SVG generation for the haunted map."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class SpotRender:
    id: int
    name: str
    position_x: float  # 0.0–1.0
    position_y: float  # 0.0–1.0


@dataclass
class GhostRender:
    spot_id: int
    level: int


@dataclass
class RelicRender:
    id: int
    spot_id: int


def render_map(
    spots: list[SpotRender],
    ghosts: list[GhostRender],
    relics: list[RelicRender],
) -> str:
    """Generate the haunted map SVG."""
    W, H = 480, 320

    # Build lookup sets
    haunted: dict[int, int] = {g.spot_id: g.level for g in ghosts}
    relic_map: dict[int, int] = {r.spot_id: r.id for r in relics}

    # Map normalized positions to SVG coordinates
    def px(x: float) -> float:
        return 40 + x * (W - 80)

    def py(y: float) -> float:
        return 40 + y * (H - 80)

    # Origin point (home)
    ox, oy = W // 2, H - 20

    lines = []
    relic_svgs = []
    node_svgs = []

    for spot in spots:
        sx = px(spot.position_x)
        sy = py(spot.position_y)
        ghost_level = haunted.get(spot.id, 0)
        is_haunted = ghost_level > 0

        # Route line from origin to spot
        lines.append(
            f'<line x1="{ox}" y1="{oy}" x2="{sx:.1f}" y2="{sy:.1f}" '
            f'stroke="#4c1d95" stroke-width="1.5" stroke-dasharray="6,4" opacity="0.5"/>'
        )

        # Relic ✦ at midpoint of route
        if spot.id in relic_map:
            mx = (ox + sx) / 2
            my = (oy + sy) / 2
            relic_id = relic_map[spot.id]
            relic_svgs.append(f'''
  <g class="relic" role="button" tabindex="0"
     aria-label="Relique sur la route vers {spot.name}"
     hx-get="/relics/{relic_id}/quest"
     hx-target="#quest-modal"
     hx-trigger="click, keydown[key=='Enter']"
     style="cursor:pointer">
    <circle cx="{mx:.1f}" cy="{my:.1f}" r="12" fill="#2d1b69" stroke="#7c3aed" stroke-width="1.5"/>
    <text x="{mx:.1f}" y="{my + 5:.1f}" text-anchor="middle" font-size="12" fill="#c4b5fd">✦</text>
  </g>''')

        # Ghost emoji stack
        ghost_display = "👻" * ghost_level if ghost_level > 0 else ""
        ghost_aria = f"{ghost_level} démon{'s' if ghost_level > 1 else ''}" if ghost_level > 0 else "aucun démon"

        # Node circle
        node_r = 22
        fill = "#3b0764" if is_haunted else "#2d1b69"
        stroke = "#ef4444" if is_haunted else "#7c3aed"
        stroke_w = 2.5 if is_haunted else 1.5
        pulse_class = ' class="haunted"' if is_haunted else ""

        node_svgs.append(f'''
  <g{pulse_class} role="button" tabindex="0"
     aria-label="{spot.name} — {ghost_aria}"
     hx-get="/spots/{spot.id}/tasks"
     hx-target="#spot-detail"
     hx-trigger="click, keydown[key=='Enter']"
     style="cursor:pointer">
    <circle cx="{sx:.1f}" cy="{sy:.1f}" r="{node_r}"
            fill="{fill}" stroke="{stroke}" stroke-width="{stroke_w}"/>
    <text x="{sx:.1f}" y="{sy - 4:.1f}" text-anchor="middle"
          font-size="10" fill="#e9d5ff" font-family="Nunito,sans-serif">{spot.name[:12]}</text>
    {"" if not ghost_display else f'<text x="{sx:.1f}" y="{sy + 12:.1f}" text-anchor="middle" font-size="11">{ghost_display}</text>'}
  </g>''')

    # Home marker
    home_svg = f'''
  <g role="img" aria-label="Point de départ">
    <circle cx="{ox}" cy="{oy}" r="10" fill="#4c1d95" stroke="#a78bfa" stroke-width="2"/>
    <text x="{ox}" y="{oy + 4}" text-anchor="middle" font-size="10">🏠</text>
  </g>'''

    lines_svg = "\n".join(lines)
    relics_svg = "\n".join(relic_svgs)
    nodes_svg = "\n".join(node_svgs)

    css_pulse = """
  <style>
    @media (prefers-reduced-motion: no-preference) {
      .haunted circle { animation: ghost-pulse 1.8s ease-in-out infinite; }
    }
    @keyframes ghost-pulse {
      0%, 100% { opacity: 1; }
      50% { opacity: 0.5; }
    }
  </style>"""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"
     width="100%" style="max-width:{W}px" role="img" aria-label="Carte hantée de vos repaires">
  {css_pulse}
  <!-- Background -->
  <rect width="{W}" height="{H}" rx="12" fill="#0f0a1e"/>
  <rect width="{W}" height="{H}" rx="12" fill="url(#stars)" opacity="0.4"/>
  <!-- Star scatter -->
  <defs>
    <radialGradient id="stars" cx="50%" cy="50%">
      <stop offset="0%" stop-color="#2d1b69" stop-opacity="0.8"/>
      <stop offset="100%" stop-color="#0f0a1e" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <!-- Decorative stars -->
  <circle cx="30" cy="25" r="1.5" fill="#c4b5fd" opacity="0.6"/>
  <circle cx="80" cy="15" r="1" fill="#c4b5fd" opacity="0.4"/>
  <circle cx="150" cy="30" r="1.5" fill="#c4b5fd" opacity="0.5"/>
  <circle cx="380" cy="20" r="1" fill="#c4b5fd" opacity="0.6"/>
  <circle cx="440" cy="35" r="1.5" fill="#c4b5fd" opacity="0.4"/>
  <circle cx="460" cy="10" r="1" fill="#c4b5fd" opacity="0.5"/>
  <!-- Routes -->
  {lines_svg}
  <!-- Relics -->
  {relics_svg}
  <!-- Nodes -->
  {nodes_svg}
  <!-- Home -->
  {home_svg}
</svg>'''
