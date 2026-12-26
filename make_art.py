#!/usr/bin/env python3
"""One-off: draws the per-sport header images in art/ (run locally, then commit)."""
import cards
from build import ART

for slug, (label, _, c1, c2) in ART.items():
    cards.sport_card(f"art/{slug}.jpg", label, c1, c2)
