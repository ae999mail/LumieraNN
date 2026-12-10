# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Что это за проект

Рабочий комплект сайта художницы **lumierann.ru** (WordPress 7.1.5 ru_RU, бренд «Lumiera», художница Марина Еремина). Рабочая папка с исходниками сайта, скриптами его обслуживания и конвейером публикаций в соцсети; внутри git-репозиторий, публикуемый в открытый GitHub `ae999mail/LumieraNN` (секреты не попадают — см. `.gitignore`). Каталог синхронизируется Google Drive; путь `G:\Мой диск\AIWork\LumieraNN` одинаков на всех машинах — работать только с одной машины одновременно.

- Сайт боевой; до запуска закрыт от индексации (`blog_public=0`), заявочные формы сейчас скрыты (`lumiera_forms_paused`).
- Каталог работ — CPT `artwork` (таксономии `series`, `technique`, REST base `/serii/` и `/techniques/`), архив фактически на `/raboty/` (не `/galereya/`).
- Раздел новостей — CPT `exhibition`, публично называется «Культурный дневник» (`/kulturnyj-dnevnik/`, REST base `exhibitions` сохранён для совместимости).
- Актуальное рабочее состояние с датами и граблями — в `.claude/memory/*.md` (индекс `MEMORY.md` грузится автоматически; там же доступны логины/пароли и история решений).

## Карта каталогов

- `build/wp-content/themes/lumiera` — файлы боевой темы, локальная копия зеркалит сервер (`inc/` — PHP-логика, `template-parts/`, `page-templates/`, `assets/`).
- `build/wp-content/mu-plugins/` — `lumiera-core.php` (CPT и мета), `lumiera-harden.php` (безопасность), `lumiera-bootstrap.php` (эндпоинт разовых действий по токену; публично не публикуется из-за живого токена).
- `build/real/images/` — изображения работ для снимка/клонов; исходники картин лежат вне проекта, в `G:\Мой диск\Картины` (манифест — `tools/paintings_manifest.json`).
- `tools/` — вся автоматизация (Python и Node); логин/пароли — в `.env/` (wp-admin, FTPS, Telegram, VK; в копии проекта не переносятся), токены MCP — в `.mcp.json`.
- `posts/` — JSON-карточки новостей `YYYY-MM-DD_slug.json` + картинки в `posts/assets/<slug>/`.
- `.claude/skills/deploy-lumiera/` — развёртывание копий сайта, снимок каталога `catalog_snapshot.json`.

## Изменение боевого сайта

Доступ к файлам по FTPS (креды в `.env/ftp_lumierann.txt`); `DISALLOW_FILE_MODS=true` — через админку файлы менять нельзя, только FTP.

- Точечная выгрузка файла: `python -I tools/upload_theme_file.py`.
- Пакет (тема zip + CF7 + mu-плагины + ядро из `downloads/`): `python -I tools/deploy_ftp.py --with-harden`.
- Разовые изменения БД — через bootstrap: `case` в `build/wp-content/mu-plugins/lumiera-bootstrap.php`, затем `python -I tools/wp_action.py <action>`. Готовые действия: `ping, prep, unzip, core, core_manual, upgrade_db, core_rollback, setup, permalinks, culture_section, plain, rotate_admin, set_email, set_contacts, forms_pause, forms_resume, report, cleanup`.

⚠️ Сервер режет серии HTTP-запросов (fail2ban): после ~40 быстрых подряд соединения сбрасываются на 4–5 минут. Скрипты держат паузу 0.8 с — не запускать их параллельно и не гонять циклом без пауз.

Contact Form 7 REST принимает только `multipart/form-data` (415 на form-urlencoded/JSON); тест форм — `python -I tools/test_form.py` (не чаще 5 раз за 15 минут).

## Локальная копия (Docker)

Проект на Google Drive, Docker Desktop монтирует `G:` пустым — поэтому launcher, синхронизирующий runtime в `%TEMP%\lumiera-docker`:

```powershell
python tools/docker_local.py up -d      # http://localhost:8080, admin/local-admin
python tools/docker_local.py run --rm wpcli <команда>
```

Импорт каталога и текстов страниц: `python -I .claude/skills/deploy-lumiera/scripts/import_catalog.py --site http://localhost:8080 --user admin --password local-admin`. Тема и mu-плагины монтируются из `build/` — правки видны сразу; после правок `python tools/docker_local.py ps` для синхронизации в NTFS-копию. `docker compose down -v` стирает локальные тома WordPress.

## Конвейер контента (новости)

Скилл **ai-news-to-social**: проверка через агента `researcher` → карточка `posts/YYYY-MM-DD_slug.json` → запись «Культурного дневника» → Telegram и VK. Режим по умолчанию — черновик; публикация записи и соцпостов — только по явной команде пользователя, опубликованную запись не переводить обратно в черновик.

- Создание/обновление записи: `python -I tools/publish_culture_news.py --draft posts/....json --image-file ... --status draft` (сначала `--dry-run`).
- Соцсети через MCP `content-factory` (preview → publish): передавать только тексты из JSON и `media.public_url` с `https://lumierann.ru/`; сайт — источник ссылок для соцпостов.
- Фото/видео в Telegram — только multipart-загрузкой: `tools/telegram_send_photo.py`, `telegram_send_video.py` (по URL Telegram картинку не берёт, `api.telegram.org` нестабилен).

ВКонтакте (алгоритм с 09.12.2026): текст поста — через MCP `content-factory` (канал `vk`, токен сообщества); любую картинку к посту прикреплять через MCP `playwright` (`--browser msedge`, Chrome в системе нет; админ-сессия ВК в профиле Edge): открыть пост на стене группы → «…» → «Редактировать» → «Фото/Видео» → файл из проекта (`posts/assets/<slug>/`, `build/real/images`; латинское имя, file-chooser ограничен корнем проекта) → сохранить; при сбое — фото отдельным комментарием. Каталог картин в ВК не ведём — основной каталог на сайте. API-загрузка `vk_attach_photo.py`/`vk_upload_video.py` не работает: у VK ID-юзер-токена нет права `photos` (выдаёт только поддержка ВК, письмо отправлено 08.12.2026 — devsupport@corp.vk.com). `wall.edit`/`wall.delete`/`wall.get` с групповым токеном — error 27: правка и удаление постов, чтение стены — только в веб-интерфейсе. Юзер-токен живёт ~1 час (`python -I vk_user_token.py refresh`), иногда отдаёт error 5 «another ip» — обновить и повторить. MCP `vk-mcp` нестабилен; если использовать — всегда передавать `v: "5.199"`.

## Проверки

- PHP-синтаксис темы: `node tools/lint_theme.js` (php-parser локальный, `tools/node_modules`).
- Состояние сайта: `python -I tools/wp_action.py report` (пока bootstrap не удалён с сервера).

## Снимок каталога

После изменений работ на боевом сайте обновлять снимок для клонов: `python -I .claude/skills/deploy-lumiera/scripts/export_catalog.py` (перезаписывает `catalog_snapshot.json`; файлы новых картинок кладутся руками в `build/real/images`). Развёртывание копий (локальный Docker или свой домен) — скилл **deploy-lumiera**.

## Особенности окружения

- Windows, PowerShell; пути с кириллицей и пробелами — в кавычках; Python-скрипты запускать как `python -I`.
- Память сессий хранится в проекте `.claude/memory/` (junction в профиль `~/.claude/projects/...`). Если в сессии память выглядит пустой — проверить, что Drive смонтирован, и что `memory` — ещё junction.
- История сессий хранится только локально на каждом компьютере (`*.jsonl` в профиле `~/.claude/projects/...`). Синхронизация в `sessions/` на Drive отключена и удалена 10.12.2026 по решению пользователя (хуки SessionStart/SessionEnd убраны из `.claude/settings.json`) — не восстанавливать её без явной просьбы. `tools/sync_sessions.py` остался, но без флага `--enable` ничего не синхронизирует.
