# Changelog

## 0.1.1

Fixes for Tuya SIG Mesh lights (CID 0x07D0), tested on Maytoni track lamps:

- Storage: Home Assistant 2026.11 moved Store cache invalidation to its instance I/O backend; creating a network failed with `AttributeError: '_StrictStore' object has no attribute '_manager'` (#4).
- On/off: a Tuya light keeps reporting its stored Lightness while off; on/off now comes only from Generic OnOff Status, so an off light no longer flaps to `on` (#7).
- Colour temperature and brightness together: Tuya ignores the combined Light CTL Set; Lightness Set and CTL Temperature Set are now sent separately.
- Colour temperature scale: Tuya reports the spec's CTL range 800-20000 raw, mapped linearly onto its physical 2700-6500 K (800 = warmest, 20000 = coldest). Home Assistant now shows and clamps physical kelvin and converts on the wire.

## 0.1.0

First release.

- Lights (on/off, brightness, colour temperature, transitions) and plugs over Bluetooth SIG Mesh, through one proxy connection per network.
- Create a network, import from nRF Mesh, or move from Tuya BLE Mesh without re-pairing.
- Add factory-reset devices from Bluetooth discovery or Add device. Manage device: change type, run setup again, reset and remove.
- Signal strength, connected-via and last-seen sensors; identify and reconnect buttons; repairs; diagnostics without keys.
- Tested on Home Assistant 2026.5 and 2026.10, with no deprecated calls.
