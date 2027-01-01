"""역색인(Inverted Index).

일반적인 '전체 순회 검색'은 커밋이 N개일 때 O(N)이 걸린다. 역색인은
키워드/작성자 -> 커밋 해시 목록을 해시맵으로 미리 구축해 두므로, 조회가
평균 O(1)(목록 크기에 비례)로 끝난다. 즉 전체 커밋 수 N과 무관하게,
해당 키워드/작성자를 가진 커밋 수만큼만 비용이 든다.
"""


class InvertedIndex:
    """키워드 색인과 작성자 색인을 함께 관리한다.

    keyword -> {commit_hash, ...} 와 author -> {commit_hash, ...} 두 종류이다.
    """

    def __init__(self):
        """빈 색인 두 개를 만든다."""
        self._keyword_index = {}
        self._author_index = {}

    @staticmethod
    def tokenize(text):
        """공백 기준 분리 + 소문자 정규화."""
        return [token.lower() for token in text.split()]

    def add_commit(self, commit):
        """커밋 생성 시 호출되어 keyword/author 색인을 갱신한다."""
        for token in self.tokenize(commit.message):
            self._keyword_index.setdefault(token, set()).add(commit.hash)
        self._author_index.setdefault(commit.author.lower(), set()).add(
            commit.hash
        )

    def search_by_keyword(self, keyword):
        """keyword의 모든 토큰을 포함하는(AND) 커밋 해시 집합을 반환한다."""
        tokens = self.tokenize(keyword)
        if not tokens:
            return set()
        result = set(self._keyword_index.get(tokens[0], set()))
        for token in tokens[1:]:
            result &= self._keyword_index.get(token, set())
        return result

    def search_by_author(self, author):
        """작성자 이름(대소문자 무시)으로 커밋 해시 집합을 반환한다."""
        return set(self._author_index.get(author.lower(), set()))
