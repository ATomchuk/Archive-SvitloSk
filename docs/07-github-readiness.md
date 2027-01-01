# 07. Готовність до створення GitHub-репозиторію

> Дата перевірки: 2027-01-01 · Ціль: `https://github.com/ATomchuk/Archive-SvitloSk` · Статус: **GO** (документація, ліцензії, metadata й обліковий запис готові; код модуля ще не реалізовано)

> **Історичний pre-creation звіт.** Репозиторій створено 01.01.2027 після цієї перевірки. Фактичний результат, коміти, Pages і залишкові кроки — у [`08-github-launch-report.md`](08-github-launch-report.md).

## 1. Висновок

**Репозиторій можна створювати.** Підготовлено:

- повний пакет документації v1.1 і контракт даних 1.0;
- затверджені ліцензії MIT (код/документація/схеми) і CC BY 4.0 (похідні дані);
- README, описи, topics, налаштування features і GitHub Pages;
- community-файли: CONTRIBUTING, SECURITY, SUPPORT, CODE_OF_CONDUCT, CODEOWNERS, шаблони Issue/PR;
- скрипти перевірки готовності та створення репозиторію (dry-run за замовчуванням).

**Що це означає:** можна створити публічний репозиторій із документацією, схемами й прикладами. Реалізація щоденного конвеєра, тестів і публікації реальних даних — наступний етап; до нього `data`-гілка міститиме лише bootstrap-заглушку.

**Єдина умова для push:** у цьому середовищі DSH Git Bash (`sh.exe`) не може запускати credential helper, тому `git push` із sandbox може не спрацювати. Створення репозиторію через `gh` (API) працює; push треба виконати поза sandbox або дозволити доступ. Після звичайного `gh auth setup-git` на робочій машині push працює. Деталі — §5.

## 2. Факти перевірки (2027-01-01)

| Перевірка | Результат |
|---|---|
| GitHub CLI | `gh 2.106.1` знайдено |
| Авторизація | `gh auth status` → активний акаунт **ATomchuk** (keyring), протокол HTTPS |
| Token scopes | `gist`, `read:org`, `repo`, `workflow` — достатньо для створення репозиторію, push workflow-файлів, налаштування Pages |
| GitHub API | `api.github.com` відповідає як `ATomchuk`; id `156438453`; публічних репозиторіїв — 4 |
| API rate limit | 4999 із 5000 доступних на момент перевірки |
| Цільове ім'я | `ATomchuk/Archive-SvitloSk` — **404, вільне** (перевірено `gh repo view` / `gh api`) |
| Git | `git 2.56.1`; identity: `ATomchuk <156438453+ATomchuk@users.noreply.github.com>` |
| SSH | ключів у `~/.ssh` немає → використовуємо HTTPS |
| HTTPS `schannel` | **не працює** в цьому середовищі: `SEC_E_NO_CREDENTIALS` |
| HTTPS `openssl` | **працює**: `git -c http.sslBackend=openssl ls-remote …` до Parser-SvitloSk-2 успішний |
| gh credential backend | `gh auth git-credential get` повертає username/password (секрет не друкувався) |
| Git credential helper | глобальний `manager`; `gh auth setup-git` не зміг записати `~/.gitconfig` із sandbox; локальний helper налаштовується скриптом |
| Локальний git | ініціалізовано `main`; початковий commit створено (див. §2.1) |
| Вміст | обов'язкові файли на місці; JSON парсяться; схеми й приклади валідні (див. [`06-quality`](06-quality-and-acceptance.md)) |

### 2.1. Локальний стан

- Гілка: `main`, робоче дерево чисте (після початкового коміту).
- Локальна конфігурація: `http.sslBackend=openssl`, `credential.https://github.com.helper=!gh auth git-credential`; `origin` ще не додано (репозиторій на GitHub ще не створено).
- Початковий commit: див. результат `git log -1 --oneline` (фіксується після створення коміту; не є частиною контракту даних).

> Фактичне створення віддаленого репозиторію, push і ввімкнення Pages **не виконувалися**: користувач просив підготувати пакет і звіт про готовність. Це означає, що end-to-end операція залишається неперевіреною до окремого дозволу.

## 3. Рекомендовані описи

### 3.1. GitHub Description (EN, основне)

> Specification and monthly GPV archive for SvitloSk: one JSON per month, 12 subqueues, 30-minute intervals, weekly and monthly statistics.

(~130 символів; у межах ліміту 350.)

### 3.2. Опис українською (для README / презентацій)

> Специфікація та місячний архів ГПВ SvitloSk: один JSON на місяць, 12 підчерг, 30-хвилинні інтервали, тижнева й місячна статистика.

### 3.3. Topics (14)

`svitlosk`, `power-outages`, `outage-schedules`, `gpv`, `open-data`,
`starokostiantyniv`, `khmelnytskyi`, `ukraine`, `json-schema`, `github-pages`,
`energy`, `archive`, `data-contract`, `pwa`

Усі — lowercase, через дефіс; відповідають тематиці Parser/ClientModul.

### 3.4. Homepage

Наразі **порожній**: GitHub Pages буде віддавати дані за базовим URL
`https://atomchuk.github.io/Archive-SvitloSk/data/`, але корінь сторінки не є
лендингом. Встановлювати homepage на URL, що віддає 404, не варто. Після появи
лендингу або стабільного `data/index.json` homepage можна вказати як
`https://atomchuk.github.io/Archive-SvitloSk/data/` (або окремий docs-сайт).

### 3.5. Машиночитний опис

[`.github/repository-metadata.json`](../.github/repository-metadata.json) містить owner, name, описи, topics, features, branch layout, licenses, release і planned Pages URL. Він є джерелом для скрипта створення й не замінює GitHub Settings.

## 4. Що буде в репозиторії

### 4.1. Гілка `main`

```text
README.md                 — точка входу, статус, навігація
SPECIFICATION.md          — нормативна специфікація (54 вимоги)
CHANGELOG.md              — історія контракту/документації
LICENSE                   — MIT (код, скрипти, workflow, схеми, документація)
LICENSE-DATA              — CC BY 4.0 (похідні дані) + атрибуція
NOTICE                    — походження даних і дисклеймер
SOURCES.md                — ланцюг джерел
CONTRIBUTING.md           — процес змін, гілки, стиль
SECURITY.md               — приватне повідомлення про вразливості
SUPPORT.md                — де ставити питання, чого тут немає
CODE_OF_CONDUCT.md        — правила поведінки
docs/00–07                — ТЗ, обсяг, контракт, метрики, експлуатація, PWA, якість, цей документ
docs/adr/0001–0009        — рішення, включно з ліцензіями
schemas/                  — archive-month 1.0, index 1.0
examples/                 — синтетичні final/draft-місяці та index
.github/                  — CODEOWNERS, Issue/PR-шаблони, metadata
scripts/github/           — readiness-перевірка й створення репозиторію
```

### 4.2. Гілка `data` (bootstrap до першої публікації)

```text
.nojekyll                 — для GitHub Pages без Jekyll
.gitattributes            — стабільні LF для JSON
data/README.md            — пояснення призначення гілки
```

Після першого успішного запуску конвеєра тут з’являться:

```text
data/index.json
data/months/YYYY-MM.json
data/status/nightly.json
```

Bootstrap-гілка не містить реальних даних і не є `final`-архівом. `data/months/YYYY-MM.json` створить конвеєр; доти PWA отримуватиме 404 на `index.json` і має показувати «архів ще не запущено» (див. `docs/05`).

### 4.3. GitHub Settings

| Налаштування | Значення |
|---|---|
| Visibility | **Public** |
| Default branch | `main` |
| Description | §3.1 |
| Topics | §3.3 (14) |
| Issues | увімкнено |
| Wiki / Projects / Discussions | вимкнено (менше поверхні для модерації; можна ввімкнути пізніше) |
| Merge | дозволено **squash**; merge commit і rebase — вимкнено; delete branch on merge — увімкнено |
| GitHub Actions | увімкнено; пізніше — default token permissions `read`, а workflow явно просить `contents: write` для публікації |
| Pages | **Deploy from a branch**: `data`, `/` (root); очікуваний base URL `https://atomchuk.github.io/Archive-SvitloSk/data/` |
| Secrets | **не потрібні** для створення; для майбутнього push у `data` використовується `GITHUB_TOKEN` із `permissions: contents: write` |
| Branch protection | Рекомендовано після першого CI: заборонити force-push і deletion для `main`; PR-вимоги — за потреби. Не вмикається скриптом автоматично, щоб не заблокувати початковий налаштувальний push |
| License | GitHub покаже MIT (з `LICENSE`); CC BY 4.0 для даних — у `LICENSE-DATA` та `NOTICE` |

> **Actions.** Для майбутнього nightly-конвеєра рекомендовано:
> `permissions: { contents: write }`; зовнішній cron → `workflow_dispatch`; резервні UTC-слоти. Деталі — [`04-ingestion-and-operations.md`](04-ingestion-and-operations.md). На етапі створення репозиторію workflow ще немає.

## 5. Зв’язок із GitHub і обмеження середовища

### 5.1. Що працює

- `gh` авторизований у keyring; API створення репозиторію, редагування metadata, створення/оновлення Pages доступні зі scope `repo`.
- Push workflow-файлів дозволений scope `workflow`.
- Git HTTPS працює з OpenSSL backend; акаунт і email для комітів налаштовані.
- `gh auth git-credential get` коректно віддає credentials (перевірено без виводу секрету).

### 5.2. Що потребує уваги

1. **schannel.** Git за замовчуванням падає з `SEC_E_NO_CREDENTIALS` ще до авторизації. Рішення: локально `git config http.sslBackend openssl` (скрипт створення робить це для репозиторію).
2. **Git Bash / credential helper.** У sandbox DSH `sh.exe` не може створити signal pipe, тому `!gh auth git-credential` і `manager` не запускаються через Git. `gh auth setup-git` також не зміг записати `~/.gitconfig` (sandbox). Поза sandbox:
   ```powershell
   gh auth setup-git
   ```
   або локально скрипт уже налаштує `credential.https://github.com.helper = !gh auth git-credential`. **Push із цього DSH sandbox може зажадати запуску поза ним або дозволу.**
3. **SSH.** Ключів немає; SSH-варіант не налаштовується. Використовуємо HTTPS.
4. **End-to-end не перевірено.** Фактичне створення репозиторію та push не виконувалися. Скрипт перевірено на dry-run і preflight; реальна операція — після окремого дозволу.

### 5.3. Що потрібно для push поза sandbox

```powershell
gh auth status
gh auth setup-git                 # один раз, якщо ще не налаштовано
git config --global http.sslBackend openssl   # якщо schannel падає
```

або використайте скрипт створення, який ставить `http.sslBackend` і credential helper **локально** для цього репозиторію.

## 6. Процедура створення

### 6.1. Автоматизовано (рекомендовано)

Перед створенням:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/github/Test-ArchiveRepoReadiness.ps1
# очікується: READINESS: GO, 0 блокерів
powershell -ExecutionPolicy Bypass -File scripts/github/New-ArchiveRepository.ps1
# dry-run: лише план, нічого не змінює
```

Після перевірки плану — створити:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/github/New-ArchiveRepository.ps1 -Execute
```

Скрипт:

1. створює `ATomchuk/Archive-SvitloSk` (public);
2. застосовує description/topics/features;
3. додає `origin`, локальні TLS/credential налаштування;
4. пушить `main`;
5. створює orphan-гілку `data` з `.nojekyll`, `.gitattributes`, `data/README.md`;
6. вмикає GitHub Pages з `data` (якщо не вказано `-SkipDataBranch` / `-SkipPages`).

Прапорці: `-SkipDataBranch`, `-SkipPages` — для поетапного запуску.

### 6.2. Вручну (fallback)

```powershell
gh repo create ATomchuk/Archive-SvitloSk --public `
  --description "Specification and monthly GPV archive for SvitloSk: one JSON per month, 12 subqueues, 30-minute intervals, weekly and monthly statistics." `
  --disable-wiki
git remote add origin https://github.com/ATomchuk/Archive-SvitloSk.git
git config --local http.sslBackend openssl
git push -u origin main
```

Далі — metadata (опис/topics/features), orphan `data`-гілка, Pages (див. §4.3). Команди для metadata:

```powershell
gh repo edit ATomchuk/Archive-SvitloSk `
  --description "Specification and monthly GPV archive for SvitloSk: one JSON per month, 12 subqueues, 30-minute intervals, weekly and monthly statistics." `
  --enable-issues --enable-wiki=false --enable-projects=false --enable-discussions=false `
  --enable-squash-merge --enable-merge-commit=false --enable-rebase-merge=false --delete-branch-on-merge
# topics — через --add-topic (див. .github/repository-metadata.json)
```

### 6.3. Після створення — перевірити

1. `gh repo view ATomchuk/Archive-SvitloSk --web` — публічний, README відображається.
2. `gh repo view ATomchuk/Archive-SvitloSk --json description,repositoryTopics,visibility,defaultBranchRef` — metadata збігаються.
3. `gh run list` / Actions — workflow ще не додано; нічого не запускається.
4. `gh api repos/ATomchuk/Archive-SvitloSk/pages` — Pages увімкнено; після deploy відкрити `https://atomchuk.github.io/Archive-SvitloSk/data/README.md` (bootstrap) або (після першої публікації) `https://atomchuk.github.io/Archive-SvitloSk/data/index.json`.
5. `git ls-remote origin` — `refs/heads/main` і `refs/heads/data`.
6. `LICENSE` визначається як MIT; `LICENSE-DATA`/`NOTICE` доступні.
7. Issues/шаблони працюють; Security Advisories доступний.
8. Ліцензії й атрибуція в README/PWA відповідають `LICENSE-DATA`.

> `data/README.md` на Pages може відкриватися як текст; це нормально для bootstrap. Після першої публікації `data/index.json` стане точкою входу.

## 7. Ризики та відкриті пункти

| Пункт | Стан | Дія |
|---|---|---|
| Код конвеєра, тести, workflow | **не реалізовано** (наступний етап) | Реалізація за `docs/04`, `docs/06` |
| Реальні дані в `data` | немає; лише bootstrap | Перший nightly-запуск має створити `data/index.json` |
| Push із поточного DSH sandbox | обмежений (Git Bash/credential helper) | Запустити створення поза sandbox або з дозволом; API-створення працює |
| End-to-end створення/pages | не перевірено | Виконати після дозволу; перевірити §6.3 |
| Homepage | порожній до появи лендингу | Не вказувати 404-URL; додати після Pages/data або docs-сайту |
| Branch protection | не застосовано | Увімкнути після першого CI; не блокувати початковий push |
| Actions default permissions | не змінено | Після додавання workflow: default `read`, явний `contents: write` у job |
| Ліцензії | **закрито** (Q9, 01.01.2027) | `LICENSE`, `LICENSE-DATA`, `NOTICE`, `SOURCES.md`, ADR-0009 |

## 8. Рішення GO / NO-GO

**GO — створювати репозиторій можна.** Умови:

- дозвіл власника на фактичне створення віддаленого репозиторію (окремий крок; цей звіт нічого не створював);
- запуск створення/push поза DSH sandbox або з відповідним дозволом (див. §5);
- після створення — перевірки §6.3.

**NO-GO для публікації реальних даних** — доки не реалізовано конвеєр, тести й gate-перевірки з `docs/06` і не виконано сухий прогін на даних парсера. Bootstrap-гілка `data` не містить даних і не вводить в оману.

## 9. Rollback

Якщо репозиторій створено помилково (до публікації реальних даних):

```powershell
gh repo delete ATomchuk/Archive-SvitloSk --yes
```

Локальний репозиторій і коміти залишаються; `origin` можна прибрати (`git remote remove origin`). Після появи даних видалення не є звичайною операцією: історія має зберігатися.

## 10. Пов’язані документи

- [SPECIFICATION.md](../SPECIFICATION.md) · [ТЗ](00-TZ-Archive-SvitloSk.md) · [ADR](adr/README.md)
- [Ліцензії: ADR-0009](adr/0009-licensing.md) · [LICENSE](../LICENSE) · [LICENSE-DATA](../LICENSE-DATA) · [NOTICE](../NOTICE) · [SOURCES](../SOURCES.md)
- [Експлуатація](04-ingestion-and-operations.md) · [Якість](06-quality-and-acceptance.md)
- [`.github/repository-metadata.json`](../.github/repository-metadata.json)
- [`scripts/github/Test-ArchiveRepoReadiness.ps1`](../scripts/github/Test-ArchiveRepoReadiness.ps1) · [`scripts/github/New-ArchiveRepository.ps1`](../scripts/github/New-ArchiveRepository.ps1)
