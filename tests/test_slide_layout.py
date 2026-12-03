import unittest

from slide_editor import (
    format_slide_positions, normalize_slide_positions, parse_slide_positions,
    serialize_presentation,
)


class SlideLayoutModelTests(unittest.TestCase):
    def test_normalizes_only_finite_boxes_inside_slide(self):
        result = normalize_slide_positions({
            "title": (0.1, 0.1, 0.5, 0.2),
            "outside": (0.8, 0.8, 0.3, 0.3),
            "negative": (-0.1, 0, 0.2, 0.2),
            "zero": (0, 0, 0, 0.2),
            "nan": (0, 0, float("nan"), 0.2),
        })
        self.assertEqual(set(result), {"title"})

    def test_layout_metadata_round_trip(self):
        source = "[SLIDE: bullets]\n# Заголовок\n[LAYOUT: title=0.1,0.1,0.8,0.2; body=0.1,0.4,0.7,0.5]\n- Текст"
        positions = parse_slide_positions(source)
        self.assertEqual(set(positions), {"title", "body"})
        formatted = format_slide_positions(positions)
        self.assertIn("title=0.1000,0.1000,0.8000,0.2000", formatted)
        markup = serialize_presentation([{
            "type": "bullets", "title": "Заголовок", "subtitle": "",
            "bullets": [(0, "Текст")], "images": [], "chart": None,
            "table": None, "notes": "Заметка", "positions": positions,
        }])
        self.assertIn("[LAYOUT:", markup)
        self.assertIn("[NOTES: Заметка]", markup)

    def test_unknown_position_keys_survive_model_serialization(self):
        positions = {"title": (0.1, 0.1, 0.5, 0.2), "custom_shape": (0.2, 0.2, 0.2, 0.2)}
        markup = serialize_presentation([{
            "type": "bullets", "title": "A", "bullets": [], "images": [],
            "chart": None, "table": None, "notes": "", "positions": positions,
        }])
        parsed = parse_slide_positions(markup)
        self.assertEqual(set(parsed), set(positions))


if __name__ == "__main__":
    unittest.main()
