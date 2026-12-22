"""Detect the NumberPad layout of this laptop when none is given as an argument.

Uses the same offline tables as install_layout_auto_suggestion.sh, in the same order:

1. laptop model in laptop_numberpad_layouts
2. full laptop name in laptop_touchpad_numberpad_layouts.csv
3. touchpad vendor and product ID in laptop_touchpad_numberpad_layouts.csv

There is intentionally no online lookup, the driver has to start without network.
"""
import csv
import os
import re
from time import sleep

PRODUCT_NAME_PATH = "/sys/devices/virtual/dmi/id/product_name"
INPUT_DEVICES_PATH = "/proc/bus/input/devices"

LAPTOP_TABLE = "laptop_numberpad_layouts"
TOUCHPAD_TABLE = "laptop_touchpad_numberpad_layouts.csv"
# columns of TOUCHPAD_TABLE, read by position the same as in install_layout_auto_suggestion.sh
# because the header names have changed over time
VENDOR_ID, PRODUCT_ID, LAYOUT, LAPTOP, EVENT_COUNT = 0, 1, 3, 4, 5

# the same touchpads as numberpad.py looks for (9008 and 9009 are touchscreens)
TOUCHPAD_REGEX = re.compile(
    r'Name="(?:ASUE|ELAN|ASUP|ASUF|ASCP|ASCF)(?!900[89]).* ([0-9A-F]{4}):([0-9A-F]{4}) Touchpad"')

TOUCHPAD_TRY_TIMES = 5
TOUCHPAD_TRY_SLEEP = 0.1


def read_product_name(path=PRODUCT_NAME_PATH):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def read_touchpad_ids(path=INPUT_DEVICES_PATH):
    """Return (vendor ID, product ID), e.g. ("04F3", "3230"), or (None, None)."""
    for attempt in range(TOUCHPAD_TRY_TIMES):
        # the touchpad might not be registered yet when is the driver started early
        if attempt:
            sleep(TOUCHPAD_TRY_SLEEP)
        try:
            with open(path, encoding="utf-8") as f:
                match = TOUCHPAD_REGEX.search(f.read())
        except OSError:
            match = None
        if match:
            return match.groups()
    return None, None


def find_by_model(product_name, table_path, layouts):
    """Return the layout, "none" for a laptop listed as without a supported NumberPad, or None."""
    # "ASUS EXPERTBOOK B7402FEA_B7402FEA" -> "B7402FEA"
    model = product_name.split(" ")[-1].split("_")[0]
    if not model:
        return None

    listed_as_none = False
    with open(table_path, encoding="utf-8") as f:
        for line in f:
            # "B7402FEA-L90248R=b7402"
            name, separator, layout = line.strip().partition("=")
            if not separator or name.split("-")[0] != model:
                continue
            if layout in layouts:
                return layout
            if layout == "none":
                listed_as_none = True
    return "none" if listed_as_none else None


def find_most_reported(rows, layouts):
    rows = [row for row in rows if row[LAYOUT] in layouts]
    if not rows:
        return None
    # a tie is decided by the layout name, the same as in install_layout_auto_suggestion.sh
    return max(rows, key=lambda row: (int(row[EVENT_COUNT]), row[LAYOUT]))[LAYOUT]


def detect_layout(base_dir, product_name=None, touchpad_ids=None):
    """Return name of the layout (file in layouts/ without .py) or None when is not known."""
    if product_name is None:
        product_name = read_product_name()
    if touchpad_ids is None:
        touchpad_ids = read_touchpad_ids()
    vendor_id, product_id = touchpad_ids

    layouts = {name[:-3] for name in os.listdir(os.path.join(base_dir, "layouts"))
               if name.endswith(".py")}

    layout = find_by_model(product_name, os.path.join(base_dir, LAPTOP_TABLE), layouts)
    if layout == "none":
        return None

    if layout is None:
        with open(os.path.join(base_dir, TOUCHPAD_TABLE), encoding="utf-8", newline="") as f:
            rows = [row for row in csv.reader(f) if len(row) > EVENT_COUNT][1:]
        layout = find_most_reported(
            [row for row in rows if product_name and row[LAPTOP] == product_name], layouts)
        if layout is None:
            layout = find_most_reported(
                [row for row in rows
                 if (row[VENDOR_ID], row[PRODUCT_ID]) == (vendor_id, product_id)], layouts)

    # some touchpads need a variant of the layout, e.g. up5401ea-3145
    variant = f"{layout}-{product_id}"
    return variant if variant in layouts else layout
