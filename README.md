# PGE Dystrybucja Monitor

Nieoficjalna integracja Home Assistant — wersja testowa 0.1.0. Odczytuje zgłoszenia PGE, nie mierzy faktycznej obecności napięcia.

## Publikacja na GitHub
1. Utwórz publiczne repozytorium `pge-monitor` na https://github.com/new.
2. Rozpakuj ZIP. Prześlij zawartość katalogu (nie sam ZIP) do głównego katalogu repozytorium, zachowując strukturę `custom_components/pge_monitor/`. Najłatwiej użyć GitHub Desktop lub przesłać foldery przez przeglądarkę.
3. Opcjonalnie utwórz release z tagiem `v0.1.0`.
4. W HACS wybierz Niestandardowe repozytoria, wpisz `https://github.com/TWOJ_LOGIN/pge-monitor`, typ Integracja. W HA 2026.11+ użyj Marketplace, jeśli zastąpił HACS.
5. Pobierz integrację, uruchom ponownie HA, przejdź do Ustawienia → Urządzenia i usługi → Dodaj integrację → PGE Dystrybucja Monitor.
6. Wyszukaj miejscowość, wybierz właściwy powiat, wyszukaj ulicę i wybierz ją. Nadaj lokalizacji nazwę. Powtórz dla kolejnych ulic.

## Funkcje
8 sensorów, 3 binary sensory, kalendarz tylko do odczytu i przycisk odświeżania na lokalizację. Domyślne odpytywanie co 15 minut, zakres 5–120 minut. Opcje dostępne po konfiguracji. Brak ręcznego YAML. Wydarzenia kalendarza odzwierciedlają bieżącą odpowiedź PGE; odwołane i usunięte znikają, zmiany dat są automatyczne. Brak archiwum. Awarie bez obu dat nie pojawiają się w kalendarzu. Nieznana data końca pozostaje nieznana. Błąd API powoduje niedostępność encji zamiast fałszywego komunikatu o braku awarii.

## Automatyzacje
Przykład w `examples.yaml`: powiadomienie 24 h, 1 h i 15 min przed początkiem planowanej przerwy, według kalendarza. Wstaw faktyczne ID kalendarza oraz usługę powiadomień. Do automatyzacji magazynu energii użyj własnych encji i bezpiecznych limitów producenta; nie ma uniwersalnej usługi ładowania. Przewidywane przywrócenie zasilania można monitorować przez sensor timestamp. Powiadomienia nie są automatycznie instalowane.

## Ograniczenia i testy
Wybór miasta i ulicy oparty na kodach TERYT, bez filtrowania numeru budynku. Dane mogą dotyczyć tylko części ulicy — sprawdź opis w atrybucie `outages` sensora statusu. API może zmienić format lub odmówić połączenia. Nie wykonano testu na rzeczywistym Home Assistant ani na żywym API. Docelowy minimalny HA 2025.6 (niezweryfikowany). W przypadku błędu sprawdź dziennik HA. Testy parsera: `python -m unittest discover -s tests` (wymaga aiohttp).

## Źródło informacji o API
https://github.com/gregopl/PGE-Dystrybucja-Outages — projekt gregopl, MIT; wykorzystano informacje o endpointach, parametrach i formacie odpowiedzi. Integracja nie jest oficjalnym produktem PGE.
