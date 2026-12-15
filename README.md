# Claude Code preset

Личный пресет настроек Claude Code: глобальные правила, права доступа, хуки-защита, статус-строка, субагенты и скиллы. Ставится одной командой на любую машину (Linux / macOS / WSL).

## Что внутри

```
global/                    → ставится в ~/.claude (симлинками, обновляется через git pull)
├── CLAUDE.md              глобальные правила поведения Claude во всех проектах
├── settings.json          права, хуки, статус-строка (мёржится с твоим settings.json)
├── statusline.py          две строки: проект, модель, effort, стоимость │ лимиты 5h/7d, токены за неделю
├── hooks/
│   ├── guard-bash.py      всегда спрашивает перед опасными командами и доступом к секретам
│   └── notify.sh          уведомление на рабочий стол, когда Claude ждёт ответа / закончил
├── agents/                субагенты
│   ├── code-reviewer      независимое ревью диффа (только чтение)
│   ├── debugger           поиск первопричины: воспроизвести → гипотезы → фикс → проверка
│   ├── test-writer        тесты в стиле проекта + прогон
│   └── security-auditor   аудит безопасности (только чтение)
└── skills/                скиллы (вызываются /имя или сами по смыслу)
    ├── commit             /commit — логичные коммиты в Conventional Commits + пуш
    ├── tdd                /tdd <задача> — red → green → refactor
    ├── plan               /plan <задача> — исследовать код и написать PLAN.md до кода
    └── handoff            /handoff — сохранить состояние сессии в HANDOFF.md
project-template/          → копируется в проект командой ./install.sh --project
├── CLAUDE.md              шаблон описания проекта
└── .claude/settings.json  общие для команды права проекта
install.sh                 установщик
mcp.sh                     MCP-серверы (вызывается из install.sh)
```

Встроенное в Claude Code не дублируется: `/code-review`, `/simplify`, `/security-review`, `/init`, `/loop`, субагенты Explore и Plan уже есть из коробки.

## Установка на новую машину

```bash
# 1. Claude Code (если ещё нет)
curl -fsSL https://claude.ai/install.sh | bash     # или: npm i -g @anthropic-ai/claude-code
# 2. Пресет
gh auth login                                       # репозиторий приватный
gh repo clone Mordvin41/claude-preset ~/claude-preset
cd ~/claude-preset && ./install.sh
```

Нужны `git` и `python3` (для playwright MCP — ещё Node.js с `npx`). Установщик:
- делает симлинки из `~/.claude` на файлы репозитория (твои собственные агенты/скиллы с другими именами не трогаются);
- объединяет `settings.json`: списки — объединение, твои уже заданные значения (тема, модель и т.п.) сохраняются;
- всё, что перезаписывает, кладёт в `~/.claude/backups/preset-<дата>/`;
- добавляет MCP-серверы (см. ниже).

**Иконки статус-строки** требуют Nerd Font (вариант Mono — иначе иконки обрезаются). Linux:

```bash
mkdir -p ~/.local/share/fonts
curl -fsSL https://github.com/ryanoasis/nerd-fonts/releases/latest/download/FiraCode.tar.xz \
  | tar -xJ -C ~/.local/share/fonts --wildcards 'FiraCodeNerdFontMono-*'
fc-cache -f
```

**Обновление** на всех машинах: `cd ~/claude-preset && git pull` (если менялся `settings.json` — ещё раз `./install.sh`).
**Удаление**: `./install.sh --uninstall`.

## Подключение к проекту

```bash
cd ~/code/my-project
~/claude-preset/install.sh --project
claude
> заполни CLAUDE.md по этому проекту      # или /init
```

Создаёт `CLAUDE.md` и `.claude/settings.json` (существующие не перезаписывает) и добавляет в `.gitignore` личные файлы. `CLAUDE.md` и `.claude/` коммить в репозиторий проекта — это общие правила для всех, кто работает с Claude в проекте.

Где что живёт:

| Файл | Область | В git проекта? |
|---|---|---|
| `~/.claude/CLAUDE.md`, `~/.claude/settings.json` | все проекты, только ты | нет (этот репозиторий) |
| `<проект>/CLAUDE.md`, `<проект>/.claude/settings.json` | проект, вся команда | да |
| `<проект>/CLAUDE.local.md`, `.claude/settings.local.json` | проект, только ты | нет |
| `<проект>/.claude/agents/`, `.claude/skills/` | агенты/скиллы только этого проекта | да |

## MCP

| Сервер | Что даёт | Как вызвать |
|---|---|---|
| **context7** | свежая документация любых библиотек/фреймворков — меньше кода под устаревший API | само по правилу в CLAUDE.md, или «use context7» в запросе |
| **playwright** | реальный браузер: открыть страницу, кликать, заполнять формы, скриншоты, проверить свой фронт | «открой localhost:3000 через playwright и проверь форму логина» |

- Ставятся в user scope (для всех проектов) через `./mcp.sh` (его же вызывает `install.sh`; отдельно — `./install.sh --mcp`). Playwright пропускается, если нет `npx`.
- Ключ context7 не обязателен; для больших лимитов: `CONTEXT7_API_KEY=... ./mcp.sh` (ключ хранится только локально в `~/.claude.json`, в репозиторий не попадает).
- Коннекторы claude.ai (Gmail, Drive, Slack, Notion, Linear, Figma...) подтягиваются из аккаунта автоматически после логина — в пресет их класть не нужно. Авторизовать нужные: `/mcp` → выбрать сервер.
- MCP только для одного проекта: `claude mcp add -s project <имя> ...` — создаст `.mcp.json` в корне, его коммитят, и у всей команды будет этот сервер.
- Управление: `/mcp` внутри сессии (статус, авторизация, список инструментов), `claude mcp list`, `claude mcp remove <имя> -s user`.
- Не ставь MCP «на всякий случай»: инструменты каждого сервера занимают контекст. Для GitHub достаточно `gh` CLI, для файлов и веба — встроенных инструментов.

## Права доступа

| Что | Поведение |
|---|---|
| Чтение: ls, cat, grep, find, git status/diff/log, gh pr/issue view ... | без вопросов |
| `git add / commit / push`, создание веток | без вопросов, Claude решает сам |
| Любые другие команды и правки файлов | спрашивает тебя (стандартное поведение) |
| `push --force*`, `reset --hard`, `clean -f`, `branch -D`, `stash drop`, `rm -rf /~.`, `find -delete/-exec`, `curl \| sh` | всегда спрашивает с пометкой ⚠ — даже если в правах разрешено (хук) |
| `.env`, `*.pem`, `*.key`, `~/.ssh`, `~/.aws` — через Read/Edit или любую shell-команду | спрашивает с пометкой 🔑; по правилам CLAUDE.md Claude вообще не лезет туда без твоей отдельной просьбы |

Чтобы Claude прочитал секрет: прямо попроси («прочитай .env и проверь DATABASE_URL») и подтверди запрос 🔑.
Режим без вопросов на одну сессию (только в песочнице/VM): `claude --dangerously-skip-permissions`.

## Как этим пользоваться эффективно

**Рабочий цикл для задачи**
1. Большая или рискованная задача → `/plan <что сделать>` (или `Shift+Tab` до plan mode). Проверь PLAN.md, поправь, скажи «го».
2. Реализация → обычным текстом, или `/tdd <задача>`, если хочешь через тесты.
3. Проверка → `попроси code-reviewer проверить изменения` или встроенный `/code-review`; для чистки — `/simplify`.
4. Коммиты и пуш Claude делает сам по ходу работы (или явно: `/commit`, `/commit без пуша`).

**Субагенты** работают в своём контексте и возвращают только вывод — основной контекст не засоряется. Вызов просто словами: «используй debugger: падает `pytest tests/test_api.py`», «запусти security-auditor по src/auth». Список и создание своих — `/agents`.

**Контекст** — главный ресурс. `ctx %` появляется в статус-строке с 60% (раньше — `/context`):
- новая несвязанная задача → `/clear`;
- длинная сессия → `/compact` (можно с указанием: `/compact оставь только решения по API`);
- ctx > 70% или конец дня → `/handoff`, затем `/clear` и «продолжи по HANDOFF.md».
- `claude -c` — продолжить последнюю сессию, `claude -r` — выбрать из списка.

**Полезные клавиши и команды**
- `Shift+Tab` — режимы: обычный → auto-accept правок → plan mode.
- `Esc` — прервать; `Esc Esc` — откатиться к предыдущему сообщению (и к коду на тот момент).
- `!команда` — выполнить shell-команду, вывод попадёт в контекст.
- `@путь/к/файлу` — прикрепить файл к сообщению.
- `/memory` — открыть CLAUDE.md для правки; или просто «запомни в CLAUDE.md: ...».
- `/rewind` — откатить разговор и/или код к прошлой точке.
- `/model` — сменить модель, `/config` — настройки, `/permissions` — права, `/hooks` — хуки, `/cost` — расход, `/doctor` — диагностика.
- `/fewer-permission-prompts` — Claude сам предложит разрешения по твоей истории.
- Картинки/скриншоты — перетащить в терминал или `Ctrl+V`.

## Настройка под себя

- **Правила**: `global/CLAUDE.md` (например, язык ответов). Держи его коротким — каждая строка тратит контекст в каждой сессии.
- **Права**: `global/settings.json` → `permissions.allow` / `ask` / `deny`. Правило `Bash(npm test:*)` разрешает команду с любыми аргументами.
- **Свой скилл**: `global/skills/<имя>/SKILL.md` с frontmatter `name` + `description` (по description Claude решает, когда его использовать; `disable-model-invocation: true` — только ручной вызов через `/имя`). `$ARGUMENTS` — текст после команды. После добавления — `./install.sh`.
- **Свой агент**: `global/agents/<имя>.md` с frontmatter `name`, `description`, `tools`, `model`.
- **Свой MCP для всех проектов**: допиши строку `add <имя> ...` в `mcp.sh`.
- **Хук-защита**: добавь паттерн в `DANGER` (или в `SECRETS`) в `global/hooks/guard-bash.py`.

Изменил → `git commit && git push` → на других машинах `git pull`.
