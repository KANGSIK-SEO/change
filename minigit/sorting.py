"""직접 구현한 정렬 알고리즘 모음.

과제 제약에 따라 Python 표준 정렬 API(sorted(), list.sort())는 사용하지 않는다.

- merge_sort: 분할 정복. 시간복잡도는 최선/평균/최악 모두 O(n log n).
  병합 시 왼쪽을 우선 취하므로(<=) 동점 원소의 원래 상대 순서가 보존되는
  안정 정렬(stable sort)이다.
- quick_sort: 분할 정복 + 피벗. 평균 O(n log n), 최악 O(n^2)(이미 정렬된
  입력에서 피벗이 계속 한쪽으로 치우치는 경우 등). 원소를 교환(swap)하며
  진행하므로 안정 정렬이 아니다(unstable).
"""

import random
import time


def merge_sort(items, key=lambda x: x):
    """key(item) 기준 오름차순 병합 정렬.

    새 리스트를 반환하며 입력은 변경하지 않는다.
    """
    n = len(items)
    if n <= 1:
        return list(items)
    mid = n // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)
    return _merge(left, right, key)


def _merge(left, right, key):
    """정렬된 두 리스트를 하나의 정렬된 리스트로 합친다."""
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def quick_sort(items, key=lambda x: x):
    """key(item) 기준 오름차순 퀵 정렬(불안정). 새 리스트를 반환한다."""
    result = list(items)
    _quick_sort(result, 0, len(result) - 1, key)
    return result


def _quick_sort(items, low, high, key):
    """items[low:high + 1] 구간을 제자리에서 정렬한다."""
    if low >= high:
        return
    pivot = key(items[(low + high) // 2])
    i, j = low, high
    while i <= j:
        while key(items[i]) < pivot:
            i += 1
        while key(items[j]) > pivot:
            j -= 1
        if i <= j:
            items[i], items[j] = items[j], items[i]
            i += 1
            j -= 1
    _quick_sort(items, low, j, key)
    _quick_sort(items, i, high, key)


def benchmark_sorts(sizes=(100, 1000, 5000, 20000)):
    """입력 크기별로 merge_sort와 quick_sort의 실행 시간을 비교한다.

    보너스 과제. 반환값: [(size, merge_sort_seconds, quick_sort_seconds), ...]
    """
    results = []
    for size in sizes:
        data = [random.randint(0, 10_000_000) for _ in range(size)]

        start = time.perf_counter()
        merge_sort(data)
        merge_elapsed = time.perf_counter() - start

        start = time.perf_counter()
        quick_sort(data)
        quick_elapsed = time.perf_counter() - start

        results.append((size, merge_elapsed, quick_elapsed))
    return results
