"""Test the order of ways how is a value sent to the touchpad without opening devices.

Run: python -m unittest discover -s tests -p 'test_i2c_fallback.py' -v
"""
import ast
from pathlib import Path
import subprocess
import unittest
from unittest.mock import MagicMock, Mock

SOURCE = Path(__file__).resolve().parents[1] / "numberpad.py"
FUNCTIONS = {node.name: node for node in ast.parse(SOURCE.read_text()).body
             if isinstance(node, ast.FunctionDef)}

COMMAND = bytes([0x05, 0x00, 0x3d, 0x03, 0x06, 0x00, 0x07, 0x00, 0x0d, 0x14, 0x03, 0x01, 0xad])


def driver(hidraw_path=None, run=None, open_=None):
    ns = dict(hidraw_path=hidraw_path, device_id="1", device_addr=0x15, log=Mock(), fcntl=Mock(),
              subprocess=Mock(run=run or Mock(), CalledProcessError=subprocess.CalledProcessError),
              open=open_ or MagicMock())
    for name in ("send_value_to_touchpad_via_hidraw", "send_value_to_touchpad_via_i2c",
                 "send_value_to_touchpad"):
        exec(compile(ast.Module([FUNCTIONS[name]], type_ignores=[]), str(SOURCE), "exec"), ns)
    return ns


class SendValueToTouchpadTests(unittest.TestCase):
    def test_hidraw_is_preferred(self):
        ns = driver(hidraw_path="/dev/hidraw0")
        self.assertTrue(ns["send_value_to_touchpad"]("0x01"))
        ns["subprocess"].run.assert_not_called()

    def test_i2ctransfer_is_used_without_hidraw(self):
        ns = driver()
        self.assertTrue(ns["send_value_to_touchpad"]("0x01"))
        ns["subprocess"].run.assert_called_once()
        ns["open"].assert_not_called()

    def test_raw_write_when_i2ctransfer_is_missing_or_fails(self):
        for error in (FileNotFoundError(), subprocess.CalledProcessError(1, "i2ctransfer", stderr=b"x")):
            with self.subTest(error=error):
                ns = driver(run=Mock(side_effect=error))
                self.assertTrue(ns["send_value_to_touchpad"]("0x01"))
                ns["open"].assert_called_once_with("/dev/i2c-1", "rb+", buffering=0)
                device = ns["open"].return_value.__enter__.return_value
                ns["fcntl"].ioctl.assert_called_once_with(device, 0x0706, 0x15)
                device.write.assert_called_once_with(COMMAND)

    def test_everything_fails(self):
        ns = driver(run=Mock(side_effect=FileNotFoundError()), open_=Mock(side_effect=PermissionError()))
        self.assertFalse(ns["send_value_to_touchpad"]("0x01"))


if __name__ == "__main__":
    unittest.main()
