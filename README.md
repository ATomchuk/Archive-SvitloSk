# Archive-SvitloSk

Пакет **затвердженої специфікації v1.4** та первинної документації модуля архіву проєкту SvitloSk. Модуль призначений для довгострокового зберігання опублікованих графіків погодинних відключень (ГПВ) Старокостянтинівської громади у вигляді **одного JSON на календарний місяць**, придатного для читання PWA.

> **Статус:** рішення Q1–Q9 і S1 затверджено; ліцензії — MIT для коду/документації/схем і CC BY 4.0 для похідних даних. **Репозиторій [ATomchuk/Archive-SvitloSk](https://github.com/ATomchuk/Archive-SvitloSk) створено 01.01.2027**, `main` опубліковано, `data` містить bootstrap, GitHub Pages увімкнено. Код, тести й робочий конвеєр — наступний етап.

## З чого почати

| Роль | Документ |
|---|---|
| Власник / рев’юер | [Специфікація v1.4](SPECIFICATION.md) → [Критичний аудит](docs/09-critical-review.md) → [Рішення (ADR)](docs/adr/README.md) → [ТЗ](docs/00-TZ-Archive-SvitloSk.md) |
| Розробник архіву | [Специфікація](SPECIFICATION.md) → [Контракт даних](docs/02-data-contract.md) → [Метрики](docs/03-metrics.md) → [Збір та експлуатація](docs/04-ingestion-and-operations.md) → [Якість і приймання](docs/06-quality-and-acceptance.md) |
| Розробник PWA | [PWA-інтеграція](docs/05-pwa-integration.md) → [Приклади](examples/README.md) → [Специфікація §8](SPECIFICATION.md) |
| Готовність GitHub / реліз | [Готовність до створення репозиторію](docs/07-github-readiness.md) → [repository-metadata](.github/repository-metadata.json) |
| Результат створення | [Акт створення GitHub-репозиторію](docs/08-github-launch-report.md) |
| Навігація по всьому пакету | [docs/README.md](docs/README.md) |

## Що є в пакеті

- **[SPECIFICATION.md](SPECIFICATION.md)** — нормативна специфікація: 54 вимоги AR-01–AR-54, контракт, час, формули, життєвий цикл, PWA, версіонування.
- **[docs/](docs/README.md)** — ТЗ, обсяг і глосарій, контракт даних, метрики, експлуатація, PWA-інтеграція, якість, готовність GitHub, 10 ADR.
- **[docs/07-github-readiness.md](docs/07-github-readiness.md)** — дослідження готовності, факти перевірки, описи/topics, план створення й умови GO.
- **[docs/08-github-launch-report.md](docs/08-github-launch-report.md)** — фактичний акт створення: гілки, коміти, Pages, перевірки, залишкові кроки.
- **[docs/09-critical-review.md](docs/09-critical-review.md)** — критичний аудит перед кодом: P0-виправлення, 6 відкритих P1-рішень, план дій.
- **[docs/10-real-parser-dry-run.md](docs/10-real-parser-dry-run.md)** — dry-run на реальному грудні 2026: 31 доба, 28 covered, 3 missing; Schema + semantic PASS.
- **[schemas/](schemas/)** — JSON Schema Draft 2020-12 для місячного файла й `index.json`.
- **[examples/](examples/README.md)** — повний `final`-місяць, `draft` із `missing`-днем і неповними тижнями, приклад `index.json` з SHA-256. **Усі дані синтетичні.**
- **[CHANGELOG.md](CHANGELOG.md)** — історія змін контракту й документації.
- **[LICENSE](LICENSE)**, **[LICENSE-DATA](LICENSE-DATA)**, **[NOTICE](NOTICE)**, **[SOURCES.md](SOURCES.md)** — ліцензії, атрибуція й походження даних.
- **[`.github/`](.github/repository-metadata.json)** — metadata, CODEOWNERS, шаблони Issue/PR; **[`scripts/github/`](scripts/github/Test-ArchiveRepoReadiness.ps1)** — preflight і створення репозиторію.

## Коротко про модель

- **Тільки ГПВ**, 12 підчерг, без адрес і сирих текстів парсера. Історія — «за графіком ГПВ», не фактичні відключення.
- **Один самодостатній JSON на місяць**: `days[]` (погодинні дані + денний підсумок), `weeks[]` (ISO Пн–Нд, обрізані місяцем), `stats` (місяць). Усе всередині; сусідні місяці не потрібні.
- **30-хвилинна точність збережена**: канонічні інтервали `HH:MM-HH:MM`; PWA показує годину як «є / немає / частково 30 хв». Округлення до години заборонене.
- **Статистика вбудована вже у v1.0**: тижнева й місячна; рахує окремий внутрішній модуль. Окремий публічний шар — лише для глибшої аналітики (ваги, тренди, округи) у майбутній версії.
- **Нуль ≠ відсутність**: `missing` не входить у знаменники; `canceled` і день без відключень — перевірені нулі.
- **Метрики незважені**: `avg_minutes_per_subqueue_day` — середнє на підчергу за добу, не «середній будинок».
- **Життєвий цикл**: щоденна збірка о 00:20 за Києвом; `draft` до 8-го числа наступного місяця, далі `final`; `final` автоматично не перезаписується; owner-only errata — окрема ревізія з причиною й audit; `revision` збільшується лише на семантичних змінах.
- **Публікація**: `ATomchuk/Archive-SvitloSk`, гілки `main` (код/документи) і `data` (дані), GitHub Pages з `data`; `data/index.json` містить SHA-256 і ревізію для кешування.

## Що перевірено

Обидва місячні приклади, індекс, еталонне ядро `src/archive_svitlosk`, 5 реальних добових фікстур і синтетичні canceled-фікстури перевіряються **31 автоматичним тестом** (`tests/`) у GitHub Actions (`.github/workflows/contracts.yml`): JSON Schema Draft 2020-12, семантичні інваріанти, формули/округлення, DST, ISO-тиждень на межі року, first-capture/all-missing, canceled-мапінг, docs-check. Окремо виконано dry-run повного реального грудня 2026 — див. [docs/10](docs/10-real-parser-dry-run.md).

## GitHub-репозиторій

Репозиторій **створено**: **https://github.com/ATomchuk/Archive-SvitloSk** (public). Гілки: `main` (код/документи), `data` (bootstrap). GitHub Pages: source `data`, `/`; base URL `https://atomchuk.github.io/Archive-SvitloSk/data/`. Стан і перевірки — у [docs/08-github-launch-report.md](docs/08-github-launch-report.md); передумови й preflight — у [docs/07-github-readiness.md](docs/07-github-readiness.md).

```powershell
powershell -ExecutionPolicy Bypass -File scripts/github/Test-ArchiveRepoReadiness.ps1   # лише pre-creation preflight; тепер очікувано NO-GO (репо вже є)
powershell -ExecutionPolicy Bypass -File scripts/github/New-ArchiveRepository.ps1       # dry-run плану (не змінює GitHub)
```

`Test-ArchiveRepoReadiness.ps1` перевіряє **вільність** цільового імені, тому після створення репозиторію він закономірно повертає NO-GO. Це не означає проблему з репозиторієм; фактичний стан — у [docs/08-github-launch-report.md](docs/08-github-launch-report.md).

## Наступний крок

1. **P1-4 закрито:** є еталонне ядро, 31 тест, CI, реальні фікстури й dry-run. **P1-6 закрито:** точний контракт довідника — у `docs/05` §4.1. **P1-5:** docs-check додано; консолідація ТЗ/SPEC лишається P2.
2. Наступний етап — реалізація за [docs/04-ingestion-and-operations.md](docs/04-ingestion-and-operations.md) і [docs/06-quality-and-acceptance.md](docs/06-quality-and-acceptance.md): щоденний конвеєр, життєвий цикл `draft`→`final`, owner-only errata, `index.json`, nightly workflow, прототип читання PWA.
3. Публікація першого `data/index.json` і перевірка `https://atomchuk.github.io/Archive-SvitloSk/data/index.json`.
4. Branch protection для `main` після першого CI; перевірка, що nightly має `contents: write` лише для `data`.

Репозиторій уже створено; повторний запуск `New-ArchiveRepository.ps1 -Execute` на ньому очікувано відмовить («already exists») — це захист від перезапису.

## Ліцензії

Затверджено 01.01.2027 (Q9, [ADR-0009](docs/adr/0009-licensing.md)): код, скрипти, workflow, тести, JSON Schema й документація — **MIT** ([LICENSE](LICENSE)); похідні структуровані дані — **CC BY 4.0** ([LICENSE-DATA](LICENSE-DATA)). Першоджерело — АТ «Хмельницькобленерго» (`hoe.com.ua`), обробка — Parser-SvitloSk-2. Архів не є офіційним сервісом обленерго й надає дані «як є»; атрибуція — у [NOTICE](NOTICE) і [SOURCES.md](SOURCES.md).
