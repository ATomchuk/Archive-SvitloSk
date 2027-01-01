# Archive-SvitloSk

Пакет **затвердженої специфікації v1.1** та первинної документації модуля архіву проєкту SvitloSk. Модуль призначений для довгострокового зберігання опублікованих графіків погодинних відключень (ГПВ) Старокостянтинівської громади у вигляді **одного JSON на календарний місяць**, придатного для читання PWA.

> **Статус:** рішення Q1–Q9 і S1 затверджено; ліцензії — MIT для коду/документації/схем і CC BY 4.0 для похідних даних. Документація, контракт і пакет для створення GitHub-репозиторію готові; **репозиторій на GitHub ще не створено**, код і робочий конвеєр — наступний етап.

## З чого почати

| Роль | Документ |
|---|---|
| Власник / рев’юер | [Специфікація v1.0](SPECIFICATION.md) → [Рішення (ADR)](docs/adr/README.md) → [ТЗ](docs/00-TZ-Archive-SvitloSk.md) |
| Розробник архіву | [Специфікація](SPECIFICATION.md) → [Контракт даних](docs/02-data-contract.md) → [Метрики](docs/03-metrics.md) → [Збір та експлуатація](docs/04-ingestion-and-operations.md) → [Якість і приймання](docs/06-quality-and-acceptance.md) |
| Розробник PWA | [PWA-інтеграція](docs/05-pwa-integration.md) → [Приклади](examples/README.md) → [Специфікація §8](SPECIFICATION.md) |
| Готовність GitHub / реліз | [Готовність до створення репозиторію](docs/07-github-readiness.md) → [repository-metadata](.github/repository-metadata.json) |
| Навігація по всьому пакету | [docs/README.md](docs/README.md) |

## Що є в пакеті

- **[SPECIFICATION.md](SPECIFICATION.md)** — нормативна специфікація: 54 вимоги AR-01–AR-54, контракт, час, формули, життєвий цикл, PWA, версіонування.
- **[docs/](docs/README.md)** — ТЗ, обсяг і глосарій, контракт даних, метрики, експлуатація, PWA-інтеграція, якість, готовність GitHub, 9 ADR.
- **[docs/07-github-readiness.md](docs/07-github-readiness.md)** — дослідження готовності, факти перевірки, описи/topics, план створення й умови GO.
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
- **Життєвий цикл**: щоденна збірка о 00:20 за Києвом; `draft` до 8-го числа наступного місяця, далі `final`; `final` не перезаписується; `revision` збільшується лише на семантичних змінах.
- **Публікація**: `ATomchuk/Archive-SvitloSk`, гілки `main` (код/документи) і `data` (дані), GitHub Pages з `data`; `data/index.json` містить SHA-256 і ревізію для кешування.

## Що перевірено

Обидва місячні приклади та індекс перевірено на відповідність схемам Draft 2020-12 і на семантичні інваріанти: безперервність днів, канонічність інтервалів, формули й округлення, узгодженість тижнів і місяця, `missing`/`canceled`. Після створення репозиторію ці перевірки мають увійти до CI; див. [docs/06-quality-and-acceptance.md](docs/06-quality-and-acceptance.md).

## GitHub-репозиторій

Ціль: **`https://github.com/ATomchuk/Archive-SvitloSk`** (public), гілки `main`/`data`, GitHub Pages з `data`. Стан на 2027-01-01: **GO** — акаунт `ATomchuk`, scopes `repo`/`workflow`, вільне ім'я, локальний git і metadata готові. Репозиторій ще не створено. Деталі, описи, settings і команди — у [docs/07-github-readiness.md](docs/07-github-readiness.md).

```powershell
powershell -ExecutionPolicy Bypass -File scripts/github/Test-ArchiveRepoReadiness.ps1   # preflight
powershell -ExecutionPolicy Bypass -File scripts/github/New-ArchiveRepository.ps1       # dry-run плану
```

## Наступний крок

1. Дозволити створення віддаленого репозиторію й виконати підготовлений скрипт (або вручну за `docs/07`).
2. Реалізація за [docs/04-ingestion-and-operations.md](docs/04-ingestion-and-operations.md) і [docs/06-quality-and-acceptance.md](docs/06-quality-and-acceptance.md): щоденний конвеєр, gate-перевірки, `index.json`, workflow, «сухий» прогін на реальних даних парсера й прототип читання PWA.

## Ліцензії

Затверджено 01.01.2027 (Q9, [ADR-0009](docs/adr/0009-licensing.md)): код, скрипти, workflow, тести, JSON Schema й документація — **MIT** ([LICENSE](LICENSE)); похідні структуровані дані — **CC BY 4.0** ([LICENSE-DATA](LICENSE-DATA)). Першоджерело — АТ «Хмельницькобленерго» (`hoe.com.ua`), обробка — Parser-SvitloSk-2. Архів не є офіційним сервісом обленерго й надає дані «як є»; атрибуція — у [NOTICE](NOTICE) і [SOURCES.md](SOURCES.md).
