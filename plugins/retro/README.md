# Retro

Review recurring corrections in completed Codex sessions. Start with a single project.

```text
$retro Look at this project only. Find one repeated mistake and suggest a change to my instructions.
```

The [skill](skills/retro/SKILL.md) asks before applying edits. The [reader](skills/retro/scripts/sessions.py) uses Python 3.10+ and reads JSONL files under `$CODEX_HOME/sessions` or `~/.codex/sessions`. By default it lists up to eight completed conversations lasting at least an hour, including pauses.

## Privacy

The default search spans projects. Selected messages become part of the current chat. The project filter checks the recorded working directory and its descendants. It cannot remove unrelated content or secrets from a matching conversation. A task match can select a whole conversation. Use the summary first.

From this plugin directory, list sessions without printing message bodies.

```bash
python3 skills/retro/scripts/sessions.py --project /path/to/project --minutes 0
```

Use `--users` for user messages or `--id UUID` for one complete conversation. Keep the same `--project` filter.
