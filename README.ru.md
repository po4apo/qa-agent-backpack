# QA Agent Backpack

[English](README.md) · Русский

**Pack once. Work anywhere.**

Утилиты для повседневной работы с ИИ-агентами. В маркетплейсе три плагина для Codex. Каждый устанавливается отдельно.

| Плагин | Возможности | Пример запроса |
| --- | --- | --- |
| [Task Context](plugins/task-context/README.md) | Семь скилов для ведения задач, сверки с Git и передачи работы в другой чат | `$task-init Создай задачу import-check для проверки импорта` |
| [Retro](plugins/retro/skills/retro/SKILL.md) | Разбор завершённых сессий и повторяющихся ошибок агента | `$retro Разбери сессии по задаче 42 только в текущем проекте` |
| [Neuroslop](plugins/neuroslop/skills/neuroslop/SKILL.md) | Редактура текста с сохранением фактов, оговорок и авторского голоса | `$neuroslop Убери повторы в предыдущем ответе` |

## Установка

Зарегистрируйте маркетплейс из GitHub через Codex CLI.

```bash
codex plugin marketplace add po4apo/qa-agent-backpack
```

Выполните строки для нужных плагинов.

```bash
codex plugin add task-context@qa-agent-backpack
codex plugin add retro@qa-agent-backpack
codex plugin add neuroslop@qa-agent-backpack
```

Откройте новый чат в своём проекте. Выберите скил в меню `$`. При совпадении имён ориентируйтесь на название плагина.

## Окружение и данные

- Task Context и Retro используют Python 3.10+ без сторонних пакетов. Для сверки состояния Task Context нужен Git 2.31+.
- Task Context хранит записи локально. Переименование вкладок зависит от возможностей клиента.
- Retro читает завершённые диалоги из `$CODEX_HOME/sessions` или `~/.codex/sessions`. По умолчанию выборка охватывает разные проекты. Текст выбранных реплик попадает в текущий чат. Для ограничения укажите проект в запросе. Фильтр `--project` учитывает рабочий каталог сессии и его вложенность, содержимое реплик он не очищает.

## Разработка

Каждый каталог в [plugins](plugins) содержит собственный `.codex-plugin/plugin.json`, папку `skills` и необходимые скрипты. При добавлении плагина зарегистрируйте его в [каталоге маркетплейса](.agents/plugins/marketplace.json). Проверки запускаются из корня репозитория.

```bash
python3 -m unittest discover -s tests -v
```
