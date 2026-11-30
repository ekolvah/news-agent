# news-agent

Доступ Claude к моему Telegram: готовый MCP-сервер
[chigwell/telegram-mcp](https://github.com/chigwell/telegram-mcp) на приставке Ugoos AM6,
подключённый к Claude как custom connector. Свой сервер не пишем.

## Архитектура

- **Приставка.** chigwell работает в Debian-chroot `/data/debian` рядом с JacRed
  (chroot и boot-хук описаны в `lampa-mediacenter`, развёртывание chigwell — в
  [Эксплуатации](#эксплуатация-chigwell)). Он читает Telegram через MTProto user
  session (каналы, группы, чаты; Р1, Р2): режим `read-only`, белый список чатов, версия
  закреплена, HTTP слушает только `127.0.0.1`.
- **Доступ извне.** Через туннель с аутентификацией. В Claude chigwell подключается как
  custom connector и в приложении на телефоне, и в routine Claude Code.
- **Мониторинг.** Внешний health-check шлёт алерт, если chigwell недоступен.

## Сценарии

Подробно в [docs/scenarios.md](docs/scenarios.md).

| # | Сценарий | Тип |
| --- | --- | --- |
| S1 | Вопрос по Telegram в приложении Claude | диалог |
| S2 | Routine читает Telegram | routine |
| S3 | Подключение и аутентификация | эксплуатация |
| S4 | Приставка недоступна → внешний алерт | эксплуатация |

## Роадмап

У каждого этапа есть критерий готовности, который можно проверить на живой системе.

| Этап | Что | Готово, когда | Сценарии | После |
| --- | --- | --- | --- | --- |
| M0 | Спайки в chroot (armhf): chigwell; туннель + аутентификация + коннектор в приложении и в routine. ADR | chigwell с приставки отвечает и в приложении Claude, и в routine. ADR смержен | S1–S3 | — |
| M1 | Рабочий доступ: развёртывание chigwell только на чтение с проверкой набора инструментов, автозапуск chigwell и туннеля, внешний health-check, проверка поиска | После перезагрузки приставки Claude сам снова видит Telegram. Выключенная приставка даёт алерт. Вопрос за неделю получает ответ со ссылками | S1–S4 | M0 |

## Эксплуатация chigwell

Файлы — в [deploy/](deploy/). На приставке, внутри chroot: venv `/opt/telegram-mcp/venv`,
настройки `/etc/telegram-mcp/telegram-mcp.env` (mode 600, только там), сервис runit
`/etc/sv/telegram-mcp`. `runsvdir` при загрузке запускает `/root/start.d/runsvdir.sh`: его
вызывает хук `99chroot` из `lampa-mediacenter`. Скрипт `run` всегда включает `read-only`,
HTTP на `127.0.0.1:8765` и не стартует без числового белого списка чатов и 64-hex токена.

**Доступ к приставке.** `adb connect 192.168.10.5:5555` (подробности об устройстве — в
`docs/device-ugoos-am6.md` репозитория Lampa). Команда в chroot:
`adb shell "su -c '/system/bin/sh /data/local/tmp/chroot-debian.sh -c \"<команда>\"'"` —
скрипт запускает `bash "$@"`, поэтому без `-c` аргумент читается как bash-скрипт, и бинарник
вроде `sv` падает с `cannot execute binary file`. Из Git Bash
к `adb` добавлять `MSYS_NO_PATHCONV=1`, а `adb push` передавать локальный путь вида `C:/…`.

**Установка и обновление.** Из корня репозитория:

```sh
adb shell rm -rf /data/local/tmp/telegram-mcp-deploy
adb push deploy /data/local/tmp/telegram-mcp-deploy
adb shell "su -c 'rm -rf /data/debian/root/telegram-mcp-deploy && cp -r /data/local/tmp/telegram-mcp-deploy /data/debian/root/ && /system/bin/sh /data/local/tmp/chroot-debian.sh /root/telegram-mcp-deploy/install.sh'"
```

Первая установка кладёт env-файл из шаблона: заполнить его на приставке (токен —
`openssl rand -hex 32`, чаты белого списка — числовые id через запятую, у каналов вида
`-100…`), затем `sv restart /etc/service/telegram-mcp`. Значение белого списка — в одинарных
кавычках; новый чат дописывается перед закрывающей. Id чата, которого ещё нет в списке,
коннектор называет в отказе: `Access to chat '<id>' is restricted…`.

**Логи и состояние.** В chroot: `tail -f /var/log/telegram-mcp/telegram-mcp/current`,
`sv status /etc/service/telegram-mcp`. Отказ старта — строка `ERROR:` с именем настройки.
Запуск `runsvdir` при загрузке — строка `runsvdir rc=…` в `/data/local/tmp/chroot-boot.log`.

**Смена версии chigwell** — отдельным PR:

1. На приставке поставить новый коммит в чистый venv без `-c constraints.txt`.
2. `pip freeze` без строки самого chigwell сохранить в `deploy/constraints.txt` под первой
   строкой `# ref: <40-hex SHA>`.
3. Запустить его в `read-only` и сохранить имена из `tools/list` в
   `deploy/read-only-tools.txt` под той же строкой `# ref:`. Проверить каждое имя: ни одно не
   отправляет, не правит, не удаляет, не вступает в чаты и не отмечает прочитанным.
4. `python -m pytest tests/test_pin.py`, после мержа — установка заново.

**Перевыпуск сессии** (утечка, смена аккаунта, `not authorized` в логе): в Telegram →
Настройки → Устройства завершить сеанс chigwell; в интерактивном chroot (`adb shell -t`)
выполнить `set -a; . /etc/telegram-mcp/telegram-mcp.env; set +a;
/opt/telegram-mcp/venv/bin/telegram-mcp-generate-session --qr` и отсканировать QR приложением
Telegram (пароль 2FA, если есть, вводится там же); напечатанную строку
`TELEGRAM_SESSION_STRING=…` записать в env-файл, `sv restart /etc/service/telegram-mcp`.

**Откат.** В chroot: `sv down /etc/service/telegram-mcp`, удалить `/etc/service/telegram-mcp`
и `/root/start.d/runsvdir.sh`, завершить сеанс chigwell в Telegram. JacRed и другие сервисы
`start.d` это не затрагивает.

## Безопасность

- **Только чтение.** Инструменты записи chigwell скрыты (`read-only`), чаты ограничены
  белым списком.
- **Сессия Telegram.** MTProto user session даёт полный доступ к моему аккаунту, и
  процесс chigwell держит её целиком: `read-only` лишь прячет инструменты записи. Поэтому
  сессия лежит только на приставке, chigwell слушает только `127.0.0.1`, а список его
  инструментов проверен поимённо для закреплённой версии. Ставится он из GitHub по
  закреплённому коммиту: пакет `telegram-mcp` на PyPI — другой проект.
- **Недоверенный ввод.** Посты и сообщения чатов считаются недоверенным вводом. Пока
  инструменты только читают, инъекция может лишь утащить прочитанное через другой
  коннектор. Поэтому в routines рядом с chigwell подключаются только нужные коннекторы.
