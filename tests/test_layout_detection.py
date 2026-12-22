"""Test detection of the layout without starting the driver or opening devices.

Run: python -m unittest discover -s tests -p 'test_layout_detection.py' -v
"""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import layout_detection
from layout_detection import detect_layout, read_touchpad_ids

UNKNOWN = (None, None)


class DetectLayoutTests(unittest.TestCase):
    def detect(self, product_name, touchpad_ids=UNKNOWN):
        return detect_layout(str(ROOT), product_name, touchpad_ids)

    def test_by_laptop_model(self):
        self.assertEqual(self.detect("ASUS EXPERTBOOK B7402FEA_B7402FEA"), "b7402")

    def test_unusable_table_value_is_skipped(self):
        # B1400CEAE is listed also with value B1400CEAE which is not a layout
        self.assertEqual(self.detect("ASUS EXPERTBOOK B1400CEAE_B1400CEAE"), "up5401ea")

    def test_laptop_without_numberpad(self):
        self.assertIsNone(self.detect("ASUS TUF Gaming F15 FX506HM_FX506HM", ("04F3", "3230")))

    def test_by_touchpad(self):
        self.assertEqual(self.detect("Unknown laptop", ("04F3", "3157")), "e210ma")
        self.assertEqual(self.detect("", ("04F3", "3157")), "e210ma")

    def test_unknown_laptop_and_touchpad(self):
        self.assertIsNone(self.detect("Unknown laptop", ("FFFF", "FFFF")))
        self.assertIsNone(self.detect("", UNKNOWN))

    def test_variant_for_touchpad(self):
        self.assertEqual(self.detect("Zenbook UP5401EA_UP5401EA", ("04F3", "3145")), "up5401ea-3145")
        self.assertEqual(self.detect("Zenbook UP5401EA_UP5401EA", ("04F3", "31B9")), "up5401ea")

    def test_event_count_is_compared_as_number(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            (base / "layouts").mkdir()
            for layout in ("few", "many"):
                (base / "layouts" / f"{layout}.py").touch()
            (base / layout_detection.LAPTOP_TABLE).touch()
            (base / layout_detection.TOUCHPAD_TABLE).write_text(
                "Vendor ID,Product ID,Driver,Base layout,Laptop,Event count\n"
                "04F3,0001,ASUE,few,Laptop A_A,9\n"
                "04F3,0001,ASUE,many,Laptop A_A,15\n"
                "04F3,0001,ASUE,,Laptop A_A,99\n")
            self.assertEqual(detect_layout(directory, "Laptop A_A", UNKNOWN), "many")

    def test_columns_are_read_by_position(self):
        # the same as install_layout_auto_suggestion.sh, the header names have changed over time
        for header in ("Vendor ID,Product ID,Driver,Base layout,Laptop,Event count",
                       "Vendor ID,Product ID,ACPI ID,Layout,Laptop,Event count"):
            with self.subTest(header=header), tempfile.TemporaryDirectory() as directory:
                base = Path(directory)
                (base / "layouts").mkdir()
                for layout in ("by_laptop", "by_touchpad"):
                    (base / "layouts" / f"{layout}.py").touch()
                (base / layout_detection.LAPTOP_TABLE).touch()
                (base / layout_detection.TOUCHPAD_TABLE).write_text(
                    header + "\n"
                    "04F3,0001,ASUE1410:00,by_laptop,Laptop A_A,2\n"
                    "04F3,0002,ASUE1410:00,by_touchpad,Laptop B_B,3\n")
                self.assertEqual(detect_layout(directory, "Laptop A_A", UNKNOWN), "by_laptop")
                self.assertEqual(detect_layout(directory, "Laptop C_C", ("04F3", "0002")), "by_touchpad")


class ReadTouchpadIdsTests(unittest.TestCase):
    def read(self, *names):
        with tempfile.NamedTemporaryFile("w") as f:
            f.write("".join(f'N: Name="{name}"\n' for name in names))
            f.flush()
            with patch.object(layout_detection, "sleep"):
                return read_touchpad_ids(f.name)

    def test_touchpad(self):
        self.assertEqual(self.read("ASUE1410:00 04F3:3230 Mouse",
                                   "ASUE1410:00 04F3:3230 Touchpad"), ("04F3", "3230"))

    def test_touchscreen_is_skipped(self):
        self.assertEqual(self.read("ELAN9009:00 04F3:2C23 Touchpad",
                                   "ELAN1406:00 04F3:3101 Touchpad"), ("04F3", "3101"))

    def test_no_touchpad(self):
        self.assertEqual(self.read("AT Translated Set 2 keyboard"), UNKNOWN)


if __name__ == "__main__":
    unittest.main()
