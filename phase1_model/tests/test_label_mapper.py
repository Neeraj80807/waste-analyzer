#!/usr/bin/env python3
"""
Unit tests for the label mapper module.
Run: python -m pytest tests/ -v
  or: python tests/test_label_mapper.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from utils.label_mapper import (
    map_label, map_class_index, get_class_name, get_color,
    CLASS_NAMES, CLASS_COLORS_HEX
)


def test_taco_mappings():
    assert map_label("plastic_bottle", "taco") == 1,  "plastic_bottle → plastic"
    assert map_label("food",           "taco") == 0,  "food → organic"
    assert map_label("glass",          "taco") == 3,  "glass → glass"
    assert map_label("metal",          "taco") == 2,  "metal → metal"
    assert map_label("paper",          "taco") == 4,  "paper → paper"
    assert map_label("battery",        "taco") == 5,  "battery → hazardous"
    assert map_label("trash",          "taco") == 6,  "trash → general"
    assert map_label("cigarette",      "taco") == 5,  "cigarette → hazardous"
    print("[PASS] TACO mappings")


def test_trashbox_mappings():
    assert map_label("glass",     "trashbox") == 3, "glass"
    assert map_label("plastic",   "trashbox") == 1, "plastic"
    assert map_label("metal",     "trashbox") == 2, "metal"
    assert map_label("e-waste",   "trashbox") == 5, "e-waste → hazardous"
    assert map_label("cardboard", "trashbox") == 4, "cardboard → paper"
    assert map_label("paper",     "trashbox") == 4, "paper"
    assert map_label("medical",   "trashbox") == 5, "medical → hazardous"
    print("[PASS] TrashBox mappings")


def test_realwaste_mappings():
    assert map_label("food_organics", "realwaste") == 0, "food organics → organic"
    assert map_label("vegetation",    "realwaste") == 0, "vegetation → organic"
    assert map_label("glass",         "realwaste") == 3, "glass"
    assert map_label("metal",         "realwaste") == 2, "metal"
    assert map_label("plastic",       "realwaste") == 1, "plastic"
    assert map_label("cardboard",     "realwaste") == 4, "cardboard → paper"
    assert map_label("textile",       "realwaste") == 6, "textile → general"
    assert map_label("misc_trash",    "realwaste") == 6, "misc trash → general"
    print("[PASS] RealWaste mappings")


def test_detectwaste_mappings():
    assert map_label("aluminium_can",  "detectwaste") == 2, "aluminium can → metal"
    assert map_label("glass_bottle",   "detectwaste") == 3, "glass bottle → glass"
    assert map_label("plastic_bag",    "detectwaste") == 1, "plastic bag → plastic"
    assert map_label("beverage_carton","detectwaste") == 4, "beverage carton → paper"
    assert map_label("coffee_cup",     "detectwaste") == 1, "coffee cup → plastic"
    assert map_label("polystyrene",    "detectwaste") == 1, "polystyrene → plastic"
    print("[PASS] DetectWaste mappings")


def test_unknown_label_fallback():
    # Unknown labels should map to general (6)
    result = map_label("totally_unknown_stuff", "taco")
    assert result == 6, f"Unknown label should map to general (6), got {result}"
    print("[PASS] Unknown label fallback to general")


def test_case_insensitivity():
    assert map_label("PLASTIC",       "taco") == 1, "UPPER case"
    assert map_label("Plastic",       "taco") == 1, "Title case"
    assert map_label("  glass  ",     "trashbox") == 3, "Whitespace"
    assert map_label("Food Organics", "realwaste") == 0, "Space-separated"
    print("[PASS] Case insensitivity and whitespace handling")


def test_class_index_mapping():
    # TrashBox: [glass, plastic, metal, e-waste, cardboard, paper, medical]
    class_names = ["glass", "plastic", "metal", "e-waste", "cardboard", "paper", "medical"]
    assert map_class_index(0, "trashbox", class_names) == 3, "index 0 (glass) → 3"
    assert map_class_index(1, "trashbox", class_names) == 1, "index 1 (plastic) → 1"
    assert map_class_index(3, "trashbox", class_names) == 5, "index 3 (e-waste) → 5"
    assert map_class_index(99, "trashbox", class_names) == 6, "out of bounds → general"
    print("[PASS] Class index mapping")


def test_get_class_name():
    assert get_class_name(0) == "organic"
    assert get_class_name(1) == "plastic"
    assert get_class_name(2) == "metal"
    assert get_class_name(3) == "glass"
    assert get_class_name(4) == "paper"
    assert get_class_name(5) == "hazardous"
    assert get_class_name(6) == "general"
    assert get_class_name(99) == "general"  # out of range → general
    print("[PASS] get_class_name")


def test_get_color():
    assert get_color(0) == "4CAF50",  "organic → green"
    assert get_color(1) == "FFC107",  "plastic → yellow"
    assert get_color(2) == "9E9E9E",  "metal → gray"
    assert get_color(3) == "00BCD4",  "glass → teal"
    assert get_color(4) == "2196F3",  "paper → blue"
    assert get_color(5) == "F44336",  "hazardous → red"
    assert get_color(6) == "212121",  "general → black"
    print("[PASS] get_color")


def test_class_names_completeness():
    assert len(CLASS_NAMES) == 7, f"Expected 7 classes, got {len(CLASS_NAMES)}"
    assert len(CLASS_COLORS_HEX) == 7, f"Expected 7 colors, got {len(CLASS_COLORS_HEX)}"
    for name in CLASS_NAMES:
        assert name in CLASS_COLORS_HEX, f"Missing color for class: {name}"
    print("[PASS] Class names and colors completeness")


def main():
    tests = [
        test_taco_mappings,
        test_trashbox_mappings,
        test_realwaste_mappings,
        test_detectwaste_mappings,
        test_unknown_label_fallback,
        test_case_insensitivity,
        test_class_index_mapping,
        test_get_class_name,
        test_get_color,
        test_class_names_completeness,
    ]

    print("=" * 50)
    print("  Label Mapper Unit Tests")
    print("=" * 50)

    passed = 0
    failed = 0
    for test_fn in tests:
        try:
            test_fn()
            passed += 1
        except AssertionError as e:
            print(f"[FAIL] {test_fn.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"[ERROR] {test_fn.__name__}: {e}")
            failed += 1

    print(f"\n  {passed}/{len(tests)} tests passed")
    if failed:
        print(f"  {failed} test(s) FAILED")
        sys.exit(1)
    else:
        print("  All tests passed!")


if __name__ == "__main__":
    main()
