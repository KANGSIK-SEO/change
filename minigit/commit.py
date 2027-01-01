"""커밋 노드 정의.

커밋은 Mini Git의 커밋 그래프(DAG)를 구성하는 정점(vertex)이다.
parents가 간선(edge) 정보를 담으며, 커밋은 0개 이상의 부모를 가질 수 있다
(0개면 루트 커밋, 2개 이상이면 머지 커밋).
"""


class Commit:
    """하나의 커밋.

    hash, message, author, timestamp, parents를 최소 필드로 가진다.
    """

    def __init__(
        self, commit_hash, message, author, timestamp, parents, branch
    ):
        """커밋 정보를 저장한다. parents는 복사해서 보관한다."""
        self.hash = commit_hash
        self.message = message
        self.author = author
        self.timestamp = timestamp
        self.parents = list(parents)
        self.branch = branch

    def format_timestamp(self):
        """생성 시각을 'YYYY-MM-DD HH:MM:SS' 문자열로 만든다."""
        return self.timestamp.strftime("%Y-%m-%d %H:%M:%S")

    def __repr__(self):
        """디버깅용으로 해시, 메시지, 부모를 보여준다."""
        return (
            f"Commit(hash={self.hash!r}, message={self.message!r}, "
            f"parents={self.parents!r})"
        )
