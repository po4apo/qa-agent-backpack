"""Local Markdown task records. Python 3.10+."""
import argparse
import json
import os
import re
from string import Formatter
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "templates/task"
KEY = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
STATUS = (TEMPLATE / "status.md").read_text(encoding="utf-8")
NOTES = ("plan", "discussion", "results", "evidence", "repositories")


def git(*args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", *args], stderr=subprocess.DEVNULL,
        text=True, errors="replace"
    ).rstrip("\n")


def root():
    if os.getenv("TASK_CONTEXT_HOME"):
        return Path(os.environ["TASK_CONTEXT_HOME"]).expanduser().resolve()
    try:
        return Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "task-context"
    except (OSError, subprocess.CalledProcessError):
        return Path.cwd() / ".task-context"


def snapshot():
    repo = git("rev-parse", "--show-toplevel")
    try:
        head = git("rev-parse", "--verify", "HEAD")
    except subprocess.CalledProcessError:
        head = None
    status = git("status", "--porcelain=v1", "--branch", "--untracked-files=normal")
    branch, *changes = status.splitlines()
    return dict(worktree=repo, head=head, branch=branch, changes=changes)


def write(path, content):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as out:
        out.write(content)
    os.replace(out.name, path)


def resolve(tasks, query, *, exact=False):
    query = query.strip()
    exact = exact or query.startswith("#") or query.isdecimal()
    query = query.removeprefix("#")
    if not query:
        raise ValueError("Укажите ключ или название")
    matches = []
    for path in sorted(tasks.glob("*/status.md")):
        folder = path.parent
        if folder.is_symlink() or path.is_symlink() or not KEY.fullmatch(folder.name):
            continue
        if folder.name == query:
            return folder
        if exact:
            continue
        with path.open(encoding="utf-8") as f:
            title = f.readline().strip().removeprefix("# ")
        if query.casefold() in title.casefold():
            matches.append(folder)
    if len(matches) != 1:
        raise ValueError("Уточните ключ: " + ", ".join(p.name for p in matches)
                         if matches else "Задача не найдена")
    return matches[0]


def status(title, goal, state, blocker, next_step, date):
    values = locals()
    if any(not v.strip() or v.splitlines() != [v] for v in values.values()):
        raise ValueError("Поля статуса должны быть непустыми однострочными строками")
    return STATUS.format(**values)


def parse_status(text):
    pattern = "".join(
        re.escape(prefix) + (rf"(?P<{field}>.+)" if field else "")
        for prefix, field, _, _ in Formatter().parse(STATUS)
    )
    match = re.fullmatch(pattern, text)
    if not match:
        raise ValueError("Изменена структура status.md. Сверьте с шаблоном перед сохранением")
    return match.groupdict()


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("init", "restore", "save", "check", "handoff"):
        cmd = commands.add_parser(action)
        cmd.add_argument("query")
        if action == "init":
            cmd.add_argument("--title", required=True)
            cmd.add_argument("--goal", required=True)
        if action == "save":
            cmd.add_argument("--state", required=True)
            cmd.add_argument("--blocker", required=True)
            cmd.add_argument("--next", dest="next_step", required=True)
            for note in NOTES:
                cmd.add_argument("--" + note)
        if action in ("init", "save"):
            cmd.add_argument("--git", action="store_true")
    args = parser.parse_args()
    tasks = root() / "tasks"
    if tasks.is_symlink():
        raise ValueError("Каталог tasks не должен быть символической ссылкой")
    date = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if args.action == "init":
        key = args.query.removeprefix("#")
        if not KEY.fullmatch(key):
            raise ValueError("Нужен номер или ключ в kebab-case")
        folder = tasks / key
        content = status(args.title, args.goal, "Создана", "Не указан", "Уточнить план", date)
        current = snapshot() if args.git else None
        folder.mkdir(parents=True, exist_ok=False, mode=0o700)
        for template in TEMPLATE.glob("*.md"):
            if template.name != "status.md":
                write(folder / template.name, template.read_text(encoding="utf-8"))
    else:
        folder = resolve(tasks, args.query, exact=args.action == "save")
        if any(p.is_symlink() for p in folder.iterdir()):
            raise ValueError("В досье обнаружена символическая ссылка")
        old = (folder / "status.md").read_text(encoding="utf-8")
        if args.action == "check":
            file = folder / "git.json"
            saved = json.loads(file.read_text(encoding="utf-8")) if file.exists() else None
            now = snapshot()
            print(json.dumps(dict(saved=saved, current=now, same=saved == now if saved else None),
                             ensure_ascii=False, indent=2))
            return
        if args.action in ("restore", "handoff"):
            if args.action == "handoff":
                print(f"Продолжи задачу через $task-context {folder.name}. Сначала сверь актуальность.")
            print(folder, old, sep="\n")
            return
        previous = parse_status(old)
        content = status(previous["title"], previous["goal"], args.state,
                         args.blocker, args.next_step, date)
        current = snapshot() if args.git else None
        for note in NOTES:
            if getattr(args, note) and not (folder / f"{note}.md").is_file():
                raise ValueError(f"Отсутствует файл {note}.md")
        for note in NOTES:
            value = getattr(args, note)
            if value:
                file = folder / f"{note}.md"
                with file.open("a", encoding="utf-8") as out:
                    out.write(f"\n## {date}\n{value}\n")
    if current:
        write(folder / "git.json", json.dumps(current, ensure_ascii=False, indent=2) + "\n")
    write(folder / "status.md", content)
    print(folder)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Ошибка: {error}")
