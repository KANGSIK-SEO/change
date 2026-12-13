# Mini Git

A CLI-based Mini Git. Implements Git's commit graph from scratch, and on top of it provides log output (topological sort),
shortest-path search, ancestor traversal, commit search (inverted index), and log sorting (self-implemented sorting algorithms).

## Running

```bash
python3 main.py
```

Requires Python 3.10 or higher. There are no external library dependencies (only the standard library is used).

## Usage

```
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice

mini-git> commit "Initial commit"
[main a1b2c3] Initial commit

mini-git> branch feature
Created branch: feature

mini-git> switch feature
Switched to branch: feature

mini-git> commit "Add login feature"
[feature d4e5f6] Add login feature

mini-git> log
commit a1b2c3 (Alice, 2024-01-15 09:00:00) [main]
Initial commit
commit d4e5f6 (Alice, 2024-01-15 09:15:00) [feature]
Add login feature

mini-git> path a1b2c3 d4e5f6
Path: a1b2c3 -> d4e5f6

mini-git> search login
Found 1 commit(s):

- d4e5f6: Add login feature

mini-git> exit
```

- Commands are case-insensitive (both `INIT` and `init` are accepted).
- Arguments containing spaces (username/commit message/search keyword) should be wrapped in quotes.
- Options use the `--key=value` format: `search --author=Alice`, `log --sort-by=date`.
- Invalid input is printed as a standardized message in the form `Invalid args`, `Unknown branch: <name>`, or
  `Unknown commit: <hash>`.

## Commands

| Command | Description |
| --- | --- |
| `init <user_name>` | Initializes the repository. Creates the `main` branch, sets HEAD/author |
| `branch <name>` | Creates a new branch pointing at the current HEAD |
| `switch <name>` | Moves HEAD to the specified branch |
| `commit <message>` | Creates a new commit with the current HEAD as its parent (updates the inverted index) |
| `log` | Prints all commits so that parents come before children (topological sort) |
| `log --sort-by=date\|author` | Prints commits sorted by timestamp or author |
| `path <hash1> <hash2>` | Prints the shortest path between two commits (based on undirected edges) |
| `ancestors <hash>` | Prints every ancestor reachable from the given commit |
| `search <keyword>` | Searches for commits whose message contains the keyword (all whitespace-separated tokens) |
| `search --author=<name>` | Searches for commits by a specific author |
| `diff <file1> <file2>` | (Bonus) Compares two text files line by line |
| `merge <branch>` | (Bonus) Creates a merge commit whose parents are the current branch's and the specified branch's HEAD |
| `benchmark` | (Bonus) Compares the execution time of merge_sort/quick_sort |
| `help` | Prints the list of commands |
| `exit` / `quit` | Exits |

## Structure

```
main.py                 엔트리 포인트 (REPL 실행)
minigit/
  commit.py             Commit 노드 (hash, message, author, timestamp, parents)
  repository.py         Repository: 브랜치/HEAD 상태 관리, 커밋 생성, 명령어 로직
  graph.py              위상 정렬(LOG), 최단 경로(PATH), 조상 탐색(ANCESTORS)
  index.py              역색인 (keyword -> hashes, author -> hashes)
  sorting.py            직접 구현한 merge_sort / quick_sort (+ 성능 비교)
  diff.py               (보너스) LCS 기반 줄 단위 diff
  cli.py                REPL, 명령어 파싱/디스패치, 출력 포맷
```

## Core Design

### 1. Why the Commit Graph Is a DAG

Each commit only points to the parent commit(s) that existed at the moment it was created (`parents`). Once a commit is
created it is never changed afterward, so there can never be an edge where a commit points back to a commit created
after it — in other words, "creation order" naturally provides a topological order, and no cycle can ever form. Even
with merge commits that have two or more parents, every edge still "points toward the past," so the graph remains a
Directed Acyclic Graph (DAG).

### 2. LOG: Topological Sort

Since a `commit` can only be created if its parents already exist at the time it's stored, the creation order itself
could serve as one example of a topological order. However, this assignment doesn't rely on that property alone, and
instead explicitly implements **Kahn's topological sort algorithm** (`graph.topological_order`):

1. Compute each commit's in-degree as "the number of parents it has."
2. Enqueue the commits whose in-degree is 0 (i.e., all of whose parents have already been printed).
3. Dequeue one, print it, and decrement by 1 the in-degree of the children that have this commit as a parent.
4. Enqueue any child whose in-degree has reached 0. Repeat.

Since multiple commits can become "ready" at the same time (for example, when two branches diverge from a single
commit), the queue is sorted every time using a self-implemented `merge_sort` keyed on `(timestamp, hash)` to make the
result deterministic.

### 3. PATH / ANCESTORS: Graph Traversal

- **ANCESTORS**: BFS that follows only parent edges. Starting from `commit_hash`, it repeatedly visits parents,
  never revisiting an already-visited node (a `visited` set).
- **PATH**: Since "parent-child links are treated as undirected edges," an undirected adjacency list is first built
  for all commits. The shortest path (minimum number of edges) is then found with two BFS passes:
  1. BFS from the destination (`end`) to compute, for every node, "the remaining distance to the destination."
  2. Starting from the origin (`start`), at each step greedily pick, among the neighbors whose "remaining distance
     decreases by 1," the one whose hash is lexicographically smallest.

  Picking the smaller token at each step is equivalent to minimizing the entire path string
  (`hash1->hash2->...`) lexicographically. Since comparing path strings resolves at the earliest differing token,
  as long as the shortest distance is guaranteed, choosing the smaller next node up to the point where the first
  character differs means that every possible completion from that point on will be lexicographically ahead of
  whatever the previous choice would have produced.

### 4. Self-Implemented Sorting Algorithms

Two sorting algorithms were implemented without using `sorted()` / `list.sort()` (`sorting.py`):

| Algorithm | Average | Worst Case | Stable | Notes |
| --- | --- | --- | --- | --- |
| `merge_sort` | O(n log n) | O(n log n) | Yes | Divide-and-conquer + merge, O(n) extra memory |
| `quick_sort` | O(n log n) | O(n^2) | No | Divide-and-conquer + pivot, uses element swapping |

`merge_sort`, where stability matters, is used for sorting `LOG --sort-by=date|author` and `SEARCH` results (it
preserves the relative order of tied elements, making the result more predictable). `quick_sort` is used by the bonus
`benchmark` command to compare the two algorithms' execution times.

### 5. Inverted Index

Scanning through every commit to compare keywords/authors takes O(N) time proportional to the number of commits N.
The inverted index instead updates `keyword -> {commit_hash, ...}` and `author -> {commit_hash, ...}` hash maps at
commit-creation time, so a search only needs a hash map lookup for the key being searched (average O(1)), with cost
proportional only to the size of the result. In other words, regardless of the repository's overall size, the cost is
only proportional to "the number of commits that have that keyword/author."

- Tokenization: a commit message is split on whitespace and then normalized to lowercase.
- `SEARCH <keyword>` tokenizes the keyword the same way and returns commits that contain all of the tokens (AND)
  (to search for multiple words, wrap them in quotes, e.g. `search "login feature"`).

## Bonus Assignments

- **DIFF**: Computes the longest common subsequence (LCS) of two text files via dynamic programming (O(n·m)) and
  marks common (` `)/removed (`-`)/added (`+`) lines.
- **MERGE**: Creates a merge commit whose parents are the current branch's HEAD and the target branch's HEAD
  (2 parents).
- **BENCHMARK**: Measures and compares the execution time of `merge_sort` and `quick_sort` across input sizes
  (100-20000). Both algorithms show a similar overall trend on average, but as the input grows larger, `quick_sort`
  tends to be faster in terms of constant factor (it's swap-based and close to in-place), whereas merge sort always
  guarantees O(n log n) at the cost of creating extra lists during the merge process.

## Compliance with Constraints

- No dedicated graph library is used (implemented directly with `dict`/`list`/`set`).
- `sorted()` and `list.sort()` are not used (only `sorting.merge_sort`/`quick_sort` are used).
- File content tracking (tracking actual code diffs) is not implemented; commits only handle metadata.
- No network communication is used.
- There is no data persistence; it operates purely in memory (state resets when the session ends).
