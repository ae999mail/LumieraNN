---
name: deploy-lumiera
description: Разворачивает копию проекта Lumiera — локально в Docker для разработки или на своём хостинге с другим доменом. Использовать, когда нужно поднять такой же сайт с нуля, сделать staging, восстановить проект у коллеги или передать его в работу.
---

# Lumiera: развернуть проект у себя

Скилл описывает два сценария. Оба приводят к одному результату: рабочая копия
сайта с темой `lumiera`, страницами, меню, формами и каталогом картин.

- **A. Локальная среда** — Docker на компьютере, адрес `http://localhost:8080`.
  Для разработки и правок без боевого хостинга.
- **B. Свой хостинг** — новый домен, FTPS и MySQL. Для staging или отдельной
  копии сайта.

Перед началом прочитайте раздел «Секреты»: боевые пароли и токены нельзя
переносить в копию.

## Что понадобится

- Копия папки проекта LumieraNN целиком, включая:
  - `build/wp-content/themes/lumiera` — тема;
  - `build/wp-content/mu-plugins` — CPT, безопасность, установщик;
  - `build/real/images` — изображения работ из снимка и фактура;
  - `downloads/contact-form-7.6.2.6.zip` — плагин форм;
  - `.claude/skills/deploy-lumiera` — этот скилл.

Проект также опубликован открыто: `github.com/ae999mail/LumieraNN` (git-клон
подходит как источник). Но в клоне, в отличие от рабочей папки, **нет**
`build/wp-content/mu-plugins/lumiera-bootstrap.php` — установщик содержит
живой токен и в репозиторий не выкладывается. Скопируйте этот файл из рабочей
копии проекта перед сценарием A (шаг A4) или B (`deploy_ftp.py`): без него
не создаются страницы, меню и формы, а `tools/wp_action.py` не работает.
- Python 3.10+ (`Pillow` нужен только для `tools/make_favicon.py` и
  `tools/place_paintings.py`).
- Node.js — только для `tools/lint_theme.js` (необязательно).
- Для сценария A: Docker Desktop с `docker compose`.
- Для сценария B: домен, HTTPS, MySQL, установленный WordPress и FTPS-доступ
  (только FTPS, обычный FTP может быть запрещён).

## Секреты

В проекте лежат боевые доступы `.env/wordpress_lumierann.txt`, `.env/ftp_lumierann.txt`
и токен установщика `.env/bootstrap_token.txt`; токены MCP и Telegram — в
`.mcp.json`. **Не копируйте их коллегам и не заливайте в
репозиторий.** `prepare_fork.py` намеренно не переносит `.env`, `.mcp.json`
и служебные каталоги и создаёт шаблоны с заполнителями. Свой хостинг использует собственные пароль
администратора, БД и FTP. Токен `lumiera_bootstrap` тоже генерируется заново.

Единственное исключение — изображения картин: они часть проекта и нужны для
каталога.

## Быстрый план

1. Скопировать проект (или подготовить форк скриптом).
2. Поднять WordPress и подключить тему/mu-плагины.
3. Выполнить установщик Lumiera — он создаёт страницы, меню и формы.
4. Импортировать каталог из снимка `catalog_snapshot.json`.
5. Настроить контакты, проверить сайт и закрыть установщик.

---

## A. Локальная среда (Docker)

### A1. Скопируйте compose-файл в корень проекта

Из корня проекта:

```powershell
Copy-Item .claude\skills\deploy-lumiera\assets\docker-compose.yml .
```

`docker-compose.yml` должен лежать рядом с `build/`, `tools/` и `.claude/` —
иначе относительные пути к теме не найдутся.

### A2. Запустите контейнеры

```powershell
docker compose up -d
```

Дождитесь, пока `http://localhost:8080` начнёт отвечать (первый запуск
распаковывает ядро WordPress в volume, это занимает до минуты).

**Если проект лежит на виртуальном диске Google Drive (`G:`):** Docker Desktop
может показывать смонтированные каталоги пустыми. В этом случае используйте
launcher — он копирует изменённые runtime-файлы в `%TEMP%\lumiera-docker` на
NTFS и сохраняет те же Docker-тома:

```powershell
python tools/docker_local.py up -d
```

Во всех следующих командах сценария A заменяйте `docker compose` на
`python tools/docker_local.py`, например:
`python tools/docker_local.py run --rm wpcli core version`.
Исходники остаются в основной папке; launcher синхронизирует их при каждом
запуске. Временную копию в `%TEMP%` не редактируйте.

### A3. Установите WordPress и языковые настройки

```powershell
docker compose run --rm wpcli core install --url=http://localhost:8080 --title="Lumiera" --admin_user=admin --admin_password=local-admin --admin_email=admin@example.org --skip-email
docker compose run --rm wpcli core update --version=7.1.5 --locale=ru_RU --force
docker compose run --rm wpcli language core install ru_RU --activate
```

Если `core update` не находит 7.1.5, скачайте архив `WordPress-7.1.5-ru_RU.zip`
с ru.wordpress.org в `downloads/` и выполните:

```powershell
docker compose run --rm wpcli core update /downloads/WordPress-7.1.5-ru_RU.zip --force
```

Версия ядра важна для точного совпадения с боевым сайтом; для правок темы
подойдёт и версия из Docker-образа.

### A4. Плагин форм, тема и установщик Lumiera

```powershell
docker compose run --rm wpcli plugin install /downloads/contact-form-7.6.2.6.zip --activate --force
docker compose run --rm wpcli theme activate lumiera
docker compose run --rm wpcli eval 'lumiera_bootstrap_setup();'
```

`lumiera_bootstrap_setup()` создаёт страницы «О художнике», «Заказ портрета»,
«Контакты», «Политика конфиденциальности», меню, три формы Contact Form 7,
включает ЧПУ и назначает главную страницу. Адрес сайта он берёт из текущих
настроек WordPress, поэтому `localhost` остаётся `localhost`.

Затем включите постоянные ссылки:

```powershell
docker compose run --rm wpcli rewrite structure '/%postname%/' --hard
docker compose run --rm wpcli rewrite flush --hard
```

### A5. Импортируйте каталог

```powershell
python .claude/skills/deploy-lumiera/scripts/import_catalog.py --site http://localhost:8080 --user admin --password local-admin
```

Скрипт создаёт 5 серий и 5 техник, загружает изображения всех работ из снимка
(сейчас 40) из `build/real/images`, создаёт работы с паспортными полями и заменяет тексты
страниц на актуальные. Повторный запуск пропускает уже созданные работы; флаг
`--update` обновляет существующие работы. **Содержимое страниц из снимка
применяется при каждом запуске, даже без `--update`**: ручные правки этих
страниц на сайте будут перезаписаны.

Проверка перед запуском без сети:

```powershell
python .claude/skills/deploy-lumiera/scripts/import_catalog.py --dry-run
```

### A6. Вход и проверка

- Сайт: `http://localhost:8080`
- Админка: `http://localhost:8080/wp-admin/` — `admin` / `local-admin`
- Галерея: `http://localhost:8080/raboty/` — все работы из снимка (сейчас 40), фильтры по сериям и техникам.
- Формы: `http://localhost:8080/zakaz-portreta/` и `/kontakty/`.

Тема и mu-плагины смонтированы из `build/`, поэтому правки видны сразу.
При запуске через `docker_local.py` выполните после правок
`python tools/docker_local.py ps`: launcher синхронизирует их с NTFS-копией.
Чтобы сбросить базу и начать заново: `docker compose down -v`, затем повторите
A2–A5. **Эта команда безвозвратно удаляет локальные Docker-тома с базой и
файлами WordPress**; предварительно экспортируйте всё, что нужно сохранить.

Контакты, тексты главной и переключатель «Временно скрыть формы заявок» —
в **Внешний вид → Настроить**.

---

## B. Свой хостинг

### B0. Подготовьте копию проекта для нового домена

Не работайте в исходной папке: скрипт перепишет домен, токен и почту.

```powershell
python .claude/skills/deploy-lumiera/scripts/prepare_fork.py --site https://example.org --admin-email you@example.org --target ..\lumiera-example
```

Скрипт:

- копирует проект без `.env`, `node_modules` и служебных каталогов;
- заменяет `https://lumierann.ru` на новый домен в `tools/`, теме, mu-плагине,
  снимке каталога и скилле `ai-news-to-social`, чтобы форк не публиковал на
  боевой сайт;
- генерирует новый `lumiera_bootstrap`-токен;
- подставляет вашу почту вместо `marina@` и `webmaster@`;
- создаёт шаблоны `.env/wordpress_lumierann.txt` и `.env/ftp_lumierann.txt`.

Флаг `--in-place` правит текущую папку, но не перезаписывает существующие
`.env`. Домен `lumierann.ru` без `--force` скрипт отклоняет.

### B1. Подготовьте хостинг

1. Создайте сайт и домен, выпустите HTTPS-сертификат.
2. Создайте базу MySQL и пользователя.
3. Установите WordPress (панель хостинга, версия 7.x; точную 7.1.5 поставим
   действием `core`).
4. Создайте FTP/FTPS-пользователя с доступом к корню WordPress.
5. Заполните в копии проекта:
   - `.env/wordpress_lumierann.txt` — логин и пароль администратора, имя и
     пароль БД;
   - `.env/ftp_lumierann.txt` — сервер, логин и пароль FTPS.

Формат файлов важен: скрипты читают строки `логин - …`, `пароль - …`,
`FTP server`, `User`, `Password`.

### B2. Залейте тему, плагин и установщик

```powershell
python tools/deploy_ftp.py --with-harden
```

Команда собирает `lumiera-theme.zip`, заливает его, Contact Form 7, архив ядра
(если он есть в `downloads/`) и mu-плагины в `wp-content/mu-plugins`.

### B3. Выполните действия установщика по порядку

```powershell
python tools/wp_action.py prep
python tools/wp_action.py unzip
python tools/wp_action.py core
python tools/wp_action.py upgrade_db
python tools/wp_action.py setup
python tools/wp_action.py permalinks
```

Что делает каждый шаг:

| Действие | Результат |
|---|---|
| `prep` | локаль ru_RU, часовой пояс, noindex, закрытые комментарии; адрес сайта сохраняется текущий |
| `unzip` | распаковывает тему и Contact Form 7 из `wp-content/uploads/lumiera-deploy` |
| `core` | обновляет ядро до 7.1.5 через API WordPress |
| `core_manual` | то же из архива, если API недоступен (архив нужен в `downloads/`) |
| `upgrade_db` | обновляет схему БД после смены ядра |
| `setup` | активирует тему и CF7, создаёт страницы, меню, формы, главную |
| `permalinks` | включает ЧПУ `/%postname%/` |

Если `core` возвращает ошибку, положите `wordpress-7.1.5-ru_RU.zip` в
`downloads/`, снова выполните `python tools/deploy_ftp.py` и затем
`python tools/wp_action.py core_manual`.

### B4. Перенесите контент

```powershell
python .claude/skills/deploy-lumiera/scripts/import_catalog.py --site https://example.org
```

Скрипт использует логин/пароль из `.env` и переносит:

- 5 серий и 5 техник;
- все работы из снимка (сейчас 40) с названиями, слагами, датами, сериями,
  техниками и паспортными полями (год, размеры, цена, статус, оформление,
  избранное);
- тексты страниц «О художнике», «Заказ портрета», «Контакты», «Политика
  конфиденциальности» и картинку-фактуру на странице «О художнике».

Добавьте `--dry-run`, чтобы проверить наличие изображений без обращений к сайту.
Как и в сценарии A, содержимое существующих страниц перезаписывается снимком
при каждом запуске; существующие работы обновляются только с `--update`.

### B5. Почта и контакты

```powershell
python tools/set_email.py you@example.org
python tools/set_contacts.py --phone "+7 999 000-00-00" --telegram https://t.me/yourname --vk https://vk.com/yourgroup
```

`set_email` меняет `admin_email`, настройку темы и получателей всех форм.
`set_contacts` заполняет телефон, Telegram и ВК в кастомайзере; передайте хотя
бы одно значение. Если соцсетей пока нет, оставьте только телефон.

### B6. Завершение

1. Проверьте сайт по чек-листу ниже.
2. Сгенерируйте фавикон (по желанию):

   ```powershell
   python tools/make_favicon.py
   ```

   Залейте `build/favicons/` в корень сайта по FTP и установите Site Icon в
   **Настройки → Общие** (или через медиабиблиотеку).

3. Удалите установщик и служебные архивы:

   ```powershell
   python tools/wp_action.py cleanup
   ```

4. Усильте `wp-config.php` (после того как убедились, что HTTPS работает):

   ```powershell
   python tools/harden_wpconfig.py
   ```

   Скрипт перегенерирует соли, включит `FORCE_SSL_ADMIN`,
   `DISALLOW_FILE_MODS`, `DISALLOW_FILE_EDIT` и сохранит резервную копию в
   `.env/wp-config.current.php`. После этого темы и плагины меняются только по
   FTP.

5. Настройте SPF/DKIM/DMARC у хостера и проверьте доставку писем.

> Если нужен побайтовый клон с базой (например, чтобы сохранить все правки
> настроек), вместо шагов B3–B4 можно сделать дамп БД на старом сайте,
> импортировать его на новом, скопировать `wp-content/uploads` и заменить
> `siteurl`/`home` в таблице `wp_options`. Тогда `setup` и импорт каталога не
> нужны. Минус — переносятся и боевые данные, поэтому для публичной копии
> предпочтителен путь B3–B4.

---

## Проверка после развёртывания

Выполните на новом сайте:

1. `python tools/wp_action.py report` (пока установщик не удалён) — должно быть
   `artworks: N`, где `N` — число работ в `catalog_snapshot.json` (сейчас 40),
   `theme: Lumiera`, `permalinks: /%postname%/`, `blog_public: 0`.
2. Главная открывается, в галерее то же число карточек, что в снимке, работают
   фильтры серий и техник.
3. `/zakaz-portreta/` и `/kontakty/` показывают формы (если не включён режим
   «Временно скрыть формы заявок»).
4. Ссылки на работы открываются, лайтбокс и кнопка «Запросить эту работу»
   работают.
5. В исходном коде страниц нет `lumierann.ru`:

   ```powershell
   curl.exe -s https://example.org/ | Select-String "lumierann.ru"
   ```

6. `robots.txt` и meta-robots закрывают индексацию, пока сайт не готов к
   запуску (`blog_public = 0`).
7. Тестовая заявка через форму доходит до указанной почты. Тест удобно слать
   через `python tools/test_form.py` — он сам подставляет скрытые поля и
   anti-spam-токен; не запускайте его чаще 5 раз в 15 минут.

## Если что-то пошло не так

- **«Call to undefined function lumiera_bootstrap_setup()»** или «Не удалось
  войти» для `wp_action.py` — в копии нет `lumiera-bootstrap.php` (файл не
  публикуется, см. «Что понадобится») либо токен в `.env/bootstrap_token.txt`
  не совпадает с mu-плагином. Скопируйте файл из рабочей копии проекта.
- **`Не удалось войти`** — проверьте логин/пароль в `.env`; WordPress мог
  сменить пароль после hardening. Указывайте актуальный.
- **HTTP 415 от Contact Form 7** — форма принимает только
  `multipart/form-data`; `tools/test_form.py` уже это делает.
- **Соединения сбрасываются после серии запросов** — сработал fail2ban.
  Подождите 4–5 минут; скрипты сами выдерживают паузу 0.8 с.
- **Тема не появилась** — проверьте, что `unzip` выполнен после
  `deploy_ftp.py`, а `setup` — после `unzip`.
- **ЧПУ дают 404** — включите в панели хостинга схему «Nginx + Apache» и
  повторите `permalinks`; для Docker — `rewrite structure ... --hard`.
- **`core` не находит обновление** — используйте `core_manual` с архивом в
  `downloads/`.
- **Формы не видны** — в кастомайзере снимите галочку «Временно скрыть формы
  заявок» (`lumiera_forms_paused`).
- **`DISALLOW_FILE_MODS` мешает установке плагина** — ставьте плагины по FTP
  или временно уберите константу из `wp-config.php`.

## Обновление снимка каталога

Снимок `scripts/catalog_snapshot.json` — это содержимое каталога и страниц на
момент экспорта. Если на сайте появились новые работы, изменились тексты или
паспортные данные, обновите снимок:

```powershell
python .claude/skills/deploy-lumiera/scripts/export_catalog.py
```

Скрипт читает сайт из `.env` (по умолчанию — боевой) и перезаписывает
`catalog_snapshot.json`. Перед запуском сохраните копию снимка, если старая
версия ещё нужна. Экспорт сохраняет в JSON только **имена** изображений и не
скачивает файлы: изображения новых работ нужно отдельно положить в
`build/real/images` под именами из поля `image`. Затем проверьте комплектность
через `import_catalog.py --dry-run`.

В новой копии запустите `import_catalog.py`; уже существующие работы он
пропустит, а с `--update` обновит. Содержимое страниц применяется из снимка
при каждом запуске.

## Что где лежит

```
.claude/skills/deploy-lumiera/
  skill.md                     этот файл
  assets/docker-compose.yml    локальная среда
  scripts/prepare_fork.py      копия проекта под новый домен
  scripts/wp_client.py         REST-клиент (cookie + nonce)
  scripts/export_catalog.py    сайт → catalog_snapshot.json
  scripts/import_catalog.py    catalog_snapshot.json → новый сайт
  scripts/catalog_snapshot.json

tools/
  docker_local.py              запуск Docker с Google Drive через NTFS-копию
  deploy_ftp.py                тема, CF7, mu-плагины по FTPS
  wp_action.py                 действия установщика
  harden_wpconfig.py           соли и защитные константы
  set_email.py                 почта и получатели форм
  set_contacts.py              телефон, Telegram, ВК
  test_form.py                 проверка доставки формы
  make_favicon.py              набор иконок
  lint_theme.js                проверка PHP темы

build/wp-content/themes/lumiera    тема
build/wp-content/mu-plugins        CPT, безопасность, установщик
build/real/images                  изображения каталога
downloads/contact-form-7.6.2.6.zip плагин форм
```

## Чего в снимке нет

Переносятся тема, страницы, меню, формы, работы и их паспортные данные.
Не переносятся автоматически:

- записи «Культурного дневника» — `export_catalog.py` их не экспортирует;
  для переноса нужно отдельно расширить экспорт/импорт или перенести записи
  штатными инструментами WordPress;
- произвольные виджеты, плагины и правки меню вне установщика;
- боевые `.env`, токены, соцсети и почтовые ящики;
- настройки DNS, SSL и почтовых записей — они делаются у хостинга.

Если чего-то не хватает, сначала проверьте, описано ли это в `setup` или
снимке; не копируйте боевую базу, пока не уверены, что в ней нет чужих
персональных данных.
