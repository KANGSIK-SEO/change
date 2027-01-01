"""Mini Git의 핵심 엔진: 저장소/브랜치 상태와 커밋 그래프를 관리한다."""

import hashlib
from datetime import datetime

from .commit import Commit
from .graph import find_ancestors, shortest_path, topological_order
from .index import InvertedIndex
from .sorting import merge_sort


class MiniGitError(Exception):
    """CLI가 그대로 사용자에게 출력하는 표준화된 에러 메시지를 담는다."""


class Repository:
    """하나의 Mini Git 세션(저장소) 상태를 관리하는 클래스.

    - commits: hash -> Commit (해시맵 기반 커밋 저장소, O(1) 조회)
    - branches: branch_name -> commit_hash(또는 아직 커밋이 없으면 None)
    - index: 역색인(keyword/author -> commit hash 집합)
    """

    def __init__(self):
        """아직 초기화되지 않은 빈 저장소를 만든다."""
        self.commits = {}
        self.branches = {}
        self.current_branch = None
        self.current_user = None
        self.index = InvertedIndex()
        self.initialized = False

    # ------------------------------------------------------------------
    # 내부 유틸리티
    # ------------------------------------------------------------------
    def _require_init(self):
        """INIT 전에 호출되면 에러를 낸다."""
        if not self.initialized:
            raise MiniGitError("Repository not initialized. Run INIT first.")

    def _generate_unique_hash(self, message, author, timestamp):
        """세션 내에서 유일한 6자리 해시를 생성한다.

        sha1 기반이며, 충돌하면 salt를 늘려 다시 만든다.
        """
        salt = 0
        while True:
            raw = f"{message}|{author}|{timestamp.isoformat()}|{salt}".encode(
                "utf-8"
            )
            candidate = hashlib.sha1(raw).hexdigest()[:6]
            if candidate not in self.commits:
                return candidate
            salt += 1

    def _create_commit(self, message, parents):
        """커밋을 만들어 저장하고 브랜치와 색인을 갱신한다."""
        timestamp = datetime.now()
        commit_hash = self._generate_unique_hash(
            message, self.current_user, timestamp
        )
        commit_obj = Commit(
            commit_hash,
            message,
            self.current_user,
            timestamp,
            parents,
            self.current_branch,
        )
        self.commits[commit_hash] = commit_obj
        self.branches[self.current_branch] = commit_hash
        self.index.add_commit(commit_obj)
        return commit_obj

    # ------------------------------------------------------------------
    # 명령어 구현
    # ------------------------------------------------------------------
    def init(self, user_name):
        """저장소를 비우고 main 브랜치와 사용자를 설정한다."""
        self.commits = {}
        self.branches = {"main": None}
        self.current_branch = "main"
        self.current_user = user_name
        self.index = InvertedIndex()
        self.initialized = True

    def create_branch(self, name):
        """현재 브랜치와 같은 커밋을 가리키는 새 브랜치를 만든다."""
        self._require_init()
        if name in self.branches:
            raise MiniGitError(f"Branch already exists: {name}")
        self.branches[name] = self.branches[self.current_branch]

    def switch_branch(self, name):
        """현재 브랜치를 바꾼다."""
        self._require_init()
        if name not in self.branches:
            raise MiniGitError(f"Unknown branch: {name}")
        self.current_branch = name

    def commit(self, message):
        """현재 브랜치의 마지막 커밋을 부모로 새 커밋을 만든다."""
        self._require_init()
        parent = self.branches[self.current_branch]
        parents = [parent] if parent else []
        return self._create_commit(message, parents)

    def log(self, sort_by=None):
        """전체 커밋을 위상 정렬 순서로 반환한다.

        sort_by가 'date'나 'author'이면 그 기준으로 정렬한다.
        """
        self._require_init()
        ordered = [self.commits[h] for h in topological_order(self.commits)]
        if sort_by is None:
            return ordered
        if sort_by == "date":
            return merge_sort(ordered, key=lambda c: (c.timestamp, c.hash))
        if sort_by == "author":
            return merge_sort(
                ordered, key=lambda c: (c.author.lower(), c.timestamp)
            )
        raise MiniGitError("Invalid args")

    def path(self, hash1, hash2):
        """두 커밋 사이의 최단 경로를 해시 리스트로 반환한다."""
        self._require_init()
        if hash1 not in self.commits:
            raise MiniGitError(f"Unknown commit: {hash1}")
        if hash2 not in self.commits:
            raise MiniGitError(f"Unknown commit: {hash2}")
        return shortest_path(self.commits, hash1, hash2)

    def ancestors(self, commit_hash):
        """커밋의 모든 조상을 시간순으로 반환한다."""
        self._require_init()
        if commit_hash not in self.commits:
            raise MiniGitError(f"Unknown commit: {commit_hash}")
        hashes = find_ancestors(self.commits, commit_hash)
        commits_list = [self.commits[h] for h in hashes]
        return merge_sort(commits_list, key=lambda c: (c.timestamp, c.hash))

    def search_keyword(self, keyword):
        """메시지에 키워드가 있는 커밋을 시간순으로 반환한다."""
        self._require_init()
        hashes = self.index.search_by_keyword(keyword)
        return self._hashes_to_sorted_commits(hashes)

    def search_author(self, author):
        """해당 작성자의 커밋을 시간순으로 반환한다."""
        self._require_init()
        hashes = self.index.search_by_author(author)
        return self._hashes_to_sorted_commits(hashes)

    def _hashes_to_sorted_commits(self, hashes):
        """해시 집합을 (시각, 해시) 순으로 정렬된 커밋 리스트로 바꾼다."""
        commits_list = [self.commits[h] for h in hashes]
        return merge_sort(commits_list, key=lambda c: (c.timestamp, c.hash))

    # ------------------------------------------------------------------
    # 보너스: merge
    # ------------------------------------------------------------------
    def merge_branch(self, branch_name):
        """두 브랜치의 마지막 커밋을 부모로 하는 머지 커밋을 만든다."""
        self._require_init()
        if branch_name not in self.branches:
            raise MiniGitError(f"Unknown branch: {branch_name}")
        if branch_name == self.current_branch:
            raise MiniGitError("Invalid args")
        current_head = self.branches[self.current_branch]
        other_head = self.branches[branch_name]
        parents = [h for h in (current_head, other_head) if h]
        message = f"Merge branch '{branch_name}' into {self.current_branch}"
        return self._create_commit(message, parents)
