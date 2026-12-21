"""Test reading NumLock from the keyboard LED in sysfs without opening devices.

Run: python -m unittest discover -s tests -p 'test_numlock_led.py' -v
"""
import ast
from pathlib import Path
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "numberpad.py"
FUNCTIONS = {node.name: node for node in ast.parse(SOURCE.read_text()).body
             if isinstance(node, ast.FunctionDef)}


def driver(keyboard_numlock_led):
    ns = dict(keyboard=None, keyboard_numlock_led=keyboard_numlock_led,
              last_system_numlock=None)
    exec(compile(ast.Module([FUNCTIONS["get_system_numlock"]], type_ignores=[]),
                 str(SOURCE), "exec"), ns)
    return ns


class NumlockLedTests(unittest.TestCase):
    def test_unreadable_keyboard_reports_numlock_from_its_led(self):
        with tempfile.TemporaryDirectory() as directory:
            led = Path(directory) / "brightness"
            led.write_text("1\n")
            ns = driver(str(led))
            self.assertEqual(ns["get_system_numlock"](), (True, True))
            self.assertEqual(ns["get_system_numlock"](), (True, False))
            led.write_text("0\n")
            self.assertEqual(ns["get_system_numlock"](), (False, True))

    def test_numlock_is_unknown_without_keyboard_and_led(self):
        ns = driver(None)
        self.assertEqual(ns["get_system_numlock"](), (None, True))


if __name__ == "__main__":
    unittest.main()
