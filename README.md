# PGE Dystrybucja Monitor

![Logo](custom_components/pge_monitor/brand/logo.png)

Nieoficjalna integracja Home Assistant. [English documentation](README.en.md).

## Instalacja
1. W HACS dodaj niestandardowe repozytorium `https://github.com/Szarku/PGE-Dystrybucja-Monitor` (Integracja).
2. Pobierz, uruchom ponownie HA i dodaj PGE Dystrybucja Monitor w Ustawienia → Urządzenia i usługi.
3. Wybierz miejscowość, ulicę (lub całą miejscowość), nazwę i interwał 5–120 min (domyślnie 15). Powtórz dla innych adresów.

## Funkcje i ograniczenia
22 encje na adres przy włączonym kalendarzu: 16 sensorów, 4 binary sensory, kalendarz i przycisk. Rekonfiguracja przez menu wpisu zachowuje identyfikatory encji; historia jest oddzielona według adresu. Opcje pozwalają zmienić interwał i zakres monitorowania. Historia archiwalna jest przechowywana do 90 dni (czyszczenie przy obsłudze danego adresu). Kalendarz wymaga poprawnych obu dat. API nie mierzy napięcia; brak zgłoszeń nie gwarantuje zasilania. Brak filtrowania numeru budynku. Błąd pobrania nie oznacza braku awarii. Diagnostyka API jest liczona od uruchomienia.

### Znaczenie sensorów od v0.2.0

- `planned`, `planned_count` i `planned_list` obejmują trwające oraz przyszłe planowane zgłoszenia, których zgłoszony termin zakończenia jeszcze nie upłynął (lub nie został podany).
- `next_start` i `hours` dotyczą wyłącznie przyszłego wyłączenia. `next_end` i `planned_duration` dotyczą najwcześniej rozpoczętego trwającego planowanego wyłączenia, a przy jego braku najbliższego przyszłego. Przy jednoczesnym trwającym i przyszłym wyłączeniu te pary sensorów mogą zatem opisywać różne zgłoszenia. Czas trwania oznacza całkowity czas zgłoszenia, nie czas pozostały.
- `restoration` i `restoration_hours` obejmują wszystkie trwające zgłoszenia awarii i planowanych przerw; przy nakładaniu się zdarzeń przyjmują najpóźniejszy zgłoszony koniec. Jeśli którekolwiek trwające zgłoszenie nie ma daty końca, wynik jest nieznany. Nie jest to pomiar ani gwarancja przywrócenia zasilania.
- Status ma priorytet `failure` → `planned_active` → `planned` → `clear`. Sensory binarne awarii i planowanego wyłączenia mogą jednocześnie mieć stan ON. Granice przedziałów: początek włącznie, koniec wyłącznie. Brak daty początku jest traktowany jak już rozpoczęte zgłoszenie, zgodnie z dotychczasową logiką.

Aktualizacja z v0.1.9 nie zmienia kluczy encji, identyfikatorów urządzeń, kluczy ani formatu magazynu historii. Zmienia się znaczenie wymienionych sześciu encji; sprawdź ewentualne automatyzacje korzystające z nich.

### Zmiany w v0.2.1

- Obliczenia i porównania czasu korzystają z UTC; daty w atrybutach zachowują przesunięcie strefy czasowej. Przy niejednoznacznej jesiennej godzinie bez przesunięcia przyjmowana jest pierwsza z dwóch godzin (jak wcześniej). Nieistniejąca lokalna godzina podczas wiosennej zmiany czasu jest błędem danych, a nie podstawą usuwania historii.
- Dodanie lub rekonfiguracja adresu sprawdza również kompletność odpowiedzi API zgłoszeń. Pusta poprawna odpowiedź jest akceptowana. Niespójna paginacja lub błędne rekordy przerywają aktualizację i nie powodują oznaczania dotychczasowych zgłoszeń jako usuniętych. Jeśli API nie podaje metadanych, kompletność krótkiej strony nie jest możliwa do niezależnego potwierdzenia.
- Identyfikator zastępczy zgłoszenia bez ID/UUID pozostaje zgodny z v0.2.0 (SHA-256 treści rekordu). Zmiana treści zgłoszenia bez identyfikatora może nadal zostać potraktowana jako nowe zgłoszenie.
- Jeden minutowy zegar na adres aktualizuje tylko encje zależne od czasu. Encje diagnostyczne są aktualizowane po pobraniu, a podczas kolejnych błędów koordynatora również przez wspólny zegar. Nie powstają dodatkowe zapytania do PGE.
- Historia jest zapisywana natychmiast przy zmianie treści, obecności, zaobserwowanego stanu aktywnego lub retencji. Jeśli zmienia się wyłącznie `last_seen`, zapis jest wykonywany przy udanym pobraniu nie wcześniej niż po godzinie od utrwalonej wartości. W pamięci `last_seen` pozostaje aktualny; po restarcie może odpowiadać ostatniemu zapisowi okresowemu. Format i klucze magazynu pozostają bez zmian.
- Uszkodzone rekordy historii są pomijane z ostrzeżeniem, poprawne pozostają w użyciu. `history_invalid_records` pokazuje liczbę odrzuconych rekordów przy wczytaniu (dla nieprawidłowego całego magazynu wartość 1). Pominięte rekordy mogą zostać nadpisane przy następnym udanym zapisie; wykonaj kopię zapasową przed aktualizacją, szczególnie gdy podejrzewasz uszkodzenie magazynu.

## Aktualizacja danych i opcje

Pierwsze pobranie odbywa się przy uruchomieniu wpisu; później koordynator pobiera dane według interwału (5–120 min, domyślnie 15). Przycisk odświeżania pozwala zażądać ręcznej aktualizacji. Wybrane błędy transportowe są ponawiane maksymalnie trzy razy łącznie, a wspólny limit równoległych zapytań wynosi 2. Zegar encji nie wywołuje API. Monitorowanie awarii i planowanych zgłoszeń oraz kalendarz można przełączać w opcjach niezależnie dla każdego adresu; zmiana opcji nie oznacza odwołania zgłoszenia PGE.

## Usuwanie i rozwiązywanie problemów

- W Ustawienia → Urządzenia i usługi wybierz konkretny wpis PGE Dystrybucja Monitor i usuń go. Usunięcie wpisu usuwa jego encje oraz magazyny historii przypisanych adresów; nie jest to czyszczenie bazy Recorder HA. Aby usunąć całe rozszerzenie, usuń wszystkie wpisy, a następnie integrację z HACS.
- W razie problemu sprawdź stan API, ostatnie udane pobranie oraz Ustawienia → System → Logi. W menu wpisu pobierz diagnostykę. Przed publicznym udostępnieniem sprawdź również dane systemowe dodawane przez HA i usuń informacje prywatne. Nie czyść historii w celu naprawienia niedostępności API.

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
Menu wpisu integracji → Pobierz diagnostykę. Testy: `python -m pip install aiohttp`, `python -m unittest discover -s tests -v`. GitHub Actions uruchamia testy, Hassfest i HACS. Macierz GitHub Actions obejmuje Python 3.13 i 3.14. Testy obejmują również symulowany koordynator, błędy API, zdarzenia i odtworzenie historii z symulowanego magazynu. Lokalnie v0.2.1 przeszło 109 testów na Python 3.13.5. Testy Config Flow i koordynatora są symulacjami, nie pełnymi testami HA. Walidacja v0.2.1 w GitHub Actions, Python 3.14, rzeczywistym HA i z aktualną odpowiedzią PGE pozostaje do wykonania. [Audyt Quality Scale](QUALITY_SCALE_AUDIT.md).

Diagnostyka zachowuje `history_count` (wszystkie zapisane rekordy). `history_counts.present` oznacza rekordy nadal obecne w ostatnim udanym pobraniu, nie wyłącznie aktywne przerwy; `removed` — rekordy usunięte z API, `archived` — ich podzbiór kwalifikujący się do archiwum kalendarza przed zastosowaniem filtrów konfiguracji, `removed_not_archived` — pozostałe usunięte rekordy. `history_last_saved` to czas ostatniego udanego zapisu historii od uruchomienia danego wpisu (UTC w środowisku HA), lub null, jeśli nie było zapisu. Nie zmieniamy formatu danych na dysku, dlatego ten znacznik nie jest przywracany po restarcie (`history_last_saved_scope: since_entry_setup`). Lokalne logo wymaga HA 2026.3+; widoczność w HACS zależy od wersji. Minimalna wersja w hacs.json to 2025.6, niepotwierdzona testem kompatybilności.

## Źródło danych

Integracja pobiera dane bezpośrednio z interfejsów wykorzystywanych przez serwis [PGE Dystrybucja](https://pgedystrybucja.pl/wylaczenia):

- API lokalizacji: `https://falcon.gkpge.pl/public`
- API zgłoszeń: `https://power-outage.gkpge.pl/api/power-outage`

Projekt społecznościowy, niezależny od PGE Dystrybucja S.A. Ikona projektu nie jest oficjalnym znakiem PGE. Informacje o pochodzeniu wiedzy technicznej: [ACKNOWLEDGMENTS.md](ACKNOWLEDGMENTS.md).


## Informacja prawna

PGE Dystrybucja Monitor jest niezależnym, nieoficjalnym projektem open source przeznaczonym dla Home Assistant.

Projekt nie jest powiązany, sponsorowany, autoryzowany ani wspierany przez PGE Dystrybucja S.A.

Nazwa PGE Dystrybucja jest wykorzystywana wyłącznie w celu identyfikacji źródła danych.

Integracja korzysta z publicznie dostępnych informacji o awariach i planowanych wyłączeniach energii elektrycznej. Prawa do danych źródłowych oraz znaków towarowych pozostają przy ich uprawnionych właścicielach.

Integracja nie zastępuje oficjalnych komunikatów PGE Dystrybucja S.A. i nie gwarantuje kompletności ani aktualności udostępnianych informacji.

