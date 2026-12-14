from types import SimpleNamespace

from django.test import SimpleTestCase
from django.utils import translation

from capcomposer.capeditor.blocks import hazard_type_choices
from capcomposer.capeditor.constants import SEVERITY_MAPPING


def _luminance(hex_color):
    hex_color = hex_color.lstrip("#")

    def channel(value):
        value = value / 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(int(hex_color[i:i + 2], 16)) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(color_a, color_b):
    lighter, darker = sorted((_luminance(color_a), _luminance(color_b)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


class SeverityColorContrastTest(SimpleTestCase):
    """Severity text colours must stay readable (WCAG 2.1 AA, 4.5:1 for normal text)."""

    def test_text_color_is_readable_on_severity_background_and_white(self):
        for name, severity in SEVERITY_MAPPING.items():
            with self.subTest(severity=name):
                self.assertGreaterEqual(contrast_ratio(severity["text_color"], severity["background_color"]), 4.5)
                self.assertGreaterEqual(contrast_ratio(severity["text_color"], "#ffffff"), 4.5)

    def test_white_is_readable_on_text_color(self):
        # the "Alert" badge in the top banner is white text on text_color
        for name, severity in SEVERITY_MAPPING.items():
            with self.subTest(severity=name):
                self.assertGreaterEqual(contrast_ratio("#ffffff", severity["text_color"]), 4.5)

    def test_on_color_text_is_readable_on_severity_color(self):
        for name, severity in SEVERITY_MAPPING.items():
            with self.subTest(severity=name):
                self.assertGreaterEqual(contrast_ratio(severity["on_color_text"], severity["color"]), 4.5)


def _hazard(event, in_wmo_list):
    return SimpleNamespace(event=event, is_in_wmo_event_types_list=in_wmo_list)


class HazardTypeChoicesTest(SimpleTestCase):
    """The Event dropdown must not mix languages (wmo-raf/cap-composer#238)."""
    
    hazards = [
        _hazard("Brume sèche", False),
        _hazard("Flood", True),
        _hazard("Heat wave", True),
        _hazard("Orages", False),
    ]
    
    def test_wmo_hazard_labels_follow_the_active_language(self):
        with translation.override("fr"):
            choices = hazard_type_choices(self.hazards)
        
        self.assertEqual(choices, [
            ("Brume sèche", "Brume sèche"),
            ("Flood", "Inondation"),
            ("Heat wave", "Canicule"),
            ("Orages", "Orages"),
        ])
    
    def test_values_stay_as_stored_event_names(self):
        # icons, event codes, filters and statistics match on the stored name
        with translation.override("fr"):
            values = [value for value, _ in hazard_type_choices(self.hazards)]
        
        self.assertEqual(values, ["Brume sèche", "Flood", "Heat wave", "Orages"])
    
    def test_english_labels_are_unchanged(self):
        with translation.override("en"):
            choices = hazard_type_choices(self.hazards)
        
        self.assertEqual([label for _, label in choices], ["Brume sèche", "Flood", "Heat wave", "Orages"])