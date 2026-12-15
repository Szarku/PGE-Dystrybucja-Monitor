# v0.1.5 — zmiany zgłoszeń PGE
Aktualizacja przyrostowa z v0.1.4. Prześlij custom_components i tests do głównego katalogu repozytorium, utwórz tag v0.1.5 i zaktualizuj przez HACS. Zrestartuj HA. Nie usuwaj istniejących adresów.

## Zdarzenia
W Narzędzia deweloperskie > Zdarzenia nasłuchuj `pge_monitor_outage`. Zdarzenia są generowane po udanym odczycie i zapisaniu historii. Pole `change`: `new`, `rescheduled`, `updated`, `withdrawn` (przyszły plan zniknął), `removed` (inne zgłoszenie zniknęło), `reappeared`. Dane: uid, kind, entry_id, address (nazwa konfiguracji), previous, current, observed_at. Pierwsze udane odpytywanie po uruchomieniu lub przeładowaniu ustanawia punkt odniesienia bez emisji zdarzeń; zmiany podczas przerwy działania HA nie są odtwarzane. Brak zmian nie powoduje zdarzeń. Zniknięcie zgłoszenia nie potwierdza odwołania ani przywrócenia zasilania. Zdarzenia są per adres. Nie są gwarantowaną kolejką dostaw.

## Kalendarz
Opis zawiera numer zgłoszenia i orientacyjny czas trwania. Puste pole lokalizacji zastępujemy monitorowanym adresem. Usuwamy powtarzające się przecinki w opisie kalendarza i atrybucie areas; surowe opisy w outages pozostają. Porównanie opisów ignoruje kolejność prostych list ulic i miejscowości; odrębne UID pozostają odrębnymi zgłoszeniami.

## Testy
Oczekiwane 72 encje dla czterech lokalizacji. Sprawdź calendar.get_events, dziennik HA i brak zdarzeń przy odświeżaniu niezmienionych danych. Po rzeczywistej zmianie zgłoszenia sprawdź payload. Test historii po restarcie pozostaje do wykonania. Nie ma nowych encji ani automatyzacji. Testy jednostkowe: python -m unittest discover -s tests -v (w pełnym repozytorium).
