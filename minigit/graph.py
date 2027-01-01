"""커밋 그래프(DAG) 탐색 알고리즘.

그래프 전용 라이브러리는 사용하지 않고, dict/list/set만으로 인접 정보를
직접 구성한다. 커밋 그래프는 '부모를 가리키는' 방향 간선만 가지므로,
그대로 쓰면 유향 그래프이고 PATH에서는 이를 무방향으로 간주한다.
"""

from .sorting import merge_sort


def topological_order(commits):
    """부모가 항상 자식보다 먼저 오는 순서로 커밋 해시 리스트를 반환한다.

    Kahn의 위상 정렬 알고리즘을 사용한다: 각 커밋의 in-degree를
    '존재하는 부모의 수'로 두고, in-degree가 0인(모든 부모가 이미
    출력된) 커밋을 차례로 꺼낸다. 동시에 여러 커밋이 '준비 상태'가
    되면 (timestamp, hash) 기준으로 직접 구현한 merge_sort로 정렬해
    결과를 결정적(deterministic)으로 만든다.

    시간복잡도: 매 단계 준비 큐를 재정렬하므로 O(V^2 log V)이다(V=커밋 수).
    힙을 직접 구현하면 O((V+E) log V)까지 줄일 수 있으나, 이 과제 규모의
    커밋 수에서는 단순함을 우선했다.
    """
    in_degree = {h: len(c.parents) for h, c in commits.items()}
    children = {h: [] for h in commits}
    for h, c in commits.items():
        for parent in c.parents:
            if parent in children:
                children[parent].append(h)

    def sort_key(h):
        return (commits[h].timestamp, h)

    ready = merge_sort(
        [h for h, deg in in_degree.items() if deg == 0], key=sort_key
    )
    order = []
    while ready:
        current = ready.pop(0)
        order.append(current)
        newly_ready = []
        for child in children[current]:
            in_degree[child] -= 1
            if in_degree[child] == 0:
                newly_ready.append(child)
        if newly_ready:
            ready = merge_sort(ready + newly_ready, key=sort_key)
    return order


def find_ancestors(commits, commit_hash):
    """모든 조상 커밋의 해시 집합을 BFS로 구한다.

    commit_hash에서 부모 간선을 따라 도달 가능한 커밋이 조상이다.
    """
    visited = set()
    queue = [commit_hash]
    head = 0
    while head < len(queue):
        current = queue[head]
        head += 1
        for parent in commits[current].parents:
            if parent not in visited:
                visited.add(parent)
                queue.append(parent)
    return visited


def _build_undirected_adjacency(commits):
    """부모-자식 간선을 양방향으로 담은 인접 집합을 만든다."""
    adjacency = {h: set() for h in commits}
    for h, c in commits.items():
        for parent in c.parents:
            if parent in adjacency:
                adjacency[h].add(parent)
                adjacency[parent].add(h)
    return adjacency


def _bfs_distances(adjacency, source):
    """source에서 각 노드까지의 최단 거리를 BFS로 구한다."""
    distance = {source: 0}
    queue = [source]
    head = 0
    while head < len(queue):
        current = queue[head]
        head += 1
        for neighbor in adjacency[current]:
            if neighbor not in distance:
                distance[neighbor] = distance[current] + 1
                queue.append(neighbor)
    return distance


def shortest_path(commits, start, end):
    """부모-자식 간선을 무방향으로 간주했을 때 start-end 최단 경로를 반환한다.

    최단 경로가 여러 개면, 'hash1->hash2->...' 문자열 기준으로 사전순이
    가장 작은 경로를 선택한다. 경로가 없으면 None을 반환한다.

    방법: end를 기준으로 BFS하여 모든 노드의 '도착지까지 남은 거리'를
    구한 뒤, start에서 출발해 '남은 거리가 1 줄어드는 이웃' 중 해시가
    사전순으로 가장 작은 노드를 매번 그리디하게 선택한다. 각 단계에서
    더 작은 토큰을 선택하는 것이 전체 경로 문자열을 사전순으로 최소화한다.
    """
    if start == end:
        return [start]

    adjacency = _build_undirected_adjacency(commits)
    distance_to_end = _bfs_distances(adjacency, end)
    if start not in distance_to_end:
        return None

    path = [start]
    current = start
    remaining = distance_to_end[current]
    while current != end:
        best_next = None
        for neighbor in adjacency[current]:
            is_closer = distance_to_end.get(neighbor) == remaining - 1
            if is_closer and (best_next is None or neighbor < best_next):
                best_next = neighbor
        path.append(best_next)
        current = best_next
        remaining -= 1
    return path
