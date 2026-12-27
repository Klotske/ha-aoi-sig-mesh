import pytest

from mesh.quirks import (
    CID_TUYA,
    QUIRKS,
    Quirk,
    is_vendor_opcode,
    kelvin_to_raw,
    quirks_for,
    raw_to_kelvin,
)


def test_tuya_wildcard_covers_every_pid():
    for pid in (0x0280, 0x0001, None):
        flags = quirks_for(CID_TUYA, pid)
        assert Quirk.OFF_VIA_ONOFF in flags
        assert Quirk.ON_BEFORE_SET in flags
        assert Quirk.IGNORE_VENDOR_OPCODES in flags
        assert Quirk.NO_CTL_SET in flags
        assert Quirk.SCALED_KELVIN in flags


def test_unknown_vendor_and_missing_cid_follow_the_spec():
    assert quirks_for(0x0059, 0x0001) is Quirk.NONE
    assert quirks_for(None, None) is Quirk.NONE


def test_exact_pid_entry_beats_the_wildcard(monkeypatch):
    monkeypatch.setitem(QUIRKS, (CID_TUYA, 0x1234), Quirk.OFF_VIA_ONOFF)
    assert quirks_for(CID_TUYA, 0x1234) == Quirk.OFF_VIA_ONOFF
    assert Quirk.ON_BEFORE_SET in quirks_for(CID_TUYA, 0x0280)


@pytest.mark.parametrize(
    ("opcode", "vendor"), [(0x02, False), (0x8204, False), (0xC107D0, True), (0xFFFFFF, True)]
)
def test_vendor_opcodes_are_three_bytes(opcode, vendor):
    assert is_vendor_opcode(opcode) is vendor


def test_tuya_kelvin_is_scaled_linearly_between_800_and_20000():
    tuya = quirks_for(CID_TUYA, 0x0300)
    assert [raw_to_kelvin(raw, tuya) for raw in (800, 6500, 10400, 20000)] == [
        2700,
        3828,
        4600,
        6500,
    ]
    assert [kelvin_to_raw(k, tuya) for k in (2700, 4600, 6500)] == [800, 10400, 20000]
    assert kelvin_to_raw(3828, tuya) == 6499  # rounding: raw 6500 is 3828.125 K
    # Out-of-range values clamp; spec nodes pass through unchanged.
    assert raw_to_kelvin(0, tuya) == 2700
    assert kelvin_to_raw(9000, tuya) == 20000
    assert raw_to_kelvin(3500, Quirk.NONE) == 3500
    assert kelvin_to_raw(3500, Quirk.NONE) == 3500
    # A stored raw range maps to the physical range; a physical or imported one is kept.
    from mesh.quirks import kelvin_range

    assert kelvin_range(800, 20000, tuya) == (2700, 6500)
    assert kelvin_range(3000, 6000, tuya) == (3000, 6000)
    assert kelvin_range(2700, 6500, tuya) == (2700, 6500)
    assert kelvin_range(1000, 5000, Quirk.NONE) == (1000, 5000)
