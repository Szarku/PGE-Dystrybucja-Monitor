# PGE Dystrybucja Monitor

Unofficial Home Assistant integration. [Polski](README.md).

## Installation
Add `https://github.com/Szarku/PGE-Dystrybucja-Monitor` as a custom HACS integration repository, install, restart HA and add the integration in Settings → Devices & services. Select a town and street (or whole town), name and polling interval (5–120 minutes, default 15). Repeat for additional addresses.

## Features and limits
22 entities per address with calendar enabled: 16 sensors, 4 binary sensors, calendar and refresh button. Reconfiguration retains entity identifiers and separates address histories. Archive retention is 90 days, pruned when an address is processed. Calendar entries require valid start and end dates. Reports are not measurements of actual power supply; no house-number filtering. API failures are not evidence of no outages. API health metrics reset on restart.

### Sensor semantics since v0.2.0

- `planned`, `planned_count` and `planned_list` include ongoing and upcoming scheduled reports whose reported end has not passed (or is unspecified).
- `next_start` and `hours` refer only to future scheduled outages. `next_end` and `planned_duration` refer to the earliest-started ongoing scheduled outage, or the next future outage if none is ongoing. These pairs can therefore refer to different reports when ongoing and upcoming outages coexist. Duration means the full reported duration, not remaining time.
- `restoration` and `restoration_hours` cover both ongoing failures and ongoing scheduled outages, using the latest reported end across concurrent reports. If any ongoing report has no end, the result is unknown. This is not a measurement or guarantee of restoration.
- Status priority is `failure` → `planned_active` → `planned` → `clear`. Both failure and scheduled binary sensors may be ON concurrently. Start is inclusive, end exclusive. An unspecified start is treated as already started, consistent with prior behavior.

Upgrading from v0.1.9 preserves entity keys, device identifiers, storage keys and history format. The six affected entity semantics change; review any automations that depend on them.

### Changes in v0.2.1

- Absolute-time calculations and comparisons use UTC while report attributes retain their original offsets. A naive ambiguous autumn time uses its first occurrence, as before. A nonexistent spring local time is rejected rather than being used to remove reports from history.
- Creating or reconfiguring an address validates the outage endpoint as well as the address lookup. A valid empty response is accepted. Inconsistent pagination or invalid records fail the update without treating old reports as withdrawn. A short page with no pagination metadata cannot be independently verified for completeness.
- Reports without an ID or UUID retain the v0.2.0 content hash (SHA-256). Content changes to such reports may still be detected as a different identity.
- One minute timer per address updates time-dependent entities. Diagnostics update on refresh and via the shared timer during repeated coordinator failures. The timer never calls the PGE API.
- Material history changes are saved immediately. A `last_seen`-only change is persisted on a successful fetch no sooner than one hour after the persisted value; memory stays current. After restart the stored timestamp may lag by the checkpoint interval. Storage format and keys are unchanged.
- Invalid history records are skipped with a warning and valid records remain usable. `history_invalid_records` counts rejected records on load (1 for an invalid root). Rejected records may be overwritten on the next successful history write. Make a backup before updating, especially if storage corruption is suspected.

## Data updates and options

The coordinator fetches at setup and on the configured schedule (5–120 minutes, default 15). The refresh button requests a manual update. Selected transport errors allow up to three total attempts, and the shared request concurrency limit is two. The local minute timer does not fetch from PGE. Planned outage monitoring, failure monitoring and calendars are independently configurable for each address; changing options does not imply a PGE report was withdrawn.

## Removal and troubleshooting

- Remove a specific config entry under Settings → Devices & services to remove its entities and stored history for the associated addresses. This does not purge HA Recorder history. To remove the entire integration, remove all entries, then uninstall it through HACS.
- Check API availability, last successful fetch and Settings → System → Logs. Download diagnostics from the config entry menu. Before sharing publicly, inspect the system metadata added by HA and redact private details. Do not clear the history merely to recover from an API outage.

## Entities
Actual HA entity IDs may differ from internal keys, particularly after upgrades.

| Typ / Type | Polski | English | Internal key |
|---|---|---|---|
| `sensor` | Status zgłoszeń PGE | PGE outage status | `status` |
| `sensor` | Liczba aktywnych awarii | Active failure count | `failure_count` |
| `sensor` | Liczba planowanych wyłączeń | Scheduled outage count | `planned_count` |
| `sensor` | Najbliższe planowane wyłączenie | Next scheduled outage | `next_start` |
| `sensor` | Planowany koniec wyłączenia | Scheduled outage end | `next_end` |
| `sensor` | Czas do planowanego wyłączenia | Time until scheduled outage | `hours` |
| `sensor` | Przewidywane przywrócenie zasilania | Estimated power restoration | `restoration` |
| `sensor` | Ostatnia aktualizacja danych PGE | Last PGE data update | `updated` |
| `sensor` | Czas trwania najbliższego wyłączenia | Next scheduled outage duration | `planned_duration` |
| `sensor` | Czas do przywrócenia zasilania | Time until power restoration | `restoration_hours` |
| `sensor` | Lista planowanych wyłączeń | Scheduled outage list | `planned_list` |
| `sensor` | Lista aktywnych awarii | Active failure list | `failure_list` |
| `sensor` | Obszary objęte przerwami | Affected areas | `affected_area` |
| `sensor` | Czas odpowiedzi API PGE | PGE API response time | `api_response_ms` |
| `sensor` | Kolejne błędy API PGE | Consecutive PGE API errors | `api_consecutive_errors` |
| `sensor` | Ostatnie udane pobranie z API PGE | Last successful PGE API fetch | `api_last_success` |
| `binary_sensor` | Aktywna awaria sieci | Active grid failure | `failure` |
| `binary_sensor` | Zaplanowane wyłączenie | Scheduled outage | `planned` |
| `binary_sensor` | Aktywna przerwa w dostawie energii | Active power outage | `outage` |
| `binary_sensor` | Dostępność API PGE | PGE API connectivity | `api_available` |
| `calendar` | Kalendarz przerw w dostawie energii | Power outage calendar | `calendar` |
| `button` | Odśwież dane PGE | Refresh PGE data | `refresh` |

## Events
`pge_monitor_outage` changes: `new`, `rescheduled`, `updated`, `withdrawn`, `removed`, `reappeared`. Fields: `change`, `uid`, `kind`, `previous`, `current`, `observed_at`, `entry_id`, `address`. Initial successful polling establishes a baseline; changes during downtime are not replayed. A removed report does not prove power restoration.

## Diagnostics and tests
Download diagnostics via the integration entry menu. Run `python -m pip install aiohttp` and `python -m unittest discover -s tests -v`. GitHub Actions runs tests, Hassfest and HACS checks. GitHub Actions uses a Python 3.13/3.14 matrix. Tests include simulated coordinator, API failures, events and history restoration from simulated storage. Live archive tests remain pending.

Diagnostics retain `history_count` (all stored records). `history_counts.present` counts reports still present in the last successful fetch, not only ongoing outages; `removed` counts reports removed from the API, `archived` counts the subset eligible for calendar archive before configuration filtering, and `removed_not_archived` counts the remaining removed reports. `history_last_saved` is the timestamp of the last successful history write since this entry was set up (UTC in HA), or null if no write occurred. To preserve the on-disk format, this timestamp is not restored after a restart (`history_last_saved_scope: since_entry_setup`). Local branding requires HA 2026.3+; HACS display depends on version. The declared minimum HA 2025.6 has not been compatibility-tested.

## Data source

The integration retrieves data directly from interfaces used by [PGE Dystrybucja](https://pgedystrybucja.pl/wylaczenia):

- Location API: `https://falcon.gkpge.pl/public`
- Outage API: `https://power-outage.gkpge.pl/api/power-outage`

Independent community project; artwork is not the official PGE logo. Technical acknowledgments: [ACKNOWLEDGMENTS.md](ACKNOWLEDGMENTS.md).

## v0.2.1 verification

109 local unit/simulation tests passed on Python 3.13.5. Config flow and coordinator tests use simulated HA interfaces; full Home Assistant, Python 3.14, GitHub Actions and live API validation are pending. See the [Quality Scale self-audit](QUALITY_SCALE_AUDIT.md).


## Legal notice

PGE Dystrybucja Monitor is an independent, unofficial open-source project designed for Home Assistant.

This project is not affiliated with, sponsored, authorized, or supported by PGE Dystrybucja S.A.

The PGE Dystrybucja name is used solely to identify the data source.

The integration uses publicly available information about power outages and scheduled power interruptions. All rights to the source data and trademarks remain with their respective owners.

This integration does not replace official announcements from PGE Dystrybucja S.A. and does not guarantee the completeness, accuracy, or timeliness of the provided information.
