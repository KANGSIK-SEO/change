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


class InvalidArgsError(MiniGitError):
    """인자의 개수나 값이 잘못됐을 때 내는 에러."""

    def __init__(self):
        """메시지를 'Invalid args'로 고정한다."""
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
    """위치 인자 개수가 count와 다르면 InvalidArgsError를 낸다."""
    if len(positional) != count:
        raise InvalidArgsError()


def format_commit_line(commit):
    """커밋 정보 한 줄과 메시지 한 줄로 이루어진 문자열을 만든다."""
    return (
        f"commit {commit.hash} ({commit.author}, {commit.format_timestamp()}) "
        f"[{commit.branch}]\n{commit.message}"
    )


def print_commits(commits):
    """커밋들을 순서대로 출력한다."""
    for commit in commits:
        print(format_commit_line(commit))


def cmd_init(repo, positional, options):
    """INIT <user>: 저장소를 초기화한다."""
    _require_positional(positional, 1)
    repo.init(positional[0])
    print("Initialized repository.")
    print(f"Current branch: {repo.current_branch}")
    print(f"Current user: {repo.current_user}")


def cmd_branch(repo, positional, options):
    """BRANCH <name>: 새 브랜치를 만든다."""
    _require_positional(positional, 1)
    repo.create_branch(positional[0])
    print(f"Created branch: {positional[0]}")


def cmd_switch(repo, positional, options):
    """SWITCH <name>: 현재 브랜치를 바꾼다."""
    _require_positional(positional, 1)
    repo.switch_branch(positional[0])
    print(f"Switched to branch: {positional[0]}")


def cmd_commit(repo, positional, options):
    """COMMIT <message>: 현재 브랜치에 커밋을 만든다."""
    _require_positional(positional, 1)
    commit = repo.commit(positional[0])
    print(f"[{repo.current_branch} {commit.hash}] {commit.message}")


def cmd_log(repo, positional, options):
    """LOG: 전체 커밋을 위상 정렬 순서나 --sort-by 기준으로 출력한다."""
    _require_positional(positional, 0)
    sort_by = options.get("sort-by")
    if sort_by is not None and sort_by not in ("date", "author"):
        raise InvalidArgsError()
    commits = repo.log(sort_by=sort_by)
    print_commits(commits)


def cmd_path(repo, positional, options):
    """PATH <hash1> <hash2>: 두 커밋 사이의 최단 경로를 출력한다."""
    _require_positional(positional, 2)
    path = repo.path(positional[0], positional[1])
    if path is None:
        print("No path")
    else:
        print("Path: " + " -> ".join(path))


def cmd_ancestors(repo, positional, options):
    """ANCESTORS <hash>: 커밋의 모든 조상을 출력한다."""
    _require_positional(positional, 1)
    ancestors = repo.ancestors(positional[0])
    if not ancestors:
        print("No ancestors")
    else:
        print(f"Ancestors of {positional[0]}:")
        for commit in ancestors:
            print(f"- {commit.hash}: {commit.message}")


def cmd_search(repo, positional, options):
    """SEARCH: 키워드나 --author로 커밋을 찾아 출력한다."""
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
    """DIFF <file1> <file2>: 두 파일을 줄 단위로 비교해 출력한다."""
    _require_positional(positional, 2)
    try:
        changes = diff_files(positional[0], positional[1])
    except OSError as exc:
        raise MiniGitError(f"Cannot read file: {exc.filename}") from exc
    for symbol, line in changes:
        print(f"{symbol} {line}")


def cmd_merge(repo, positional, options):
    """MERGE <branch>: 지정 브랜치를 현재 브랜치에 합치는 커밋을 만든다."""
    _require_positional(positional, 1)
    commit = repo.merge_branch(positional[0])
    print(f"[{repo.current_branch} {commit.hash}] {commit.message}")


def cmd_benchmark(repo, positional, options):
    """BENCHMARK: 두 정렬의 실행 시간을 크기별로 출력한다."""
    _require_positional(positional, 0)
    print(f"{'size':>8} | {'merge_sort(s)':>14} | {'quick_sort(s)':>14}")
    for size, merge_time, quick_time in benchmark_sorts():
        print(f"{size:>8} | {merge_time:>14.6f} | {quick_time:>14.6f}")


def cmd_help(repo, positional, options):
    """HELP: 명령어 목록을 출력한다."""
    print(
        "Commands: INIT <user>, BRANCH <name>, SWITCH <name>, "
        "COMMIT <message>,\n"
        "LOG [--sort-by=date|author], PATH <hash1> <hash2>, "
        "ANCESTORS <hash>,\n"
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
