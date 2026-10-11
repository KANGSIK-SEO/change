"""Mini Git CLI (REPL).

명령어는 대소문자를 구분하지 않고, 공백이 포함된 문자열 인자는
따옴표로 감싸서 입력한다 (예: COMMIT "Add login feature").
옵션은 --key=value 형식을 사용한다 (예: --sort-by=date, --author=Alice).
"""

import shlex

from .diff import diff_files
from .repository import MiniGitError, Repository
from .sorting import benchmark_sorts

PROMPT = "mini-git> "


class InvalidArgs(MiniGitError):
    def __init__(self):
        super().__init__("Invalid args")


def parse_line(line):
    """입력 한 줄을 (command, positional_args, options) 로 분리한다."""
    tokens = shlex.split(line)
    if not tokens:
        return None, [], {}
    command = tokens[0].lower()
    positional = []
    options = {}
    for token in tokens[1:]:
        if token.startswith("--") and "=" in token:
            key, _, value = token[2:].partition("=")
            options[key] = value
        else:
            positional.append(token)
    return command, positional, options


def _require_positional(positional, count):
    if len(positional) != count:
        raise InvalidArgs()


def format_commit_line(commit):
    return (
        f"commit {commit.hash} ({commit.author}, {commit.format_timestamp()}) "
        f"[{commit.branch}]\n{commit.message}"
    )


def print_commits(commits):
    for commit in commits:
        print(format_commit_line(commit))


def cmd_init(repo, positional, options):
    _require_positional(positional, 1)
    repo.init(positional[0])
    print("Initialized repository.")
    print(f"Current branch: {repo.current_branch}")
    print(f"Current user: {repo.current_user}")


def cmd_branch(repo, positional, options):
    _require_positional(positional, 1)
    repo.create_branch(positional[0])
    print(f"Created branch: {positional[0]}")


def cmd_switch(repo, positional, options):
    _require_positional(positional, 1)
    repo.switch_branch(positional[0])
    print(f"Switched to branch: {positional[0]}")


def cmd_commit(repo, positional, options):
    _require_positional(positional, 1)
    commit = repo.commit(positional[0])
    print(f"[{repo.current_branch} {commit.hash}] {commit.message}")


def cmd_log(repo, positional, options):
    _require_positional(positional, 0)
    sort_by = options.get("sort-by")
    if sort_by is not None and sort_by not in ("date", "author"):
        raise InvalidArgs()
    commits = repo.log(sort_by=sort_by)
    print_commits(commits)


def cmd_path(repo, positional, options):
    _require_positional(positional, 2)
    path = repo.path(positional[0], positional[1])
    if path is None:
        print("No path")
    else:
        print("Path: " + " -> ".join(path))


def cmd_ancestors(repo, positional, options):
    _require_positional(positional, 1)
    ancestors = repo.ancestors(positional[0])
    if not ancestors:
        print("No ancestors")
    else:
        print(f"Ancestors of {positional[0]}:")
        for commit in ancestors:
            print(f"- {commit.hash}: {commit.message}")


def cmd_search(repo, positional, options):
    author = options.get("author")
    if author is not None:
        _require_positional(positional, 0)
        commits = repo.search_author(author)
    else:
        _require_positional(positional, 1)
        commits = repo.search_keyword(positional[0])
    print(f"Found {len(commits)} commit(s):")
    print()
    for commit in commits:
        print(f"- {commit.hash}: {commit.message}")


def cmd_diff(repo, positional, options):
    _require_positional(positional, 2)
    try:
        changes = diff_files(positional[0], positional[1])
    except OSError as exc:
        raise MiniGitError(f"Cannot read file: {exc.filename}") from exc
    for symbol, line in changes:
        print(f"{symbol} {line}")


def cmd_merge(repo, positional, options):
    _require_positional(positional, 1)
    commit = repo.merge_branch(positional[0])
    print(f"[{repo.current_branch} {commit.hash}] {commit.message}")


def cmd_benchmark(repo, positional, options):
    _require_positional(positional, 0)
    print(f"{'size':>8} | {'merge_sort(s)':>14} | {'quick_sort(s)':>14}")
    for size, merge_time, quick_time in benchmark_sorts():
        print(f"{size:>8} | {merge_time:>14.6f} | {quick_time:>14.6f}")


def cmd_help(repo, positional, options):
    print(
        "Commands: INIT <user>, BRANCH <name>, SWITCH <name>, COMMIT <message>,\n"
        "LOG [--sort-by=date|author], PATH <hash1> <hash2>, ANCESTORS <hash>,\n"
        "SEARCH <keyword> | SEARCH --author=<name>,\n"
        "DIFF <file1> <file2>, MERGE <branch>, BENCHMARK, EXIT/QUIT"
    )


COMMANDS = {
    "init": cmd_init,
    "branch": cmd_branch,
    "switch": cmd_switch,
    "commit": cmd_commit,
    "log": cmd_log,
    "path": cmd_path,
    "ancestors": cmd_ancestors,
    "search": cmd_search,
    "diff": cmd_diff,
    "merge": cmd_merge,
    "benchmark": cmd_benchmark,
    "help": cmd_help,
}


def run():
    """REPL 메인 루프."""
    repo = Repository()
    print("Mini Git. Type 'help' for commands, 'exit' to quit.")
    while True:
        try:
            line = input(PROMPT)
        except (EOFError, KeyboardInterrupt):
            print()
            break

        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower() in ("exit", "quit"):
            break

        try:
            command, positional, options = parse_line(line)
        except ValueError:
            print("Invalid args")
            continue

        if command is None:
            continue

        handler = COMMANDS.get(command)
        if handler is None:
            print(f"Unknown command: {command}")
            continue

        try:
            handler(repo, positional, options)
        except MiniGitError as exc:
            print(str(exc))
