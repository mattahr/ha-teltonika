# Teltonika Vehicle Tracker

Home Assistant integration for vehicles tracked by a Teltonika FMC003. It reads
the HTTP API of the Teltonika receiver app (the app that the tracker sends its
AVL data to) and creates one device per vehicle:

- `device_tracker` with position, satellites, altitude and heading
- `binary_sensor` for ignition, movement and GNSS fix
- `sensor` for speed, rpm, coolant, fuel level, odometer, trip, DTCs, signal,
  mobile operator, tracker battery, VIN, sleep mode, last refuel and a
  `refuel_total` counter (feed it to a Utility Meter for fuel per month)

Updates arrive within a second of the vehicle reporting; a slow poll is the
safety net.

## Installation

HACS → ⋮ → *Custom repositories* → add `https://github.com/mattahr/ha-teltonika`
as *Integration* → Download → restart Home Assistant.

Manual: copy `custom_components/teltonika/` into your `config/custom_components/`
and restart.

## Configuration

Settings → Devices & services → Add integration → *Teltonika Vehicle Tracker*.
Enter the app's URL (`http://<host>:8080`) and the API token shown on the app's
web page under *Home Assistant* (leave it empty if the app runs with
`TELTONIKA_API_AUTH=off`). Choose *Curated set* for the most useful entities or
*All*; the choice can be changed later under *Options*, and hidden entities can
be enabled from the device page.

This repository is a read-only mirror of the integration; it is synced from the
receiver app's repository, where development happens.
