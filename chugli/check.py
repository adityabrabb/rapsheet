"""Holds a repository against what is private."""
from collections.abc import Iterable
from dataclasses import dataclass, field

from .photos import says_where
from .private import MOST_WORDS, RUN, Private, runs, sentence
from .repo import Repo
from .signs import NOBODY, signs
from .words import words

MESSAGES = 'commit messages'
# ----- names of packages and the text of a licence are nobody's secret
LISTS = ('package-lock.json', '.lock', 'pnpm-lock.yaml', 'go.sum')
LICENCES = ('licen', 'copying', 'ofl')
SHOWN = 14


@dataclass
class Finding:
    """One thing that is private, and every place where it is public."""
    kind: str
    what: str
    sure: bool = True
    note: str = ''
    places: dict[str, str] = field(default_factory=dict)


class Check:
    """Collects the findings of one repository."""

    def __init__(self, private: Private, allow: Iterable[str]) -> None:
        self.private = private
        self.allow = {''.join(words(word)) for word in allow}
        self.found: dict[tuple[str, str], Finding] = {}
        self.unread: list[str] = []
        self.files = 0

    def add(self, kind: str, what: str, place: str, state: str = '',
            sure: bool = True, note: str = '') -> None:
        """Remember a finding. A place in use now beats an old version."""
        if ''.join(words(what)) in self.allow:
            return
        finding = self.found.setdefault((kind, what.lower()),
                                        Finding(kind, what, sure, note))
        if finding.places.get(place) != '':
            finding.places[place] = state

    def text(self, text: str, place: str, state: str = '') -> None:
        """Look for names, sentences and addresses in one text."""
        name = place.rsplit('/', 1)[-1].lower()
        if name.endswith(LISTS):
            return
        for kind, what in signs(text):
            self.add(kind, what, place, state)
        self.names(words(text), place, state)
        if not name.startswith(LICENCES):
            self.sentences(sentence(text), place, state)

    def names(self, parts: list[str], place: str, state: str) -> None:
        """Find names, however they are written: a_b, a-b, AB or "a b"."""
        known = self.private.names
        at = 0
        while at < len(parts):
            key, longest, size = '', '', 1
            for n, part in enumerate(parts[at:at + MOST_WORDS], 1):
                key += part
                if key in known:
                    longest, size = key, n
            if longest:
                self.add('name', known[longest], place, state,
                         longest in self.private.sure)
            at += size

    def sentences(self, parts: list[str], place: str, state: str) -> None:
        """Find words that stand in the same order in the notes."""
        known = self.private.runs
        start = None
        for i, run in enumerate([*runs(parts), None]):
            if run in known:
                start = i if start is None else start
            elif start is not None:
                same = parts[start:i + RUN - 1]
                what = ' '.join(same[:SHOWN])
                more = ' ...' if len(same) > SHOWN else ''
                self.add('same words as in your notes', f'"{what}{more}"',
                         place, state, note=known[runs(parts[start:])[0]])
                start = None

    def repo(self, repo: Repo) -> None:
        """Go through the commits and every version of every file."""
        commits = repo.commits()
        for (_, address), count in repo.people().items():
            if address and not NOBODY.search(address):
                self.add('e-mail address on the commits', address,
                         f'{count} of {commits} commits')
        self.text(repo.messages(), MESSAGES)
        for path, state, body in repo.files():
            self.files += 1
            self.names(words(path), path, state)
            if body is None:
                self.unread.append(path)
            elif says_where(body):
                self.add('photo that says where it was taken', path, path,
                         state)
            elif b'\0' not in body[:8000]:
                self.text(body.decode('utf-8', 'ignore'), path, state)
