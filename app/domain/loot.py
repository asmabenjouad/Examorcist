"""Loot catalogue and seeding helpers."""

from __future__ import annotations

from app.models import LootItem

CATALOGUE: list[dict] = [
    {
        "slug": "hat_witch",
        "name_fr": "Witch Hat",
        "description_fr": "A pointy, mysterious hat for your creature.",
        "cost_souls": 50,
        "category": "cosmetic",
    },
    {
        "slug": "hat_crown",
        "name_fr": "Shadow Crown",
        "description_fr": "For examorcists who have reached the summit.",
        "cost_souls": 120,
        "category": "cosmetic",
    },
    {
        "slug": "theme_crimson",
        "name_fr": "Crimson Theme",
        "description_fr": "Tints the interface in blood red.",
        "cost_souls": 80,
        "category": "theme",
    },
    {
        "slug": "pause_15",
        "name_fr": "Well-Earned Break — 15 min",
        "description_fr": "You've earned a real 15-minute break. Enjoy it.",
        "cost_souls": 30,
        "category": "reward",
    },
]


def get_catalogue() -> list[LootItem]:
    return [LootItem(**item) for item in CATALOGUE]
