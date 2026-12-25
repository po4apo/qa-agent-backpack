"""Выборка диалогов Codex для ретро. Только чтение, вывод в stdout."""

import argparse
import json
import os
import re
from datetime import date, datetime
from pathlib import Path


SERVICE_PREFIXES = (
    "# AGENTS.md instructions", "<environment_context>", "<turn_aborted>",
    "<subagent_notification>", "<skill>", "<paseo-system ", "[REDACTED",
)


def read_session(path, project):
    messages = []
    complete = False
    with path.open(encoding="utf-8") as stream:
        meta = json.loads(stream.readline())["payload"]
        if project:
            cwd = meta.get("cwd")
            if not cwd or not Path(cwd).resolve().is_relative_to(project):
                return
        source = meta.get("source")
        if isinstance(source, dict) and "subagent" in source:
            return
        if meta["id"] == os.getenv("CODEX_THREAD_ID"):
            return
        for line in stream:
            if not any(marker in line for marker in ('"message"', '"task_started"', '"task_complete"', '"turn_aborted"')):
                continue
            item = json.loads(line)
            payload = item["payload"]
            kind = payload.get("type")
            if item["type"] == "event_msg":
                if kind in ("task_started", "task_complete", "turn_aborted"):
                    complete = kind == "task_complete"
                continue
            if item["type"] != "response_item" or kind != "message":
                continue
            role = payload.get("role")
            if role not in ("user", "assistant"):
                continue
            blocks = (c.get("text", "").strip() for c in payload["content"])
            text = "\n".join(b for b in blocks if b and not b.startswith(SERVICE_PREFIXES))
            if not text:
                continue
            if not messages and role != "user":
                continue
            time = datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00")).astimezone()
            messages.append((time, role, text))
    if complete and messages:
        return meta["id"], messages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="Каталог проекта с подкаталогами")
    parser.add_argument("--since", type=date.fromisoformat, default=date.min)
    parser.add_argument("--until", type=date.fromisoformat, default=date.max)
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--minutes", type=int)
    parser.add_argument("--task", help="Номер или фраза в диалоге")
    parser.add_argument("--users", action="store_true", help="Показать реплики пользователя")
    parser.add_argument("--id", help="Показать диалог целиком по UUID")
    args = parser.parse_args()
    project = args.project.expanduser().resolve() if args.project else None
    if args.task is not None and not args.task.strip().lstrip("#").strip():
        parser.error("Укажите номер или фразу")
    if args.minutes is None:
        args.minutes = 0 if args.task or args.since != date.min or args.until != date.max else 60
    if args.limit < 1 or args.minutes < 0 or args.since > args.until:
        parser.error("Проверьте период, лимит и длительность")
    task = (args.task or "").lstrip("#")
    pattern = re.compile(r"(?<!\d)" + re.escape(task) + r"(?!\d)" if task.isdigit()
                         else re.escape(task), re.I)
    root = Path(os.getenv("CODEX_HOME", Path.home() / ".codex")) / "sessions"
    rows = []
    skipped = 0
    for path in root.rglob("*.jsonl"):
        if args.id and not path.name.endswith(f"{args.id}.jsonl"):
            continue
        try:
            session = read_session(path, project)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            skipped += 1
            continue
        if not session:
            continue
        uid, messages = session
        end = messages[-1][0]
        minutes = int((end - messages[0][0]).total_seconds() // 60)
        users = [text for _, role, text in messages if role == "user"]
        if args.id:
            if uid != args.id:
                continue
        elif (not args.since <= end.date() <= args.until or minutes < args.minutes
              or not any(pattern.search(text) for _, _, text in messages)):
            continue
        rows.append((end, uid, minutes, len(users), messages))
    if skipped:
        print(f"Не удалось прочитать файлов: {skipped}")
    if not rows:
        print(f"Подходящих завершённых сессий нет в {root}")
    for end, uid, minutes, count, messages in sorted(rows, reverse=True)[:args.limit]:
        print(f"{end:%Y-%m-%d %H:%M}  {uid}  {minutes} мин  реплик пользователя: {count}")
        if args.users or args.id:
            for time, role, text in messages:
                if args.id or role == "user":
                    print(f"{time:%H:%M} {role}> {text}")


if __name__ == "__main__":
    main()
