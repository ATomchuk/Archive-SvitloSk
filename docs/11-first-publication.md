# 11. Перша публікація даних у гілку `data`

> Дата: 2027-01-01 · Статус: **ВИКОНАНО** · Репозиторій: https://github.com/ATomchuk/Archive-SvitloSk  
> Workflow: [`nightly.yml`](../.github/workflows/nightly.yml) · Запуск: [#53153120887](https://github.com/ATomchuk/Archive-SvitloSk/actions/runs/53153120887) — **success**

## 1. Що опубліковано

| Параметр | Факт |
|---|---|
| Місяць | `2026-12` — `draft`, `revision: 1` |
| `period` | 2026-12-01..2026-12-31; `data_through=2026-12-31`; 31 expected; **28 covered**; missing: 25.12, 27.12, 31.12 |
| Тижні | W49 6/6, W50 7/7, W51 7/7, W52 5/7 partial, W53 3/4 partial |
| Статистика | `avg_minutes_per_subqueue_day=396.4`; `affected_share_pct=94.0` |
| `source` | Parser-SvitloSk-2 / `archive/gpv` / contract `1.5`; data commit `fc2b44550457ab59d2eee4dc391c11cca719e008` |
| Розмір / SHA-256 | 54 895 байт / `84dd39790f019bd845805b940bdef9a706686fbd68d879e6a5ad007545306e3a` |
| `data/index.json` | створено; один запис `2026-12`; `sha256`/`size_bytes` збігаються; `generated_at=2027-01-01T16:39:31+02:00` |
| `data/status/nightly.json` | `outcome: ok`, `mode: nightly`, `source_contract: 1.5`, `source_commit: fc2b4455…` |
| GitHub Pages | build [#53153146676](https://github.com/ATomchuk/Archive-SvitloSk/actions/runs/53153146676) — success |
| Публічний доступ | `https://atomchuk.github.io/Archive-SvitloSk/data/index.json` → HTTP 200; `.../data/months/2026-12.json` → HTTP 200; SHA збігається |
| `contracts` CI | [#53152978000](https://github.com/ATomchuk/Archive-SvitloSk/actions/runs/53152978000) — success |

## 2. Як це відбулося

`workflow_dispatch` → `nightly.yml` @ `main` (`905c920`):

1. checkout `main`, Python 3.12, `pip install -r requirements-dev.txt`;
2. clone гілки `data` Parser-SvitloSk-2 → commit `fc2b4455…` (новий head на момент запуску; контракт `1.5`);
3. checkout гілки `data` у `data-repo`;
4. `python -m archive_svitlosk.pipeline --parser-dir … --data-dir data-repo/data --parser-commit fc2b4455…`:
   - побудовано грудень 2026 як **draft** (до 8 січня 00:00 ще не final),
   - 25/27/31 грудня — `waiting` → `missing` (не нулі),
   - 28 covered, решта — за формулами;
   - створено `index.json` і `status/nightly.json`;
5. commit у `data`: `data: nightly archive update`; push;
6. Pages build пройшов, публічні URL віддають файли.

## 3. Перевірка

- `index.json`: один місяць, SHA-256/розмір збігаються з фактичним `months/2026-12.json`.
- `months/2026-12.json`: `status=draft`, `revision=1`, `source.contract=1.5`, 28 covered, 3 missing; семантика/схема — валідні (pipeline перевірив до запису).
- `data/status/nightly.json`: `outcome=ok`, `updated_months=[{2026-12, rev1, draft}]`.
- GitHub Pages віддає `data/index.json` і `data/months/2026-12.json` HTTP 200.
- `contracts` CI на тому самому `main` — success.

## 4. Що це змінює

- Гілка `data` більше не bootstrap: у ній є **перший реальний draft-місяць**, `index.json` і `status/nightly.json`; PWA вже може читати `data/index.json`.
- `2026-12` стане `final` на першому успішному запуску після **2027-01-08 00:00 Europe/Kyiv** (базово 8-го о 00:20); `revision` тоді стане 2.
- Автоматичний запуск за розкладом (`20 21 * * *` і `20 22 * * *`) увімкнений; зовнішній cron на 00:20 Kyiv ще не налаштований (рекомендовано для надійності).
- Branch protection для `main` ще не застосовано; CI вже існує — можна вмикати.
- `data/README.md` bootstrap лишився; його можна прибрати/оновити пізніше (не впливає на PWA).

## 5. Наступні кроки

1. Налаштувати зовнішній cron `workflow_dispatch` на 00:20 Europe/Kyiv (основний тригер; GitHub schedule — резерв).
2. Увімкнути branch protection для `main` (заборонити force-push/delete; за потреби — PR-вимоги).
3. Перевірити 8 січня автоматичну фіналізацію `2026-12` (`draft`→`final`, revision 2).
4. Підключити PWA до `index.json`/`months/2026-12.json`; перевірити стани `draft`, `missing`, `partial` тижнів.
5. Після першого `final` — протестувати owner-only errata на тестовому/окремому місяці за runbook `docs/04` §4.7.
