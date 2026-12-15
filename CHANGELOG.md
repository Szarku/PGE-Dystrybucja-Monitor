# Changelog

## 0.2.1
- Use UTC for elapsed-time arithmetic, ordering and event comparisons; preserve report offsets and existing history IDs. Handle DST transitions and reject nonexistent local times.
- Validate pagination totals, page metadata, repeated/overlapping pages and malformed report records; do not reconcile history on incomplete fetches.
- Validate the outage API before saving or reconfiguring addresses; keep failed form input and reject duplicates before fetching.
- Validate v1 history records on load; retain valid records, log invalid counts and expose `history_invalid_records` in diagnostics.
- Save material history changes immediately and checkpoint unchanged reports no sooner than hourly; retain fresh `last_seen` in memory.
- Use a shared minute timer per address; update time-dependent entities and preserve diagnostics during consecutive errors.
- Share description cleanup and preserve raw report text. Retain the existing fallback content hash for reports with no ID/UUID.
- Add 58 regression tests (109 total); include an unofficial Quality Scale self-assessment without claiming a tier.
- Existing entity IDs, device IDs, settings, event fields, and v1 storage keys/schema are unchanged. Local Python 3.13.5 tests passed; remote CI, actual HA and live PGE verification remain pending.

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
