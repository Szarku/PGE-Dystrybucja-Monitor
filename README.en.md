# PGE Dystrybucja Monitor

Unofficial Home Assistant integration. [Polski](README.md).

## Installation
Add `https://github.com/Szarku/PGE-Dystrybucja-Monitor` as a custom HACS integration repository, install, restart HA and add the integration in Settings → Devices & services. Select a town and street (or whole town), name and polling interval (5–120 minutes, default 15). Repeat for additional addresses.

## Features and limits
22 entities per address with calendar enabled: 16 sensors, 4 binary sensors, calendar and refresh button. Reconfiguration retains entity identifiers and separates address histories. Archive retention is 90 days, pruned when an address is processed. Calendar entries require valid start and end dates. Reports are not measurements of actual power supply; no house-number filtering. API failures are not evidence of no outages. API health metrics reset on restart.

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
Download diagnostics via the integration entry menu. Run `python -m pip install aiohttp` and `python -m unittest discover -s tests -v`. GitHub Actions runs tests, Hassfest and HACS checks. Remote validation and live archive tests are pending. Local branding requires HA 2026.3+; HACS display depends on version. The declared minimum HA 2025.6 has not been compatibility-tested.

API reference: https://github.com/gregopl/PGE-Dystrybucja-Outages (MIT). Independent project; project artwork is not the official PGE logo.
