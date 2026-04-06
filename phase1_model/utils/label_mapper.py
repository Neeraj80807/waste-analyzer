"""
Waste Analyzer AI — Label Mapper
Maps heterogeneous dataset class labels → 7 unified waste classes.

Unified classes (matching waste.yaml):
  0: organic    — food, vegetables, garden waste
  1: plastic    — bottles, bags, packaging, films
  2: metal      — cans, tins, foil, scrap metal
  3: glass      — bottles, jars, broken glass
  4: paper      — cardboard, newspaper, cartons
  5: hazardous  — batteries, chemicals, paint, medical waste
  6: general    — non-recyclable / unknown / mixed
"""

from typing import Optional

# ─── TACO label map ──────────────────────────────────────────────────────────
# TACO has 60 fine-grained categories and 28 super-categories.
# We map by super-category name where possible.
TACO_SUPERCATEGORY_MAP: dict[str, int] = {
    # Organic / food
    "food":                     0,
    "food_waste":               0,
    "organic":                  0,
    # Plastic
    "plastic":                  1,
    "plastic_bag":              1,
    "plastic_bottle":           1,
    "plastic_film":             1,
    "plastic_container":        1,
    "disposable_food_container":1,
    "straw":                    1,
    "cup":                      1,
    "lid":                      1,
    "six_pack_rings":           1,
    # Metal
    "metal":                    2,
    "aluminium":                2,
    "can":                      2,
    "tin":                      2,
    "foil":                     2,
    "scrap_metal":              2,
    # Glass
    "glass":                    3,
    "glass_bottle":             3,
    # Paper
    "paper":                    4,
    "cardboard":                4,
    "carton":                   4,
    "newspaper":                4,
    "magazine":                 4,
    "paper_bag":                4,
    # Hazardous
    "battery":                  5,
    "chemical":                 5,
    "medical":                  5,
    "hazardous":                5,
    "syringe":                  5,
    "cigarette":                5,  # toxic waste
    # General / unknown
    "trash":                    6,
    "garbage":                  6,
    "general":                  6,
    "other":                    6,
    "mixed":                    6,
    "debris":                   6,
    "textile":                  6,
    "rubber":                   6,
    "rope":                     6,
    "toy":                      6,
    "shoe":                     6,
    "unknown":                  6,
}

# ─── TrashBox label map ──────────────────────────────────────────────────────
# TrashBox classes: glass, plastic, metal, e-waste, cardboard, paper, medical
TRASHBOX_MAP: dict[str, int] = {
    "glass":      3,
    "plastic":    1,
    "metal":      2,
    "e-waste":    5,    # electronic waste → hazardous (batteries, circuits)
    "ewaste":     5,
    "e_waste":    5,
    "cardboard":  4,
    "paper":      4,
    "medical":    5,
}

# ─── RealWaste label map ─────────────────────────────────────────────────────
# RealWaste classes: cardboard, food_organics, glass, metal,
#                    misc_trash, paper, plastic, textile, vegetation
REALWASTE_MAP: dict[str, int] = {
    "cardboard":     4,
    "food_organics": 0,
    "foodorganics":  0,
    "food organics": 0,
    "glass":         3,
    "metal":         2,
    "misc_trash":    6,
    "misctrash":     6,
    "misc trash":    6,
    "paper":         4,
    "plastic":       1,
    "textile":       6,    # fabric/clothing → general recycling
    "vegetation":    0,    # plant matter → organic
}

# ─── DetectWaste label map ───────────────────────────────────────────────────
# DetectWaste uses a unified TACO-like taxonomy — uses TACO_SUPERCATEGORY_MAP
# plus these additional mappings
DETECTWASTE_MAP: dict[str, int] = {
    **TACO_SUPERCATEGORY_MAP,
    "bottle":            1,    # assume plastic unless specified
    "glass_bottle":      3,
    "aluminium_can":     2,
    "steel_can":         2,
    "beverage_carton":   4,
    "milk_carton":       4,
    "coffee_cup":        1,    # usually plastic-lined
    "takeaway_container":1,
    "polystyrene":       1,
    "packaging":         1,
    "wrapper":           1,
    "sachet":            1,
}

# Master lookup combining all dataset maps
ALL_MAPS = {
    "taco":        TACO_SUPERCATEGORY_MAP,
    "trashbox":    TRASHBOX_MAP,
    "realwaste":   REALWASTE_MAP,
    "detectwaste": DETECTWASTE_MAP,
}

CLASS_NAMES = ["organic", "plastic", "metal", "glass", "paper", "hazardous", "general"]
CLASS_COLORS_HEX = {
    "organic":   "4CAF50",
    "plastic":   "FFC107",
    "metal":     "9E9E9E",
    "glass":     "00BCD4",
    "paper":     "2196F3",
    "hazardous": "F44336",
    "general":   "212121",
}


def map_label(original_label: str, dataset: str) -> Optional[int]:
    """
    Map an original dataset label to a unified class index (0-6).

    Args:
        original_label: The class name from the original dataset.
        dataset: One of 'taco', 'trashbox', 'realwaste', 'detectwaste'.

    Returns:
        Unified class index (0-6), or None if no mapping found.
    """
    label_lower = original_label.lower().strip().replace(" ", "_")
    mapping = ALL_MAPS.get(dataset, {})

    # Direct lookup
    if label_lower in mapping:
        return mapping[label_lower]

    # Partial match — find first key that contains the label or vice versa
    for key, cls_idx in mapping.items():
        if key in label_lower or label_lower in key:
            return cls_idx

    # Fallback to general (6) rather than dropping the sample
    return 6


def map_class_index(original_idx: int, dataset: str,
                    original_class_names: list[str]) -> Optional[int]:
    """
    Map an original numeric class index to unified class index.

    Args:
        original_idx: The class index in the original dataset.
        dataset: Dataset name.
        original_class_names: List of class names from the original dataset.

    Returns:
        Unified class index (0-6).
    """
    if original_idx >= len(original_class_names):
        return 6  # fallback to general
    label = original_class_names[original_idx]
    return map_label(label, dataset)


def get_class_name(unified_idx: int) -> str:
    """Return the class name for a unified class index."""
    if 0 <= unified_idx < len(CLASS_NAMES):
        return CLASS_NAMES[unified_idx]
    return "general"


def get_color(unified_idx: int) -> str:
    """Return the hex color for a unified class index (no # prefix)."""
    name = get_class_name(unified_idx)
    return CLASS_COLORS_HEX.get(name, "212121")


def print_mapping_summary(dataset: str):
    """Print a human-readable summary of the label mapping for a dataset."""
    mapping = ALL_MAPS.get(dataset)
    if not mapping:
        print(f"No mapping found for dataset: {dataset}")
        return

    print(f"\nLabel mapping for '{dataset}':")
    print(f"  {'Original Label':<35} -> {'Unified Class'}")
    print(f"  {'-'*50}")
    for orig, idx in sorted(mapping.items(), key=lambda x: x[1]):
        print(f"  {orig:<35} -> {idx}: {CLASS_NAMES[idx]}")


if __name__ == "__main__":
    # Smoke test
    print("=== Label Mapper Smoke Test ===")
    tests = [
        ("plastic_bottle", "taco",        1),
        ("glass",          "trashbox",    3),
        ("food_organics",  "realwaste",   0),
        ("aluminium_can",  "detectwaste", 2),
        ("e-waste",        "trashbox",    5),
        ("vegetation",     "realwaste",   0),
        ("unknown_stuff",  "taco",        6),  # fallback to general
    ]
    passed = 0
    for label, ds, expected in tests:
        result = map_label(label, ds)
        status = "PASS" if result == expected else "FAIL"
        print(f"  [{status}] map_label('{label}', '{ds}') = {result} "
              f"(expected {expected}: {CLASS_NAMES[expected]})")
        if result == expected:
            passed += 1
    print(f"\n{passed}/{len(tests)} tests passed")

    for ds in ALL_MAPS:
        print_mapping_summary(ds)
