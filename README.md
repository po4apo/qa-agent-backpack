# 🎒 QA Agent Backpack

English · [Русский](README.ru.md)

**Pack once. Work anywhere.**

Three independent Codex plugins for picking up unfinished work, reviewing past sessions and editing prose. The skill instructions and task templates in this release are in Russian.

## Install

Use a Codex CLI with the `codex plugin` command. Register the marketplace once.

```bash
codex plugin marketplace add po4apo/qa-agent-backpack
```

Run the lines for the plugins you want.

```bash
codex plugin add task-context@qa-agent-backpack
codex plugin add retro@qa-agent-backpack
codex plugin add neuroslop@qa-agent-backpack
```

Open a new chat in your project and select a skill from the `$` menu.

| Plugin | Try it |
| --- | --- |
| [Task Context](plugins/task-context/README.md) | `$task-init Create a task called cache-fix to investigate stale search results.` |
| [Retro](plugins/retro/README.md) | `$retro Review completed sessions for this project only. Which corrections did I repeat?` |
| [Neuroslop](plugins/neuroslop/README.md) | `$neuroslop Tighten the previous answer. Keep all dates and caveats.` |

## Data and requirements

- **Task Context** uses local Markdown records. Inside a repository the default location is under the common Git directory, shared by worktrees. Elsewhere it uses `.task-context/`. Set `TASK_CONTEXT_HOME` to choose another location. Git checks require Git 2.31+. Chat renaming depends on the client.
- **Retro** reads local Codex sessions. By default it searches across projects. Selected messages enter the current chat. Specify a project to limit the search. Review the [privacy notes](plugins/retro/README.md) before using it with sensitive work.
- **Task Context** and **Retro** require Python 3.10+ and use only the standard library. **Neuroslop** has no runtime dependencies.

## Development

Each plugin has a manifest and its own skills under [plugins](plugins). Register new entries in the [marketplace catalog](.agents/plugins/marketplace.json). Run tests from the repository root.

```bash
python3 -m unittest discover -s tests -v
```

[MIT license](LICENSE)
