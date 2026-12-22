"""Reads every version of every file in a git repository."""
import os
import subprocess
import tempfile
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

BIG = 5_000_000
NOT_YET = 'not committed yet'
OLD = 'only in an old version'
NOW = ''
# ----- a repository's own settings must not start other programs
SAFE = ['-c', 'core.fsmonitor=false', '-c', 'log.showSignature=false',
        '-c', 'core.quotePath=false']
QUIET = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GIT_OPTIONAL_LOCKS': '0',
         'GIT_NO_LAZY_FETCH': '1'}


class Repo:
    """A repository on this computer."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        if self.git('rev-parse', '--git-dir') is None:
            raise ValueError(f'{folder} is not a git repository')

    def git(self, *args: str) -> str | None:
        """What git says, or None when it fails."""
        done = subprocess.run(
            ['git', *SAFE, '-C', str(self.folder), *args],
            capture_output=True, env=QUIET)
        if done.returncode:
            return None
        return done.stdout.decode('utf-8', 'replace')

    def lines(self, *args: str) -> list[str]:
        """What git says, line by line."""
        return (self.git(*args) or '').splitlines()

    def commits(self) -> int:
        """How many commits people can see."""
        return len(self.lines('rev-list', '--branches', '--tags'))

    def people(self) -> Counter:
        """Names and addresses on the commits, and on how many."""
        found: Counter = Counter()
        for line in self.lines('log', '--branches', '--tags',
                               '--format=%an%x00%ae%x00%cn%x00%ce'):
            author, wrote, committer, sent = (line.split('\0') + [''] * 4)[:4]
            found.update({(author, wrote), (committer, sent)})
        return found

    def messages(self) -> str:
        """All commit messages, and the names of branches and tags."""
        return ((self.git('log', '--branches', '--tags', '--format=%B') or '')
                + (self.git('for-each-ref', 'refs/heads', 'refs/tags',
                            '--format=%(refname:short) %(contents)') or ''))

    def files(self) -> Iterator[tuple[str, str, bytes | None]]:
        """Path, state and content. None stands for a file too big to read."""
        now = {line.split()[2] for line in
               self.lines('ls-tree', '-r', 'HEAD') if len(line.split()) > 2}
        paths = {}
        for line in self.lines('rev-list', '--objects', '--branches',
                               '--tags'):
            sha, _, path = line.partition(' ')
            if path:
                paths.setdefault(sha, path)
        for sha, body in self.blobs(list(paths)):
            yield paths[sha], NOW if sha in now else OLD, body
        yield from self.waiting()

    def blobs(self, shas: list[str]) -> Iterator[tuple[str, bytes | None]]:
        """The content of many files, one after the other."""
        if not shas:
            return
        with tempfile.TemporaryFile() as wanted:
            wanted.write('\n'.join(shas).encode() + b'\n')
            wanted.seek(0)
            git = subprocess.Popen(
                ['git', *SAFE, '-C', str(self.folder), 'cat-file', '--batch'],
                stdin=wanted, stdout=subprocess.PIPE, env=QUIET)
            with git.stdout as out:
                while head := out.readline():
                    sha, kind, *size = head.decode().split()
                    if not size:
                        continue
                    left = int(size[0])
                    # ----- skip() returns None, the sign for "too big"
                    body = out.read(left) if left <= BIG else skip(out, left)
                    out.read(1)
                    if kind == 'blob':
                        yield sha, body
            git.wait()

    def waiting(self) -> Iterator[tuple[str, str, bytes | None]]:
        """Files that the next commit could take along."""
        changed = self.lines('ls-files', '--modified', '--others',
                             '--exclude-standard')
        for name in changed:
            path = self.folder / name
            try:
                if path.is_file() and not path.is_symlink():
                    yield name, NOT_YET, (path.read_bytes() if
                                          path.stat().st_size <= BIG else None)
            except OSError:
                yield name, NOT_YET, None


def skip(out, left: int) -> None:
    """Pass over a file that is too big, without keeping it."""
    while left > 0 and (part := out.read(min(left, BIG))):
        left -= len(part)
