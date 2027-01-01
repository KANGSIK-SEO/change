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
        if not self.initialized:
            raise MiniGitError("Repository not initialized. Run INIT first.")

    def _generate_unique_hash(self, message, author, timestamp):
        """세션 내에서 유일한 6자리 해시를 생성한다(sha1 기반, 충돌 시 salt 증가)."""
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
        self.commits = {}
        self.branches = {"main": None}
        self.current_branch = "main"
        self.current_user = user_name
        self.index = InvertedIndex()
        self.initialized = True

    def create_branch(self, name):
        self._require_init()
        if name in self.branches:
            raise MiniGitError(f"Branch already exists: {name}")
        self.branches[name] = self.branches[self.current_branch]

    def switch_branch(self, name):
        self._require_init()
        if name not in self.branches:
            raise MiniGitError(f"Unknown branch: {name}")
        self.current_branch = name

    def commit(self, message):
        self._require_init()
        parent = self.branches[self.current_branch]
        parents = [parent] if parent else []
        return self._create_commit(message, parents)

    def log(self, sort_by=None):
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
        self._require_init()
        if hash1 not in self.commits:
            raise MiniGitError(f"Unknown commit: {hash1}")
        if hash2 not in self.commits:
            raise MiniGitError(f"Unknown commit: {hash2}")
        return shortest_path(self.commits, hash1, hash2)

    def ancestors(self, commit_hash):
        self._require_init()
        if commit_hash not in self.commits:
            raise MiniGitError(f"Unknown commit: {commit_hash}")
        hashes = find_ancestors(self.commits, commit_hash)
        commits_list = [self.commits[h] for h in hashes]
        return merge_sort(commits_list, key=lambda c: (c.timestamp, c.hash))

    def search_keyword(self, keyword):
        self._require_init()
        hashes = self.index.search_by_keyword(keyword)
        return self._hashes_to_sorted_commits(hashes)

    def search_author(self, author):
        self._require_init()
        hashes = self.index.search_by_author(author)
        return self._hashes_to_sorted_commits(hashes)

    def _hashes_to_sorted_commits(self, hashes):
        commits_list = [self.commits[h] for h in hashes]
        return merge_sort(commits_list, key=lambda c: (c.timestamp, c.hash))

    # ------------------------------------------------------------------
    # 보너스: merge
    # ------------------------------------------------------------------
    def merge_branch(self, branch_name):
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
