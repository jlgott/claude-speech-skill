"""The glue between Claude Code and two separate programs: talkback and holdsay.

Commands: find, on [male|female] [speed], off, setup, remove, hook, rules.
Standard library only. "hook" runs with the Python of talkback's venv.
"""

import argparse
import ctypes
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import tomllib
from collections import deque
from datetime import UTC, datetime
from pathlib import Path

PROGRAMS = ("talkback", "holdsay")
SCRIPT = Path(os.path.abspath(__file__))
RULES = SCRIPT.parent.parent / "rules.md"
CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
FLAG = CLAUDE / "speech-enabled"
CONFIG = CLAUDE / "speech-config.json"
SETTINGS = CLAUDE / "settings.json"

CODE_FOLDERS = (  # noqa: SIM905
    "dev code projects repos src git GitHub source/repos Documents/GitHub Documents"
).split()
SKIP = {"node_modules", "appdata", "windows", "program files", "program files (x86)"}
DEPTH = 4
SEARCH_SECONDS = 10
HIDDEN, FIXED_DRIVE = 2, 3  # Windows constants

# Which of the commands in settings.json are ours, by event.
OURS = {
    "Stop": re.compile(r"(?<![\w-])speech(-hook)?\.py"),
    "SessionStart": re.compile(r"(?<![\w-])(speech\.py|speech-rules\.md)"),
}


def venv_python(folder: Path) -> Path:
    return folder / ".venv" / "Scripts" / "python.exe"


def project_name(folder: Path) -> str:
    try:
        with open(folder / "pyproject.toml", "rb") as file:
            return str(tomllib.load(file).get("project", {}).get("name", ""))
    except (OSError, ValueError, AttributeError):
        return ""


def is_install(folder: Path, name: str) -> bool:
    return project_name(folder) == name and venv_python(folder).is_file()


def load_config() -> dict:
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def configured(name: str) -> Path | None:
    """The saved folder of a program, if it is still a working install."""
    saved = load_config().get(name)
    return Path(saved) if saved and is_install(Path(saved), name) else None


def other_drives() -> list[Path]:
    if os.name != "nt":
        return []
    kernel = ctypes.windll.kernel32
    mask = kernel.GetLogicalDrives()
    letters = [chr(65 + bit) for bit in range(26) if mask >> bit & 1]
    drives = [Path(f"{letter}:\\") for letter in letters]
    home = Path.home().anchor.lower()
    return [
        drive
        for drive in drives
        if str(drive).lower() != home
        and kernel.GetDriveTypeW(str(drive)) == FIXED_DRIVE
    ]


def search_roots() -> list[tuple[Path, int]]:
    """Each root with the depth it starts at; parents of cwd get one level."""
    home, cwd = Path.home(), Path.cwd()
    top = [cwd, *(home / name for name in CODE_FOLDERS), home, *other_drives()]
    return [(root, 0) for root in top] + [(up, DEPTH - 1) for up in cwd.parents]


def subfolders(folder: Path) -> list[Path]:
    found = []
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                name = entry.name.lower()
                if name.startswith(".") or name in SKIP or not entry.is_dir():
                    continue
                attributes = getattr(entry.stat(), "st_file_attributes", 0)
                if not attributes & HIDDEN:
                    found.append(Path(entry.path))
    except OSError:
        pass  # no permission, or gone meanwhile
    return found


def search(names: list[str]) -> dict[str, list[str]]:
    """Breadth first, so that the likely places are seen before time runs out."""
    deadline = time.monotonic() + SEARCH_SECONDS
    matches: dict[str, list[str]] = {name: [] for name in names}
    queue = deque(sorted(search_roots(), key=lambda item: item[1]))
    seen: dict[str, int] = {}  # folder to the shallowest depth it was read at
    while queue and time.monotonic() < deadline:
        folder, depth = queue.popleft()
        real = os.path.normcase(os.path.realpath(folder))
        if seen.get(real, DEPTH + 1) <= depth:
            continue
        name = project_name(folder) if real not in seen else ""
        seen[real] = depth
        if name in matches:
            matches[name].append(Path(os.path.realpath(folder)).as_posix())
        if depth < DEPTH:
            queue.extend((sub, depth + 1) for sub in subfolders(folder))
    if queue:
        print("The search did not finish: some folders were not checked.")
    return matches


def find() -> dict[str, str | list[str] | None]:
    """A path per program, a list when there are several, or None."""
    saved = {name: configured(name) for name in PROGRAMS}
    missing = [name for name, folder in saved.items() if folder is None]
    matches = search(missing) if missing else {}
    result: dict[str, str | list[str] | None] = {}
    for name, folder in saved.items():
        found = [folder.as_posix()] if folder else matches[name]
        result[name] = found[0] if len(found) == 1 else found or None
    return result


def talkback(folder: Path, *args: str) -> None:
    done = subprocess.run(
        [str(venv_python(folder)), "-m", "talkback", *args],
        cwd=folder,
        check=False,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=30,
    )
    print(done.stdout + done.stderr, end="")


def turn_on(words: list[str]) -> None:
    folder = configured("talkback")
    if folder is None:
        print("SETUP NEEDED")
        print("talkback is not set up, or its saved folder is gone.")
        print(f"uv: {shutil.which('uv') or 'not on PATH'}")
        found = find()
        print(f"Search results: {json.dumps(found, ensure_ascii=False)}")
        paths = [p for v in found.values() if v for p in ([v] if v == str(v) else v)]
        synced = [p for p in paths if venv_python(Path(p)).is_file()]
        print(f"With a .venv already: {json.dumps(synced, ensure_ascii=False)}")
        return
    save: list[str] = []
    for word in words:
        option = "--voice" if word in ("male", "female") else "--speed"
        save += [option, word]
    if save:
        talkback(folder, "--save", *save)
    CLAUDE.mkdir(parents=True, exist_ok=True)
    FLAG.touch()
    print("SPEECH IS ON\n")
    print(RULES.read_text(encoding="utf-8"), end="")


def turn_off() -> None:
    FLAG.unlink(missing_ok=True)
    folder = configured("talkback")
    if folder:
        talkback(folder, "--stop")
    print("speech disabled")


def hook_entry(python: Path, command: str, **options: object) -> dict:
    """A hook that stays quiet and exits 0 if a program or this skill has moved."""
    p, s = shlex.quote(python.as_posix()), shlex.quote(SCRIPT.as_posix())
    line = (
        f'p={p}; s={s}; if [ -x "$p" ] && [ -f "$s" ]; '
        f'then "$p" "$s" {command}; fi; exit 0'
    )
    return {"type": "command", "command": line, "shell": "bash", **options}


def merge_hooks(settings: dict, new: dict[str, dict]) -> None:
    """Put each new hook where our earlier one was; with no new one, take ours out."""
    hooks = settings.get("hooks", {})
    had_hooks = bool(hooks)
    for event, ours in OURS.items():
        entry = new.get(event)
        groups = []
        for group in hooks.get(event, []):
            kept = []
            for hook in group.get("hooks", []):
                if not ours.search(hook.get("command", "")):
                    kept.append(hook)
                elif entry:
                    kept.append(entry)
                    entry = None
            if kept == group.get("hooks", []):
                groups.append(group)
            elif kept:
                groups.append({**group, "hooks": kept})
        if entry:
            groups.append({"hooks": [entry]})
        if groups:
            hooks[event] = groups
        elif hooks.get(event):
            del hooks[event]
    if hooks:
        settings["hooks"] = hooks
    elif had_hooks:
        del settings["hooks"]


def edit_settings(new: dict[str, dict]) -> None:
    """Merge into settings.json, keeping its style. Invalid files are left alone."""
    path = SETTINGS.resolve()  # write through a link, do not replace it
    old = path.read_bytes() if path.exists() else b""
    try:
        text = old.decode("utf-8-sig")
        settings = json.loads(text) if old else {}
        before = json.dumps(settings)
        merge_hooks(settings, new)
    except (ValueError, AttributeError, TypeError) as error:
        sys.exit(f"STOPPED: {path} is not valid settings JSON, unchanged ({error})")
    if json.dumps(settings) == before:
        print(f"settings unchanged: {path}")
        return
    indent = re.search(r"^([ \t]+)\S", text, re.MULTILINE)
    result = json.dumps(settings, indent=indent[1] if indent else 2, ensure_ascii=False)
    if text.endswith("\n") or not old:
        result += "\n"
    if "\r\n" in text:
        result = result.replace("\n", "\r\n")
    bom = "utf-8-sig" if old.startswith(b"\xef\xbb\xbf") else "utf-8"
    path.parent.mkdir(parents=True, exist_ok=True)
    if old:
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
        backup = path.with_name(f"{path.name}.speech-backup-{stamp}")
        backup.write_bytes(old)
        print(f"backup: {backup}")
    temporary = path.with_name(path.name + ".speech-new")
    temporary.write_bytes(result.encode(bom))
    os.replace(temporary, path)
    print(f"settings written: {path}")


def checked(path: str, name: str) -> Path:
    folder = Path(os.path.abspath(Path(path).expanduser()))
    if project_name(folder) != name:
        sys.exit(f"STOPPED: {folder} is not a {name} folder (see its pyproject.toml)")
    if not venv_python(folder).is_file():
        sys.exit(f"STOPPED: {folder} has no .venv yet; run `uv sync` in it first")
    return folder


def setup(args: list[str]) -> None:
    parser = argparse.ArgumentParser(prog="speech.py setup")
    parser.add_argument("--talkback", required=True)
    parser.add_argument("--holdsay")
    options = parser.parse_args(args)
    folder = checked(options.talkback, "talkback")
    holdsay = checked(options.holdsay, "holdsay") if options.holdsay else None
    python = venv_python(folder)
    edit_settings(
        {
            "Stop": hook_entry(python, "hook", timeout=120, **{"async": True}),
            "SessionStart": hook_entry(python, "rules", timeout=10),
        }
    )
    config = {
        "talkback": folder.as_posix(),
        "holdsay": holdsay.as_posix() if holdsay else None,
    }
    CLAUDE.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(f"config saved: {CONFIG}")


def remove() -> None:
    edit_settings({})
    CONFIG.unlink(missing_ok=True)
    print("hooks and config removed; talkback and holdsay were not touched")


def speak_reply() -> None:
    if FLAG.exists():
        from talkback.client import say

        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        say(data.get("last_assistant_message") or "")


def print_rules() -> None:
    if FLAG.exists():
        print(RULES.read_text(encoding="utf-8"), end="")


def main() -> None:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    command, *args = sys.argv[1:] or [""]
    if command in ("hook", "rules"):
        try:
            speak_reply() if command == "hook" else print_rules()
        except Exception:  # noqa: BLE001, S110 - a hook must never break a session
            pass
    elif command == "find":
        print(json.dumps(find(), ensure_ascii=False))
    elif command == "on":
        turn_on(args)
    elif command == "off":
        turn_off()
    elif command == "setup":
        setup(args)
    elif command == "remove":
        remove()
    else:
        sys.exit("usage: speech.py find|on|off|setup|remove|hook|rules")


if __name__ == "__main__":
    main()
