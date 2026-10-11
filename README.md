# Mini Git

CLI 기반 Mini Git. Git의 커밋 그래프를 직접 구현하고, 그 위에서 로그 출력(위상 정렬),
최단 경로 탐색, 조상 탐색, 커밋 검색(역색인), 로그 정렬(직접 구현한 정렬 알고리즘)을 제공한다.

## 실행

```bash
python3 main.py
```

Python 3.10 이상이 필요하다. 외부 라이브러리 의존성은 없다(표준 라이브러리만 사용).

## 사용법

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

- 명령어는 대소문자를 구분하지 않는다 (`INIT`, `init` 모두 허용).
- 공백이 포함된 인자(사용자명/커밋 메시지/검색 키워드)는 따옴표로 감싼다.
- 옵션은 `--key=value` 형식이다: `search --author=Alice`, `log --sort-by=date`.
- 잘못된 입력은 `Invalid args`, `Unknown branch: <name>`, `Unknown commit: <hash>` 형식의
  표준화된 메시지로 출력된다.

## 명령어

| 명령어 | 설명 |
| --- | --- |
| `init <user_name>` | 저장소 초기화. `main` 브랜치 생성, HEAD/작성자 설정 |
| `branch <name>` | 현재 HEAD를 가리키는 새 브랜치 생성 |
| `switch <name>` | HEAD를 지정한 브랜치로 이동 |
| `commit <message>` | 현재 HEAD를 부모로 하는 새 커밋 생성 (역색인 갱신) |
| `log` | 부모가 자식보다 먼저 오도록(위상 정렬) 전체 커밋 출력 |
| `log --sort-by=date\|author` | timestamp 또는 author 기준으로 정렬해 출력 |
| `path <hash1> <hash2>` | 두 커밋 사이의 최단 경로(무방향 간선 기준) 출력 |
| `ancestors <hash>` | 해당 커밋에서 도달 가능한 모든 조상 출력 |
| `search <keyword>` | 메시지에 keyword(공백 분리된 모든 토큰)를 포함하는 커밋 검색 |
| `search --author=<name>` | 특정 작성자의 커밋 검색 |
| `diff <file1> <file2>` | (보너스) 두 텍스트 파일을 줄 단위로 비교 |
| `merge <branch>` | (보너스) 현재 브랜치와 지정 브랜치의 HEAD를 부모로 하는 머지 커밋 생성 |
| `benchmark` | (보너스) merge_sort/quick_sort 실행 시간 비교 |
| `help` | 명령어 목록 출력 |
| `exit` / `quit` | 종료 |

## 구조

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

## 핵심 설계

### 1. 커밋 그래프가 DAG인 이유

각 커밋은 자신을 만든 시점의 부모 커밋(들)만을 가리킨다(`parents`). 커밋은 생성된 이후에는
절대 변경되지 않으므로, 한 커밋이 자신보다 나중에 생성된 커밋을 다시 가리키는 간선은 있을 수
없다 — 즉 "생성 순서"가 자연스러운 위상(topological order)을 제공하고, 사이클이 생길 수
없다. 부모가 2개 이상인 머지 커밋이 있어도 간선은 여전히 모두 "과거를 향하므로" 그래프는
방향성 비순환 그래프(DAG)다.

### 2. LOG: 위상 정렬

`commit`은 저장 시점에 이미 부모가 존재해야 생성 가능하므로, 생성 순서 자체가 위상 정렬의
한 예시가 될 수도 있다. 하지만 이 과제에서는 그 성질에만 의존하지 않고, **Kahn의 위상 정렬
알고리즘**을 명시적으로 구현했다(`graph.topological_order`):

1. 각 커밋의 in-degree를 "존재하는 부모의 수"로 계산한다.
2. in-degree가 0인(모든 부모가 이미 출력된) 커밋을 큐에 넣는다.
3. 큐에서 하나를 꺼내 출력하고, 그 커밋을 부모로 하는 자식들의 in-degree를 1씩 감소시킨다.
4. in-degree가 0이 된 자식을 큐에 추가한다. 반복한다.

동시에 여러 커밋이 "준비 상태"가 될 수 있으므로(예: 한 커밋에서 두 브랜치가 갈라진 경우),
결과를 결정적으로 만들기 위해 `(timestamp, hash)` 기준으로 직접 구현한 `merge_sort`로
매번 큐를 정렬한다.

### 3. PATH / ANCESTORS: 그래프 탐색

- **ANCESTORS**: 부모 간선만 따라가는 BFS. `commit_hash`에서 출발해 부모를 반복적으로
  방문하며 이미 방문한 노드는 다시 방문하지 않는다(`visited` 집합).
- **PATH**: "부모-자식 연결을 무방향 간선으로 간주"하므로, 먼저 모든 커밋에 대해
  인접 리스트(무방향)를 구성한다. 최단 경로(간선 수 최소)를 구하기 위해 두 번 BFS한다.
  1. 목적지(`end`)를 기준으로 BFS해서 모든 노드의 "목적지까지 남은 거리"를 구한다.
  2. 출발지(`start`)에서 시작해, 매 단계마다 "남은 거리가 1 줄어드는 이웃" 중 해시가
     사전순으로 가장 작은 노드를 그리디하게 선택한다.

  매 단계에서 더 작은 토큰을 고르는 것이 전체 경로 문자열(`hash1->hash2->...`)을
  사전순으로 최소화하는 것과 같다. 경로 문자열 비교는 앞쪽 토큰에서 먼저 갈리므로, 첫
  글자가 다른 지점까지는 어떤 선택을 하든 최단 거리가 보장된 상태에서 더 작은 다음 노드를
  고르면 그 시점 이후의 어떤 완성도 이전 선택보다 사전순으로 앞서게 된다.

### 4. 정렬 알고리즘 직접 구현

`sorted()` / `list.sort()`를 사용하지 않고 두 가지 정렬을 구현했다(`sorting.py`):

| 알고리즘 | 평균 | 최악 | 안정 정렬 | 비고 |
| --- | --- | --- | --- | --- |
| `merge_sort` | O(n log n) | O(n log n) | 예 | 분할 정복 + 병합, 추가 메모리 O(n) |
| `quick_sort` | O(n log n) | O(n^2) | 아니오 | 분할 정복 + 피벗, 원소 교환(swap) 방식 |

`LOG --sort-by=date|author`와 `SEARCH` 결과 정렬에는 안정성이 중요한 `merge_sort`를
사용한다(동점 원소의 상대 순서를 보존해 결과가 더 예측 가능하다). `quick_sort`는 보너스
`benchmark` 명령에서 두 알고리즘의 실행 시간을 비교하는 용도로 쓴다.

### 5. 역색인(Inverted Index)

전체 커밋을 순회하며 키워드/작성자를 비교하는 방식은 커밋 수 N에 비례해 O(N)이 걸린다.
역색인은 커밋 생성 시점에 미리 `keyword -> {commit_hash, ...}`, `author -> {commit_hash, ...}`
해시맵을 갱신해 두므로, 검색 시에는 찾는 키에 대한 해시맵 조회(평균 O(1))만 하면 되고 결과
크기에만 비례한다. 즉 저장소 전체 크기와 무관하게 "그 키워드/작성자를 가진 커밋 수"만큼만
비용이 든다.

- 토큰화: 커밋 메시지를 공백으로 분리한 뒤 소문자로 정규화한다.
- `SEARCH <keyword>`는 keyword를 같은 방식으로 토큰화해 모든 토큰을 포함하는(AND) 커밋을
  반환한다(여러 단어를 검색하려면 따옴표로 감싼다, 예: `search "login feature"`).

## 보너스 과제

- **DIFF**: 두 텍스트 파일의 최장 공통 부분수열(LCS)을 동적 계획법(O(n·m))으로 구해
  공통(` `)/삭제(`-`)/추가(`+`) 줄을 표시한다.
- **MERGE**: 현재 브랜치의 HEAD와 대상 브랜치의 HEAD를 부모로 하는 머지 커밋을 생성한다
  (부모가 2개).
- **BENCHMARK**: 입력 크기(100~20000)별로 `merge_sort`와 `quick_sort`의 실행 시간을
  측정해 비교한다. 두 알고리즘 모두 평균적으로 비슷한 추세를 보이지만, 입력이 커질수록
  `quick_sort`가 상수 계수 면에서 더 빠른 경향을 보이고(스왑 기반, in-place에 가까움),
  병합 정렬은 항상 O(n log n)이 보장되는 대신 병합 과정에서 추가 리스트를 생성한다.

## 제약사항 준수

- 그래프 전용 라이브러리를 사용하지 않는다(`dict`/`list`/`set`로 직접 구현).
- `sorted()`, `list.sort()`를 사용하지 않는다(`sorting.merge_sort`/`quick_sort`만 사용).
- 파일 내용 추적(실제 코드 diff 추적)은 구현하지 않으며, 커밋은 메타데이터만 다룬다.
- 네트워크 통신을 사용하지 않는다.
- 데이터 영속성 없이 메모리 상에서만 동작한다(세션 종료 시 초기화).
