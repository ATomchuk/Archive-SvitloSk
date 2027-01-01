# Документація Archive-SvitloSk

> Статус: v1.4 затверджено 01.01.2027 (ліцензії, аудит, P1-1–P1-4/P1-6, тести/CI/dry-run; контракт даних 1.0). Нормативний контракт — [`SPECIFICATION.md`](../SPECIFICATION.md); синтаксис — [`schemas/`](../schemas); приклади — [`examples/`](../examples); ліцензії — [`LICENSE`](../LICENSE) / [`LICENSE-DATA`](../LICENSE-DATA).

## З чого почати

| Роль | Порядок читання |
|---|---|
| Власник / рев’юер | [README](../README.md) → [Специфікація](../SPECIFICATION.md) → [Рішення](adr/README.md) |
| Перед реалізацією | [Критичний аудит документації](09-critical-review.md) → [Специфікація](../SPECIFICATION.md) |
| Розробник архіву | [Специфікація](../SPECIFICATION.md) → [Контракт даних](02-data-contract.md) → [Метрики](03-metrics.md) → [Збір та експлуатація](04-ingestion-and-operations.md) → [Якість](06-quality-and-acceptance.md) |
| Розробник PWA | [Специфікація](../SPECIFICATION.md) §8 → [PWA-інтеграція](05-pwa-integration.md) → [Приклади](../examples/README.md) |
| Черговий / експлуатація | [Збір та експлуатація](04-ingestion-and-operations.md) → [Статус](../SPECIFICATION.md) §7 → розділ 5.1 про `status/nightly.json` |
| Реліз / GitHub | [Готовність до створення репозиторію](07-github-readiness.md) → [repository-metadata](../.github/repository-metadata.json) |

## Первинний набір документів

| № | Документ | Що містить |
|---|---|---|
| — | [SPECIFICATION.md](../SPECIFICATION.md) | Нормативна специфікація v1.4: вимоги AR-01–AR-54, контракт, час, формули, життєвий цикл, PWA, версіонування, ліцензії |
| 00 | [ТЗ](00-TZ-Archive-SvitloSk.md) | Затверджене технічне завдання, історія рішень Q1–Q8 і S1 |
| 01 | [Обсяг і глосарій](01-scope-and-glossary.md) | Межі v1.0, контекст, ролі, словник термінів, «шари» |
| 02 | [Контракт даних](02-data-contract.md) | Словник усіх полів, статуси, канонічні інтервали, антипатерни |
| 03 | [Метрики](03-metrics.md) | Формули, `round1`, розрахунковий приклад, узгодженість, що метрики **не** означають |
| 04 | [Збір та експлуатація](04-ingestion-and-operations.md) | Джерело, мапа статусів, розклад, backfill, `draft`→`final`, runbook, Git/Pages |
| 05 | [PWA-інтеграція](05-pwa-integration.md) | Завантаження, кеш, годинна шкала, об’єднання підчерг, стани UI, доступність |
| 06 | [Якість і приймання](06-quality-and-acceptance.md) | Gate-перевірки, тестові сценарії T-01–T-25, матриця трасування, Definition of Done |
| 07 | [Готовність GitHub](07-github-readiness.md) | Історичний pre-creation звіт: дослідження зв’язку з GitHub, описи/topics, settings, план, GO/NO-GO, rollback |
| 08 | [Акт створення GitHub](08-github-launch-report.md) | Фактично створений репозиторій, гілки, коміти, Pages, перевірки, залишкові кроки |
| 09 | [Критичний аудит](09-critical-review.md) | Аудит перед кодом: P0/P1/P2, план закриття, що вже виправлено |
| 10 | [Dry-run на реальних даних](10-real-parser-dry-run.md) | Грудень 2026: 31 доба, 28 covered, 3 missing; перевірка T-24, контракт парсера 1.5 |
| 11 | [Перша публікація даних](11-first-publication.md) | Workflow 53153120887, `data/index.json` + `2026-12.json`, SHA, Pages, перевірки |
| 12 | [ADR](adr/README.md) | 10 архітектурних рішень із контекстом і наслідками (включно з ліцензіями, P1-1–P1-3, errata) |
| — | [CHANGELOG.md](../CHANGELOG.md) | Історія змін контракту, документації, схеми |

## Машинні артефакти

- [`archive-month-1.0.schema.json`](../schemas/archive-month-1.0.schema.json) — місячний файл, Draft 2020-12.
- [`index-1.0.schema.json`](../schemas/index-1.0.schema.json) — `data/index.json`.
- [`2026-11.synthetic.json`](../examples/2026-11.synthetic.json) — повний `final`-місяць (синтетика).
- [`2026-12.draft.synthetic.json`](../examples/2026-12.draft.synthetic.json) — `draft` із `missing`-днем і неповними тижнями (синтетика).
- [`index.synthetic.json`](../examples/index.synthetic.json) — приклад індексу з SHA-256 (синтетика).
- [`.github/repository-metadata.json`](../.github/repository-metadata.json) — metadata для створення репозиторію.
- [`scripts/github/`](../scripts/github/Test-ArchiveRepoReadiness.ps1) — preflight і скрипт створення.
- [`src/archive_svitlosk/`](../src/archive_svitlosk/__init__.py) — еталонне ядро: інтервали, мапінг джерела, метрики, збірка, семантичний валідатор.
- [`tests/`](../tests/test_examples.py) — 39 contract-тестів; [`scripts/contracts/dry_run_real_month.py`](../scripts/contracts/dry_run_real_month.py) — read-only dry-run.
- [`.github/workflows/nightly.yml`](../.github/workflows/nightly.yml) — nightly/errata; [`src/archive_svitlosk/pipeline.py`](../src/archive_svitlosk/pipeline.py) — lifecycle, index, status.

## Джерела істини

1. **Синтаксис** — JSON Schema у `schemas/` (Draft 2020-12).
2. **Семантика й вимоги** — [`SPECIFICATION.md`](../SPECIFICATION.md); у разі суперечності з прозою перевага для v1.0 у схеми, а вимога виправляється наступною редакцією.
3. **Мотиви** — ADR; **історія вимог** — ТЗ; **процедури** — документи 01–06.
4. **Реальні дані** — лише гілка `data`; приклади в `examples/` — синтетичні й не є даними про відключення.

## Що відкрито

Усі рішення Q1–Q9 і S1 закриті; P1-1–P1-4 і P1-6 закриті. P1-5: автоматичний docs-check додано, консолідація ТЗ/SPEC — P2. Наступний етап — реалізація щоденного конвеєра й публікації `data/index.json`.
