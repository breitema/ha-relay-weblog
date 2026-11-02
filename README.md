# Relay WebLog 250 – Home Assistant (experimental)

**Version 0.1.0 / prototype.** HACS-compatible repository structure; not yet tested on a live Home Assistant instance. This release supports the **SBC ALE3D5FM10C3A00** meter register layout observed on a WebLog 250. Other M-Bus meter types are **not yet supported**; the array indexes can differ.

## Install

1. Copy `custom_components/relay_weblog` into `/config/custom_components/` on Home Assistant OS, or publish this folder structure to GitHub and add its repository URL in HACS → Custom repositories → Integration.
2. Restart Home Assistant.
3. Settings → Devices & services → Add integration → **Relay WebLog 250**.
4. Enter the URL (e.g. `http://192.168.140.26`), WebLog password and polling interval (default 60 seconds).
5. Select one or more meters from the list returned by the WebLog. Existing installations can change their selection under Settings → Devices & services → Relay WebLog 250 → Configure.

The integration currently uses the WebLog's Admin password; use only on a trusted LAN. Password is stored in Home Assistant's configuration entry storage, not in `configuration.yaml`. No cloud or external telemetry is used. Avoid exposing the WebLog HTTP interface to the internet.

## Sensors

For each selected meter, the integration exposes total imported energy, instantaneous total power, and voltage/current/power for phases L1–L3. The first energy and power registers are used; reverse-direction registers have not been validated. The meter list is retrieved from `/api/v1/domain/meterlist`; meter readings are polled every 60 seconds (configurable) through `/api/v1/domain/meterlist/read_values?meter_uid=<uid>` using HMAC-SHA512 with a session token. Query parameters are **not** part of the HMAC message.

## Limitations / next steps

- The meter register layout is currently fixed to the tested ALE3D5FM10C3A00 layout. Do not use for other meters until the parser is extended.
- The WebLog may perform a physical M-Bus read for each request. Verify the effect of polling before reducing the interval.
- The total energy reading is exposed as `total_increasing`; verify it does not reset or roll over unexpectedly.
- No live-device automated tests or HACS catalog approval have been performed.
- The host should have correct time (NTP); WebLog rejects signatures with excessive clock skew.
- The device's HTTP API is not encrypted; prefer a segregated trusted network.

## Publishing

Replace `OWNER` in `manifest.json` URLs with your GitHub username or organization, create a public repository, tag a release, and add it as a custom HACS repository. Official HACS inclusion is a separate review process.
