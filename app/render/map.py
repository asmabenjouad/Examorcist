"""Pure SVG generation for the haunted map."""

from __future__ import annotations

import textwrap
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
    emoji: str = "👻"
    kind: str = "Fantôme"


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
    W, H = 480, 360

    # Build lookup sets
    haunted: dict[int, GhostRender] = {g.spot_id: g for g in ghosts}
    relic_map: dict[int, int] = {r.spot_id: r.id for r in relics}

    # Map normalized positions to SVG coordinates
    def px(x: float) -> float:
        return 70 + x * (W - 140)

    def py(y: float) -> float:
        return 60 + y * (H - 280)

    def spot_icon(name: str) -> str:
        normalized = name.casefold()
        if "bibli" in normalized or "library" in normalized:
            return "📚"
        if "café" in normalized or "cafe" in normalized:
            return "☕"
        if any(word in normalized for word in ("salle", "cours", "amphi", "classe")):
            return "🏫"
        return "📍"

    # Origin point (home)
    ox, oy = W // 2, H - 48

    node_x = {spot.id: px(spot.position_x) for spot in spots}
    ordered_spots = sorted(spots, key=lambda spot: (node_x[spot.id], spot.id))
    for index in range(1, len(ordered_spots)):
        previous = ordered_spots[index - 1]
        current = ordered_spots[index]
        node_x[current.id] = max(node_x[current.id], node_x[previous.id] + 128)
    if ordered_spots:
        first_x = node_x[ordered_spots[0].id]
        last_x = node_x[ordered_spots[-1].id]
        available_width = W - 128
        if last_x - first_x > available_width:
            scale = available_width / (last_x - first_x)
            for spot in ordered_spots:
                node_x[spot.id] = 64 + (node_x[spot.id] - first_x) * scale
        else:
            if first_x < 64:
                offset = 64 - first_x
            elif last_x > W - 64:
                offset = W - 64 - last_x
            else:
                offset = 0
            for spot in ordered_spots:
                node_x[spot.id] += offset

    lines = []
    relic_svgs = []
    node_svgs = []

    for spot in spots:
        sx = node_x[spot.id]
        sy = py(spot.position_y)
        ghost = haunted.get(spot.id)
        ghost_level = ghost.level if ghost else 0
        is_haunted = ghost_level > 0

        # Route line from origin to spot
        lines.append(
            f'<line class="map-route" x1="{ox}" y1="{oy}" x2="{sx:.1f}" y2="{sy:.1f}"/>'
        )

        # Relic ✦ at midpoint of route
        if spot.id in relic_map:
            mx = ox + (sx - ox) * 0.25
            my = oy + (sy - oy) * 0.25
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
        ghost_aria = (
            f"{ghost.kind} de niveau {ghost_level} à {spot.name}"
            if ghost else f"{spot.name} — aucun démon"
        )

        # Node circle
        node_r = 22
        aura = ""
        if is_haunted:
            aura_class = f"spot-aura aura-level-{ghost_level}"
            if ghost_level >= 4:
                aura_class += " aura-pulse"
            aura = (
                f'<circle class="{aura_class}" cx="{sx:.1f}" cy="{sy:.1f}" '
                f'r="31" stroke-width="{2 + 2 * ghost_level}"/>'
            )
        name_lines = textwrap.wrap(spot.name, width=14) or [spot.name]
        card_height = (132 if is_haunted else 108) + 14 * (len(name_lines) - 1)
        name_svg = "\n".join(
            f'<tspan x="{sx:.1f}" dy="{0 if index == 0 else 14}">{line}</tspan>'
            for index, line in enumerate(name_lines)
        )
        level_badge = ""
        if is_haunted:
            badge_y = sy + 50 + 14 * (len(name_lines) - 1)
            level_badge = f'''
    <rect class="spot-level-badge" x="{sx - 27:.1f}" y="{badge_y:.1f}"
          width="54" height="18" rx="9"/>
    <text class="spot-level-label" x="{sx:.1f}" y="{badge_y + 13:.1f}" text-anchor="middle">
      Niv. {ghost_level}
    </text>'''
        title_attr = f' title="{ghost_aria}"' if ghost else ""
        node_class = f"spot-node level-{ghost_level}" if is_haunted else "spot-node"

        node_svgs.append(f'''
  <g class="{node_class}" role="button" tabindex="0"
     data-spot-id="{spot.id}" aria-pressed="false"{title_attr}
     aria-label="{ghost_aria}"
     hx-get="/spots/{spot.id}/tasks"
     hx-target="#spot-detail"
     hx-trigger="click, keydown[key=='Enter']"
     style="cursor:pointer">
    <title>{ghost_aria}</title>
    <rect class="spot-card-frame" x="{sx - 58:.1f}" y="{sy - 54:.1f}"
          width="116" height="{card_height}" rx="10"/>
    {aura}
    <circle class="spot-icon-circle" cx="{sx:.1f}" cy="{sy:.1f}" r="{node_r}"/>
    <text class="spot-demon" x="{sx:.1f}" y="{sy - 29:.1f}" text-anchor="middle">
      {ghost.emoji if ghost else "✨"}
    </text>
    <text class="spot-icon" x="{sx:.1f}" y="{sy + 7:.1f}" text-anchor="middle">
      {spot_icon(spot.name)}
    </text>
    <text class="spot-label" x="{sx:.1f}" y="{sy + 43:.1f}" text-anchor="middle">
      {name_svg}
    </text>
    {level_badge}
  </g>''')

    # Home marker
    home_svg = f'''
  <g role="img" aria-label="Point de départ">
  <circle class="map-home-circle" cx="{ox}" cy="{oy}" r="16"/>
  <text x="{ox}" y="{oy + 5}" text-anchor="middle" font-size="13">🏠</text>
  <text class="map-home-label" x="{ox}" y="{oy + 36}" text-anchor="middle">Départ</text>
  </g>'''

    lines_svg = "\n".join(lines)
    relics_svg = "\n".join(relic_svgs)
    nodes_svg = "\n".join(node_svgs)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"
     width="100%" style="max-width:{W}px" role="img" aria-label="Carte hantée de vos repaires"
     class="haunted-map-svg">
  <!-- Background -->
  <rect class="map-background" width="{W}" height="{H}" rx="12"/>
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
