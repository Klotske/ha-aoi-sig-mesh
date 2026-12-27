"""Vendor behaviour flags, keyed by (CID, PID). A CID-only entry (PID None) is a wildcard."""

from __future__ import annotations

import enum


class Quirk(enum.Flag):
    NONE = 0
    OFF_VIA_ONOFF = enum.auto()  # turn off with Generic OnOff OFF instead of Lightness 0
    ON_BEFORE_SET = enum.auto()  # a Lightness/CTL Set while off is ignored: send OnOff ON first
    IGNORE_VENDOR_OPCODES = enum.auto()  # drop vendor messages (Tuya time requests) quietly
    NO_CTL_SET = enum.auto()  # Light CTL Set is ignored: send Lightness and Temperature apart
    SCALED_KELVIN = enum.auto()  # CTL temperature is raw 800-20000, mapped onto 2700-6500 K


CID_TUYA = 0x07D0

QUIRKS: dict[tuple[int, int | None], Quirk] = {
    (CID_TUYA, None): (
        Quirk.OFF_VIA_ONOFF
        | Quirk.ON_BEFORE_SET
        | Quirk.IGNORE_VENDOR_OPCODES
        | Quirk.NO_CTL_SET
        | Quirk.SCALED_KELVIN
    ),
}

VENDOR_OPCODE_MIN = 0xC00000


def quirks_for(cid: int | None, pid: int | None) -> Quirk:
    """Flags for a node: an exact (CID, PID) entry wins over the CID wildcard."""
    if cid is None:
        return Quirk.NONE
    if pid is not None and (cid, pid) in QUIRKS:
        return QUIRKS[(cid, pid)]
    return QUIRKS.get((cid, None), Quirk.NONE)


def is_vendor_opcode(opcode: int) -> bool:
    """3-byte opcodes belong to vendor models."""
    return opcode >= VENDOR_OPCODE_MIN


# Tuya SIG Mesh firmware maps the spec's CTL temperature range 800-20000 linearly onto its
# physical CCT range 2700-6500 K: 800 is the warmest and 20000 the coldest setting, and the
# midpoint (10400) is only about 4600 K. Calibrated by eye on Maytoni track lamps.
RAW_KELVIN_MIN = 800
RAW_KELVIN_MAX = 20000
CCT_KELVIN_MIN = 2700
CCT_KELVIN_MAX = 6500


def raw_to_kelvin(raw: int, quirks: Quirk) -> int:
    """A CTL temperature value from the node, as physical kelvin for Home Assistant."""
    if Quirk.SCALED_KELVIN not in quirks:
        return raw
    raw = max(RAW_KELVIN_MIN, min(RAW_KELVIN_MAX, raw))
    span = RAW_KELVIN_MAX - RAW_KELVIN_MIN
    return round(CCT_KELVIN_MIN + (raw - RAW_KELVIN_MIN) * (CCT_KELVIN_MAX - CCT_KELVIN_MIN) / span)


def kelvin_to_raw(kelvin: int, quirks: Quirk) -> int:
    """A physical kelvin value from Home Assistant, as the CTL temperature the node takes."""
    if Quirk.SCALED_KELVIN not in quirks:
        return kelvin
    kelvin = max(CCT_KELVIN_MIN, min(CCT_KELVIN_MAX, kelvin))
    span = CCT_KELVIN_MAX - CCT_KELVIN_MIN
    return round(
        RAW_KELVIN_MIN + (kelvin - CCT_KELVIN_MIN) * (RAW_KELVIN_MAX - RAW_KELVIN_MIN) / span
    )


def kelvin_range(kelvin_min: int, kelvin_max: int, quirks: Quirk) -> tuple[int, int]:
    """The physical kelvin range Home Assistant shows and clamps commands to.

    A Tuya node's stored range is raw 800-20000 when read from the node, but a user-set or
    imported range is already physical (2700-6500): keep the latter, map the former.
    """
    if Quirk.SCALED_KELVIN in quirks:
        if CCT_KELVIN_MIN <= kelvin_min < kelvin_max <= CCT_KELVIN_MAX:
            return kelvin_min, kelvin_max
        return CCT_KELVIN_MIN, CCT_KELVIN_MAX
    return kelvin_min, kelvin_max
