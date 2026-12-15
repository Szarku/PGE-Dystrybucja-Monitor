# PGE Dystrybucja Monitor

![Logo](custom_components/pge_monitor/brand/logo.png)

Nieoficjalna integracja Home Assistant. [English documentation](README.en.md).

## Instalacja
1. W HACS dodaj niestandardowe repozytorium `https://github.com/Szarku/PGE-Dystrybucja-Monitor` (Integracja).
2. Pobierz, uruchom ponownie HA i dodaj PGE Dystrybucja Monitor w Ustawienia → Urządzenia i usługi.
3. Wybierz miejscowość, ulicę (lub całą miejscowość), nazwę i interwał 5–120 min (domyślnie 15). Powtórz dla innych adresów.

## Funkcje i ograniczenia
22 encje na adres przy włączonym kalendarzu: 16 sensorów, 4 binary sensory, kalendarz i przycisk. Rekonfiguracja przez menu wpisu zachowuje identyfikatory encji; historia jest oddzielona według adresu. Opcje pozwalają zmienić interwał i zakres monitorowania. Historia archiwalna jest przechowywana do 90 dni (czyszczenie przy obsłudze danego adresu). Kalendarz wymaga poprawnych obu dat. API nie mierzy napięcia; brak zgłoszeń nie gwarantuje zasilania. Brak filtrowania numeru budynku. Błąd pobrania nie oznacza braku awarii. Diagnostyka API jest liczona od uruchomienia.

## Encje
Nazwy identyfikatorów HA mogą różnić się od kluczy wewnętrznych, szczególnie po aktualizacji.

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

## Zdarzenia
`pge_monitor_outage`: `new`, `rescheduled`, `updated`, `withdrawn`, `removed`, `reappeared`. Pola: `change`, `uid`, `kind`, `previous`, `current`, `observed_at`, `entry_id`, `address`. Pierwszy udany odczyt ustanawia punkt odniesienia; nie odtwarza zmian podczas wyłączenia HA. Zniknięcie zgłoszenia nie potwierdza przywrócenia zasilania.

## Diagnostyka i testy
Menu wpisu integracji → Pobierz diagnostykę. Testy: `python -m pip install aiohttp`, `python -m unittest discover -s tests -v`. GitHub Actions uruchamia testy, Hassfest i HACS. Walidacja zdalna i testy archiwum pozostają do potwierdzenia. Lokalne logo wymaga HA 2026.3+; widoczność w HACS zależy od wersji. Minimalna wersja w hacs.json to 2025.6, niepotwierdzona testem kompatybilności.

## Źródła
Informacje o API: https://github.com/gregopl/PGE-Dystrybucja-Outages (MIT). Projekt niezależny od PGE; ikona projektu nie jest oficjalnym znakiem PGE.
