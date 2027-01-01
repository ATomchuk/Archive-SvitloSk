# Changelog

Формат — за принципами Keep a Changelog; версії стосуються **контракту даних і документації**. Редакції окремих місячних файлів (`revision`) ведуться в самих файлах і не є версіями модуля.

## [1.6] — 2027-01-01

### Реалізовано

- [`src/archive_svitlosk/pipeline.py`](src/archive_svitlosk/pipeline.py): production lifecycle — `draft`→`final` за 8-м числом, first-capture-wins, `missing`→`complete`, owner-only errata/reimport, `index.json`, `status/nightly.json`, scheduled-вікно 00:10–06:00, fail-closed без перезапису.
- [`.github/workflows/nightly.yml`](.github/workflows/nightly.yml): щоденний/резервний запуск + `workflow_dispatch` (nightly/errata), `contents: write`, `concurrency: archive-data`; публікація в `data`.
- **39 contract-тестів** (додано 7 lifecycle-тестів + перевірка workflow YAML); CI [#53152978000](https://github.com/ATomchuk/Archive-SvitloSk/actions/runs/53152978000) — success.

### Опубліковано

- Перший реальний архів: **`data/months/2026-12.json`** — draft, rev 1, 28 covered / 3 missing, SHA-256 `84dd3979…`, source commit `fc2b4455…`, contract `1.5`.
- `data/index.json` і `data/status/nightly.json`; GitHub Pages [#53153146676](https://github.com/ATomchuk/Archive-SvitloSk/actions/runs/53153146676) — success; `https://atomchuk.github.io/Archive-SvitloSk/data/index.json` → HTTP 200.
- Акт — [`docs/11-first-publication.md`](docs/11-first-publication.md).

### Наступне

- Зовнішній cron 00:20 Europe/Kyiv, branch protection, PWA-прототип, автоматична фіналізація 2026-12 8 січня.

## [1.5] — 2027-01-01

### Додано

- Еталонне ядро [`src/archive_svitlosk/`](src/archive_svitlosk/__init__.py): канонічні інтервали, мапінг Parser-SvitloSk-2, метрики `round1`, складання місяця/тижнів, семантичний валідатор, P1-1/P1-2/P1-3-правила.
- **31 contract-тест** у [`tests/`](tests/test_examples.py) і GitHub Actions workflow [`.github/workflows/contracts.yml`](.github/workflows/contracts.yml); `requirements-dev.txt`.
- 5 реальних добових фікстур парсера з commit `27adc365` ([manifest](tests/fixtures/parser/manifest.json)) і синтетичні `canceled_partial`/`canceled_full_day`.
- Read-only dry-run [`scripts/contracts/dry_run_real_month.py`](scripts/contracts/dry_run_real_month.py) і звіт [docs/10-real-parser-dry-run.md](docs/10-real-parser-dry-run.md): 2026-12, 31 доба, 28 covered, 3 missing, 5 тижнів, Schema+semantic PASS.
- Точний контракт довідника `subqueues` для PWA — `docs/05` §4.1 (URL, поля, пошук, `not_found`/`ambiguous`).

### Уточнено

- Allowlist `data_contract` парсера: **`1.4` і `1.5`**; `1.5` не змінює `archive/gpv` (перевірено dry-run).
- `intervals` джерела — об’єкти `{from,to}`; `map_parser_day` конвертує в архівні рядки й перевіряє `grid_48`.
- Версія документації/специфікації — **1.4**; контракт даних 1.0 і схеми **не змінювалися**.

### Закрито

- **P1-4** (тести/CI/реальні фікстури/dry-run) і **P1-6** (контракт довідника для PWA). **P1-5**: автоматичний docs-check додано; консолідація ТЗ/SPEC — P2.

## [1.4] — 2027-01-01

### Закрито P1-1–P1-3 (ADR-0010)

- **P1-1 (порожній місяць):** обрано варіант B — місяць, де всі враховані доби `missing` (`covered_days = 0`), не публікується й відсутній в `index.json`; PWA показує прогалину, не нулі. Схема 1.0 і `covered_days >= 1` не змінювалися.
- **P1-2 (сумісність):** файл валідується за схемою точної версії; minor у межах major лише додає необов'язкові поля; старіший клієнт major 1 читає відомі поля й ігнорує невідомі, не застосовуючи строгу стару схему; нові enum-значення — лише major.
- **P1-3 (ревізії/errata):** first-capture-wins для автоматики; явна **owner-only errata/reimport** з причиною, source snapshot/payload, `revision+1`, оновленням index і audit; `final` автоматично незмінний, але owner-only errata дозволена.
- Оновлено SPEC (AR-09, AR-36–AR-38, AR-52), ТЗ, `docs/01`–`docs/06`, T-09, T-13–T-15, T-22, T-01; додано `docs/adr/0010-close-p1-contract-decisions.md`.
- Версія документації/специфікації — **1.3**; контракт даних `archive-month` 1.0 і схеми **не змінювалися**.

### Відкрито

- P1-4 (тести/CI/реальні фікстури), P1-5 (дублювання/дрейф), P1-6 (контракт довідника для PWA) — див. `docs/09-critical-review.md`.

## [1.3] — 2027-01-01

### Додано

- [`docs/09-critical-review.md`](docs/09-critical-review.md) — критичний аудит документації перед реалізацією: 1 P0 (виправлено), 6 P1, 6 P2, план дій.

### Виправлено (P0)

- Семантика часткового скасування ГПВ: `canceled` у Parser-SvitloSk-2 може містити інтервали до `T_eff`. Уточнено мапінг: `canceled` джерела без інтервалів → архівний `canceled`; з інтервалами → `complete`, історія не обнуляється. Оновлено `SPECIFICATION.md` (AR-31, AR-49, §3.3, §6.2), ТЗ, `docs/01`–`docs/06`. **Схема й приклади не змінювалися.**

### Виправлено (дрейф)

- `README`: посилання на специфікацію v1.1 замість v1.0; preflight позначено як pre-creation (після створення репо він очікувано NO-GO).
- `docs/06`: Q1–Q9, ADR-0001–0009, відкритих питань немає.
- `docs/adr/0002`: актуальний розмір прикладу (~55 КБ).
- `docs/00-TZ`: чеклист §10 (репозиторій і документи виконано), прибрано посилання на закриті питання.

### Змінено

- Версія специфікації й ТЗ → **1.2** (контракт даних `archive-month` 1.0 не змінювався).
- P1-1 (all-missing місяць), P1-2 (minor-сумісність), P1-3 (reimport/final errata), P1-4 (тести/CI), P1-5 (дублювання), P1-6 (довідник у PWA) залишені відкритими рішеннями до коду; див. `docs/09`.

## [1.2] — 2027-01-01

### Зроблено

- Створено публічний GitHub-репозиторій [`ATomchuk/Archive-SvitloSk`](https://github.com/ATomchuk/Archive-SvitloSk).
- Опубліковано `main` (документація v1.1, ліцензії, community-файли), створено orphan-гілку `data` з `.nojekyll`, `.gitattributes`, `data/README.md`.
- Увімкнено GitHub Pages: source `data`, path `/`; build `built`; base URL `https://atomchuk.github.io/Archive-SvitloSk/data/`. Перевірено `data/README.md` → HTTP 200.
- Застосовано description, 14 topics, issues on, wiki/projects/discussions off, squash-only merge, delete-branch-on-merge.

### Виправлено

- `New-ArchiveRepository.ps1` тепер коректно обробляє очікуваний ненульовий stderr зовнішніх команд у Windows PowerShell 5.1 (`$ErrorActionPreference = 'Continue'` після preflight, явні перевірки `$LASTEXITCODE`).

### Додано

- [`docs/08-github-launch-report.md`](docs/08-github-launch-report.md) — акт створення, перевірки, залишкові кроки.

### Ще не зроблено

- `data/index.json`, `data/months/*.json`, `data/status/nightly.json` — з’являться після реалізації конвеєра. `data/` зараз містить лише bootstrap-заглушку. Корінь Pages (`/`) віддає 404, поки немає лендингу; homepage не задано.

## [1.1] — 2027-01-01

### Затверджено

- Ліцензії (Q9, [ADR-0009](docs/adr/0009-licensing.md)): код, скрипти, workflow, тести, JSON Schema й документація — **MIT**; похідні структуровані дані — **CC BY 4.0** з атрибуцією першоджерела.
- Підготовлено створення GitHub-репозиторію `ATomchuk/Archive-SvitloSk`: [`docs/07-github-readiness.md`](docs/07-github-readiness.md), [`.github/repository-metadata.json`](.github/repository-metadata.json), скрипти preflight і створення.

### Додано

- [`LICENSE`](LICENSE), [`LICENSE-DATA`](LICENSE-DATA), [`NOTICE`](NOTICE), [`SOURCES.md`](SOURCES.md).
- Community-файли: `CONTRIBUTING.md`, `SECURITY.md`, `SUPPORT.md`, `CODE_OF_CONDUCT.md`, `.github/CODEOWNERS`, Issue/PR-шаблони, `.gitignore`, `.gitattributes`, `.editorconfig`.
- [`scripts/github/Test-ArchiveRepoReadiness.ps1`](scripts/github/Test-ArchiveRepoReadiness.ps1) — preflight GitHub/git/пакета; [`scripts/github/New-ArchiveRepository.ps1`](scripts/github/New-ArchiveRepository.ps1) — створення репозиторію (dry-run за замовчуванням).

### Змінено

- `SPECIFICATION.md` і ТЗ → v1.1; AR-53 оновлено; контракт даних `archive-month` 1.0 **не змінювався**.
- Усі рішення Q1–Q9 і S1 закриті; відкритих питань немає.

### Не входить

- Реальне створення репозиторію, push, GitHub Pages і реалізація конвеєра — окремий наступний крок. End-to-end створення ще не виконувалося.

## [1.0] — 2026-12-31

### Затверджено

- Базова специфікація [`SPECIFICATION.md`](SPECIFICATION.md): вимоги AR-01–AR-54.
- Рішення власника Q1–Q8 і S1: лише ГПВ по 12 підчергах; 30-хв точність; незважені метрики; статистика в тому самому місячному файлі; ISO-тижні, обрізані місяцем; `draft` до 8-го числа 00:20 за Києвом; історія по підчерзі за поточним довідником; `ATomchuk/Archive-SvitloSk`, гілки `main`/`data`, GitHub Pages з `data`.

### Додано

- Нормативна специфікація та первинний набір документів `docs/00`–`docs/06`, ADR-0001–0008, [`docs/README.md`](docs/README.md).
- [`schemas/archive-month-1.0.schema.json`](schemas/archive-month-1.0.schema.json) — місячний контракт (Draft 2020-12).
- [`schemas/index-1.0.schema.json`](schemas/index-1.0.schema.json) — контракт `data/index.json`.
- Синтетичні приклади: [`2026-11.synthetic.json`](examples/2026-11.synthetic.json) (`final`, 30 днів), [`2026-12.draft.synthetic.json`](examples/2026-12.draft.synthetic.json) (`draft`, `missing`, неповні тижні), [`index.synthetic.json`](examples/index.synthetic.json).
- Документ про якість і приймання з тестами T-01–T-25 і матрицею трасування.

### Змінено

- ТЗ [`docs/00-TZ-Archive-SvitloSk.md`](docs/00-TZ-Archive-SvitloSk.md) з v0.2 до v1.0: Q1–Q8 і S1 закриті; відкритими лишилися лише ліцензії.
- Визначено `source.contract` = `1.4` як єдиний підтримуваний контракт парсера для v1.0.
- Уточнено правила ревізій: `draft`→`final` збільшує `revision`; зміна лише `generated_at` — ні; no-op не створює коміт.
- Уточнено, що вже зафіксовані в чернетці `complete`/`canceled` дні не перечитуються (захист від 35-денного retention парсера).

### Не закрито

- Ліцензії коду й даних (рекомендація: MIT + CC BY 4.0). Файли `LICENSE*` не додаються до рішення власника.

## [0.2] — 2026-12-31

### Додано

- §3.8 ТЗ: пояснення «шару» статистики; рішення S1 — тижнева й місячна статистика в тому самому місячному файлі, окремий внутрішній модуль обчислення; глибша аналітика — кандидат на v1.1.
- §11.1 ТЗ: погоджені Q1–Q4 і S1.

## [0.1] — 2026-12-30

### Додано

- Перше ТЗ [`docs/00-TZ-Archive-SvitloSk.md`](docs/00-TZ-Archive-SvitloSk.md) для погодження.
- Схема-кандидат `archive-month` 1.0 і два синтетичні приклади місячних файлів.
