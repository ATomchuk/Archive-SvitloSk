# 08. Акт створення GitHub-репозиторію

> Дата: 2027-01-01 · Статус: **ВИКОНАНО** · Репозиторій: https://github.com/ATomchuk/Archive-SvitloSk  
> Це фактичний результат; передумови й preflight-перевірки — у [`07-github-readiness.md`](07-github-readiness.md).

## 1. Результат

| Параметр | Факт |
|---|---|
| Репозиторій | `ATomchuk/Archive-SvitloSk` — public |
| URL | https://github.com/ATomchuk/Archive-SvitloSk |
| Гілки | `main` (код/документи), `data` (bootstrap) |
| `main` на момент створення | `e3f8aad` — docs v1.1, ліцензії, GitHub-пакет |
| `data` | `5f08f72` — orphan-гілка: `.nojekyll`, `.gitattributes`, `data/README.md` |
| GitHub Pages | увімкнено: source `data`, path `/`; build **built** |
| Pages base | https://atomchuk.github.io/Archive-SvitloSk/data/ |
| Перевірка Pages | `data/README.md` → HTTP 200; корінь `/` → HTTP 404 (очікувано, лендингу немає) |
| `data/index.json` | **ще немає** — з’явиться після першого запуску конвеєра |
| Default branch | `main` |
| Description / topics | застосовано; 14 topics |
| Issues | увімкнено; Wiki/Projects/Discussions — вимкнено |
| Merge | squash — увімкнено; merge commit / rebase — вимкнено; delete branch on merge — увімкнено |
| Ліцензії | MIT (`LICENSE`) + CC BY 4.0 (`LICENSE-DATA`) |
| Actions | workflow ще не додано; нічого не запускається |
| Branch protection | не застосовано; рекомендовано після першого CI |

## 2. Як створено (фактичні кроки)

1. Виконано preflight `scripts/github/Test-ArchiveRepoReadiness.ps1`: **18 PASS, 0 WARN, 0 FAIL**.
2. Запущено `scripts/github/New-ArchiveRepository.ps1 -Execute` у режимі поза sandbox (доступ до Git credential helper).
   - створено публічний репозиторій;
   - застосовано description, topics, features;
   - скрипт зупинився на кроці додавання remote: у Windows PowerShell 5.1 очікувана помилка `git remote get-url origin` (remote ще не існував) стала terminating через `$ErrorActionPreference = 'Stop'`.
3. Додано `origin` і виконано `git push -u origin main` → `main` опубліковано, upstream налаштовано.
4. Через тимчасовий `git worktree` створено orphan-гілку `data-bootstrap` з `.nojekyll`, `.gitattributes`, `data/README.md`; коміт `5f08f72`; push `HEAD:refs/heads/data`; тимчасовий worktree видалено.
5. Увімкнено Pages: `POST repos/ATomchuk/Archive-SvitloSk/pages` з `source={branch:"data", path:"/"}`; дочекалися build `built` (≈42 с).
6. Виправлено скрипт: після preflight `$ErrorActionPreference = 'Continue'`, ненульові коди зовнішніх команд перевіряються явно. Це усуває збій на очікуваному stderr; скрипт готовий для чистих повторних створень (не для повторного запуску на вже наявному репозиторії — він навмисно цього не робить).

## 3. Перевірки після створення

| Перевірка | Результат |
|---|---|
| `gh repo view` | public, default branch `main`, issues on, wiki/projects off, description на місці |
| Topics | 14: `archive`, `data-contract`, `energy`, `github-pages`, `gpv`, `json-schema`, `khmelnytskyi`, `open-data`, `outage-schedules`, `power-outages`, `pwa`, `starokostiantyniv`, `svitlosk`, `ukraine` |
| `git ls-remote origin` | `refs/heads/main`, `refs/heads/data` |
| `gh api repos/.../pages` | `status: built`, `source.branch: data`, `source.path: /`, `https_enforced: true` |
| `https://atomchuk.github.io/Archive-SvitloSk/data/README.md` | HTTP 200 |
| `https://atomchuk.github.io/Archive-SvitloSk/` | HTTP 404 — нормально: лендингу немає, homepage не задано |
| `main` | README/SPEC/ліцензії/community-файли на місці |
| `data` | `.nojekyll`, `.gitattributes`, `data/README.md`; реальних даних немає |

## 4. Що ще не зроблено (наступний етап)

- Реалізація коду, тестів, nightly workflow і публікації `data/index.json` / `data/months/*.json` / `data/status/nightly.json`.
- Після першої публікації — перевірити `https://atomchuk.github.io/Archive-SvitloSk/data/index.json`, SHA і відображення в PWA.
- Увімкнути branch protection для `main` після появи CI; налаштувати Actions default `read`; перевірити, що nightly job має `contents: write` лише для публікації в `data`.
- За бажанням — додати homepage/лендинг; зараз homepage порожній, щоб не вказувати 404-URL.
- Закрити питання ліцензій не потрібно: Q9 прийнято, файли на місці.

## 5. Відтворення / обслуговування

Для нового чистого створення (інший репозиторій/акаунт) використовуйте README та [`07-github-readiness.md`](07-github-readiness.md) §6; скрипт уже виправлено. Повторний `-Execute` на `ATomchuk/Archive-SvitloSk` очікувано завершиться відмовою «already exists» — це захист від перезапису.

Rollback (лише поки немає реальних даних):

```powershell
gh repo delete ATomchuk/Archive-SvitloSk --yes
```

Локальний репозиторій і коміти залишаться; `git remote remove origin` прибере remote.

## 6. Пов’язані документи

- [07. Готовність до створення](07-github-readiness.md) · [README](../README.md) · [SPECIFICATION](../SPECIFICATION.md)
- [Ліцензії: ADR-0009](adr/0009-licensing.md) · [LICENSE](../LICENSE) · [LICENSE-DATA](../LICENSE-DATA) · [NOTICE](../NOTICE)
- [CHANGELOG](../CHANGELOG.md)
