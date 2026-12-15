# Changelog

## 0.2.0
- Fix ongoing scheduled outages: scheduled flag and count now agree with the list; end and full duration include ongoing outages.
- Estimate restoration for both failures and ongoing scheduled outages, including overlapping reports and unknown end times.
- Unify classification for status and details; retain future-only start/countdown behavior.
- Add history diagnostic counts and last successful history write since entry setup, without changing the existing storage format.
- Add status, transition, overlap, missing-date and simulated coordinator regression tests.
- Run CI on Python 3.13 and 3.14; retain Hassfest/HACS checks and corrected manifest ordering/category.
- Preserve entity IDs, device IDs, configuration, history format and 22 entities per calendar-enabled location. Review automations using the changed sensor semantics.
- Live HA archive, API failure/recovery and automatic HACS update detection remain release verification items.

## 0.1.9
- Local project branding for HA 2026.3+.
- Polish and English documentation, entity and event reference.
- GitHub Actions tests, HACS and Hassfest validation.
- Avoid duplicate PGE device name prefixes without changing unique IDs.

## Earlier releases
- 0.1.8: address reconfiguration and history namespaces.
- 0.1.7: network resilience and concurrency limits.
- 0.1.6: API health and diagnostics.
- 0.1.5: change detection and calendar details.
- 0.1.4: persistent history.
- 0.1.3: affected area descriptions.
- 0.1.2: additional sensors.
- 0.1.1: names and icons.
- 0.1.0: initial integration.
