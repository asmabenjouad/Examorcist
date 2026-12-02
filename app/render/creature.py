"""Pure SVG generation for the examorcist creature (5 stages)."""

from __future__ import annotations


def render_creature(stage: int, scared: bool, hat_slug: str | None = None) -> str:
    """
    Generate an inline SVG for the creature.

    stage: 1 (Petite lueur) → 5 (Roi des ombres)
    scared: show frightened face when ghosts are active
    hat_slug: optional cosmetic accessory slug
    """
    stage = max(1, min(5, stage))

    # Base size grows with stage
    sizes = [40, 55, 70, 85, 100]
    size = sizes[stage - 1]

    # Colors per stage
    colors = ["#c8b8ff", "#a78bfa", "#7c3aed", "#4c1d95", "#1e0a3c"]
    glow_colors = ["#e9d5ff", "#c4b5fd", "#a78bfa", "#7c3aed", "#4c1d95"]
    color = colors[stage - 1]
    glow = glow_colors[stage - 1]

    cx, cy = 60, 65
    r = size // 2

    # Eyes
    eye_offset = max(6, r // 4)
    eye_y = cy - r // 6
    eye_r = max(4, r // 7)

    if scared:
        left_eye = f'<ellipse cx="{cx - eye_offset}" cy="{eye_y}" rx="{eye_r}" ry="{eye_r + 3}" fill="white"/><circle cx="{cx - eye_offset}" cy="{eye_y}" r="{eye_r // 2 + 1}" fill="#1e0a3c"/>'
        right_eye = f'<ellipse cx="{cx + eye_offset}" cy="{eye_y}" rx="{eye_r}" ry="{eye_r + 3}" fill="white"/><circle cx="{cx + eye_offset}" cy="{eye_y}" r="{eye_r // 2 + 1}" fill="#1e0a3c"/>'
        mouth = f'<path d="M {cx - eye_offset} {eye_y + eye_r + 6} Q {cx} {eye_y + eye_r + 2} {cx + eye_offset} {eye_y + eye_r + 6}" stroke="white" stroke-width="2" fill="none"/>'
    else:
        left_eye = f'<ellipse cx="{cx - eye_offset}" cy="{eye_y}" rx="{eye_r}" ry="{max(3, eye_r - 1)}" fill="white"/><circle cx="{cx - eye_offset}" cy="{eye_y}" r="{eye_r // 2}" fill="#1e0a3c"/>'
        right_eye = f'<ellipse cx="{cx + eye_offset}" cy="{eye_y}" rx="{eye_r}" ry="{max(3, eye_r - 1)}" fill="white"/><circle cx="{cx + eye_offset}" cy="{eye_y}" r="{eye_r // 2}" fill="#1e0a3c"/>'
        mouth = f'<path d="M {cx - eye_offset} {eye_y + eye_r + 4} Q {cx} {eye_y + eye_r + 10} {cx + eye_offset} {eye_y + eye_r + 4}" stroke="white" stroke-width="2" fill="none"/>'

    # Tentacles / tail — more for higher stages
    tentacles = ""
    if stage >= 2:
        tentacles += f'<path d="M {cx - r + 5} {cy + r - 5} Q {cx - r - 8} {cy + r + 15} {cx - r + 2} {cy + r + 25}" stroke="{color}" stroke-width="3" fill="none" opacity="0.7"/>'
        tentacles += f'<path d="M {cx + r - 5} {cy + r - 5} Q {cx + r + 8} {cy + r + 15} {cx + r - 2} {cy + r + 25}" stroke="{color}" stroke-width="3" fill="none" opacity="0.7"/>'
    if stage >= 3:
        tentacles += f'<path d="M {cx} {cy + r} Q {cx - 15} {cy + r + 20} {cx - 5} {cy + r + 32}" stroke="{color}" stroke-width="3" fill="none" opacity="0.6"/>'
        tentacles += f'<path d="M {cx} {cy + r} Q {cx + 15} {cy + r + 20} {cx + 5} {cy + r + 32}" stroke="{color}" stroke-width="3" fill="none" opacity="0.6"/>'
    if stage >= 4:
        tentacles += f'<path d="M {cx - r // 2} {cy + r - 8} Q {cx - r - 12} {cy + r + 10} {cx - r - 5} {cy + r + 28}" stroke="{glow}" stroke-width="2" fill="none" opacity="0.5"/>'
        tentacles += f'<path d="M {cx + r // 2} {cy + r - 8} Q {cx + r + 12} {cy + r + 10} {cx + r + 5} {cy + r + 28}" stroke="{glow}" stroke-width="2" fill="none" opacity="0.5"/>'

    # Crown for stage 5
    crown = ""
    if stage == 5:
        crown = f'''<polygon points="{cx - 18},{cy - r - 2} {cx - 12},{cy - r - 18} {cx},{cy - r - 8} {cx + 12},{cy - r - 18} {cx + 18},{cy - r - 2}" fill="#fbbf24" stroke="#f59e0b" stroke-width="1.5"/>'''

    # Hat cosmetic
    hat = ""
    if hat_slug == "hat_witch":
        hat = f'''
        <polygon points="{cx},{cy - r - 32} {cx - 20},{cy - r - 2} {cx + 20},{cy - r - 2}" fill="#1e0a3c" stroke="#7c3aed" stroke-width="1.5"/>
        <ellipse cx="{cx}" cy="{cy - r - 2}" rx="24" ry="6" fill="#2d1b69" stroke="#7c3aed" stroke-width="1.5"/>
        <rect x="{cx - 3}" y="{cy - r - 28}" width="6" height="8" fill="#7c3aed" opacity="0.6"/>
        '''
    elif hat_slug == "hat_crown":
        hat = f'''<polygon points="{cx - 20},{cy - r - 2} {cx - 12},{cy - r - 22} {cx},{cy - r - 10} {cx + 12},{cy - r - 22} {cx + 20},{cy - r - 2}" fill="#fbbf24" stroke="#f59e0b" stroke-width="2"/>
        <circle cx="{cx - 12}" cy="{cy - r - 22}" r="3" fill="#f87171"/>
        <circle cx="{cx}" cy="{cy - r - 10}" r="3" fill="#34d399"/>
        <circle cx="{cx + 12}" cy="{cy - r - 22}" r="3" fill="#60a5fa"/>'''

    # Glow aura for stage >= 3
    aura = ""
    if stage >= 3:
        aura_r = r + 12
        aura = f'<circle cx="{cx}" cy="{cy}" r="{aura_r}" fill="{glow}" opacity="0.15"/>'

    # Particle sparks for stage >= 4
    sparks = ""
    if stage >= 4:
        sparks = f'''
        <circle cx="{cx - r - 5}" cy="{cy - r + 10}" r="3" fill="{glow}" opacity="0.6">
            <animate attributeName="opacity" values="0.6;0.1;0.6" dur="2s" repeatCount="indefinite"/>
        </circle>
        <circle cx="{cx + r + 8}" cy="{cy - r + 20}" r="2" fill="{glow}" opacity="0.5">
            <animate attributeName="opacity" values="0.5;0.1;0.5" dur="1.5s" repeatCount="indefinite"/>
        </circle>
        <circle cx="{cx}" cy="{cy - r - 15}" r="2.5" fill="{glow}" opacity="0.7">
            <animate attributeName="opacity" values="0.7;0.2;0.7" dur="2.5s" repeatCount="indefinite"/>
        </circle>
        '''

    float_anim = f'''
        <animateTransform attributeName="transform" type="translate"
            values="0,0; 0,-6; 0,0" dur="3s" repeatCount="indefinite"
            additive="sum"/>'''

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 130"
     width="120" height="130" role="img" aria-label="Créature niveau {stage}">
  <defs>
    <radialGradient id="cg{stage}" cx="40%" cy="35%">
      <stop offset="0%" stop-color="{glow}"/>
      <stop offset="100%" stop-color="{color}"/>
    </radialGradient>
  </defs>
  {aura}
  {sparks}
  <g class="creature-body">
    {tentacles}
    <ellipse cx="{cx}" cy="{cy + r // 3}" rx="{r}" ry="{r // 2}" fill="{color}" opacity="0.3"/>
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#cg{stage})"/>
    {left_eye}
    {right_eye}
    {mouth}
    {crown}
    {hat}
    {float_anim}
  </g>
</svg>'''

    return svg
