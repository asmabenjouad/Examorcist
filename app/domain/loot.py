"""Loot catalogue and seeding helpers."""

from __future__ import annotations

from app.models import LootItem

CATALOGUE: list[dict] = [
    {
        "slug": "hat_witch",
        "name_fr": "Chapeau de sorcière",
        "description_fr": "Un chapeau pointu et mystérieux pour votre créature.",
        "cost_souls": 50,
        "category": "cosmetic",
    },
    {
        "slug": "hat_crown",
        "name_fr": "Couronne des ombres",
        "description_fr": "Pour les examorcistes qui ont atteint le sommet.",
        "cost_souls": 120,
        "category": "cosmetic",
    },
    {
        "slug": "theme_crimson",
        "name_fr": "Thème Cramoisi",
        "description_fr": "Teinte l'interface d'un rouge sang.",
        "cost_souls": 80,
        "category": "theme",
    },
    {
        "slug": "pause_15",
        "name_fr": "Pause méritée — 15 min",
        "description_fr": "Vous avez le droit à une vraie pause de 15 minutes. Profitez-en.",
        "cost_souls": 30,
        "category": "reward",
    },
]


def get_catalogue() -> list[LootItem]:
    return [LootItem(**item) for item in CATALOGUE]
