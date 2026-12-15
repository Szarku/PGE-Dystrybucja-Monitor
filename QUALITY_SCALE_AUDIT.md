# Audyt Quality Scale — v0.2.1

Stan: samoocena projektu niestandardowego, 15.12.2026. Nie jest to certyfikat Home Assistant ani deklaracja poziomu w manifeście. Ocena dotyczy odtworzonego kodu i testów lokalnych, a nie formalnej weryfikacji HA Core.

Źródła kryteriów: [lista reguł](https://contributors.home-assistant.io/core/quality-scale/rules/) oraz [format quality_scale.yaml](https://contributors.home-assistant.io/core/quality-scale/quality-scale-file/). Szczegóły znajdują się w `custom_components/pge_monitor/quality_scale.yaml`.

| Poziom | done | exempt (samoocena) | todo | Razem |
|---|---:|---:|---:|---:|
| Bronze | 12 | 3 | 5 | 20 |
| Silver | 5 | 2 | 3 | 10 |
| Gold | 9 | 5 | 7 | 21 |
| Platinum | 2 | 0 | 1 | 3 |

## Najważniejsze dalsze kroki

1. Pełne testy Config Flow i cyklu życia encji z rzeczywistym Home Assistant; pomiar pokrycia kodu.
2. Weryfikacja reguł Bronze: limity API, branding, dokumentacja wyzwalaczy, wzorzec blokowania duplikatów.
3. Uruchomienie Hassfest i HACS w GitHub Actions oraz Python 3.14; weryfikacja minimalnej wersji HA.
4. Zgodność Silver: równoległość platform, pokrycie testami, formalne kryteria właściciela integracji.
5. Gold/Platinum: klasy encji, tłumaczenia wyjątków, ikony, Repairs, typowanie i dokumentacja. Nie zmieniamy domyślnej dostępności istniejących encji w tym wydaniu.

Statusy `done` i `exempt` w YAML są wstępną samooceną — nie wynikiem zewnętrznego audytu. Nie ustawiono pola `quality_scale` w manifeście.
