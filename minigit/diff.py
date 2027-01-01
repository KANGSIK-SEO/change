"""보너스 과제: 두 텍스트 파일을 줄 단위로 비교하는 간단한 Diff.

최장 공통 부분수열(LCS, Longest Common Subsequence)을 동적 계획법으로
구해 공통 줄을 찾고, 그 외의 줄을 삭제(-)/추가(+)로 표시한다.
시간복잡도는 O(n*m) (n, m은 각 파일의 줄 수).
"""


def _lcs_table(lines_a, lines_b):
    """LCS 길이 표를 뒤에서부터 채운다.

    table[i][j]는 lines_a[i:]와 lines_b[j:]의 LCS 길이이다.
    """
    n, m = len(lines_a), len(lines_b)
    table = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if lines_a[i] == lines_b[j]:
                table[i][j] = table[i + 1][j + 1] + 1
            else:
                table[i][j] = max(table[i + 1][j], table[i][j + 1])
    return table


def diff_lines(lines_a, lines_b):
    """두 줄 목록을 비교해 (기호, 줄) 튜플 리스트를 반환한다.

    기호는 ' '(공통), '-'(삭제), '+'(추가)이다.
    """
    table = _lcs_table(lines_a, lines_b)
    i = j = 0
    result = []
    n, m = len(lines_a), len(lines_b)
    while i < n and j < m:
        if lines_a[i] == lines_b[j]:
            result.append((" ", lines_a[i]))
            i += 1
            j += 1
        elif table[i + 1][j] >= table[i][j + 1]:
            result.append(("-", lines_a[i]))
            i += 1
        else:
            result.append(("+", lines_b[j]))
            j += 1
    while i < n:
        result.append(("-", lines_a[i]))
        i += 1
    while j < m:
        result.append(("+", lines_b[j]))
        j += 1
    return result


def diff_files(path_a, path_b):
    """두 파일을 읽어 줄 단위로 비교한 결과를 반환한다."""
    with open(path_a, encoding="utf-8") as f:
        lines_a = [line.rstrip("\n") for line in f]
    with open(path_b, encoding="utf-8") as f:
        lines_b = [line.rstrip("\n") for line in f]
    return diff_lines(lines_a, lines_b)
