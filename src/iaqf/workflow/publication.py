"""Publish a completed study run while preserving unrelated or previous results."""

import hashlib
import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir


@contextmanager
def publication_lock(destination: Path) -> Iterator[None]:
    """Serialize local publishers targeting the same resolved results directory.

    The OS releases the lock when the handle closes, even after a process exit.
    Its identifying file stays in the system temp directory, outside the study.
    """
    identity = os.path.normcase(str(destination.resolve())).encode("utf-8")
    digest = hashlib.sha256(identity).hexdigest()
    lock_path = Path(gettempdir()) / f"iaqf-publish-{digest}.lock"
    with lock_path.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield


@contextmanager
def result_workspace(destination: Path) -> Iterator[Path]:
    """Create scratch space on the destination volume and discard it on exit."""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination, prefix=".iaqf-run-") as workspace:
        yield Path(workspace)


@contextmanager
def staged_results(
    destination: Path, *, preserve_existing: bool = False
) -> Iterator[Path]:
    """Collect one workflow's products privately and publish only on success.

    A child can publish into its parent's staging directory. The parent then
    commits all children together. A standalone run commits to its own caller's
    destination, so the very same child has both execution modes.
    """
    with result_workspace(destination) as staged:
        yield staged
        publish_results(staged, Path(destination), preserve_existing=preserve_existing)


def publish_results(
    staged: Path, destination: Path, *, preserve_existing: bool = False
) -> None:
    """Replace only staged products, rolling back a failed replacement.

    Staging takes place on the destination filesystem so each Path.replace is
    atomic. Readers opening multiple files should do so after the CLI finishes.
    """
    files = sorted(
        path.relative_to(staged) for path in staged.rglob("*") if path.is_file()
    )
    destination.mkdir(parents=True, exist_ok=True)
    with publication_lock(destination), TemporaryDirectory(dir=staged) as temp:
        if preserve_existing:
            # Another downloader may have filled the cache during our request.
            # Decide under the same lock that protects the ensuing replacements.
            files = [path for path in files if not (destination / path).exists()]
        backup_dir = Path(temp)
        # Complete all backups first. A permission or disk-space error here
        # leaves the previously published run intact.
        for relative in files:
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                backup = backup_dir / relative
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, backup)

        published = []
        try:
            for relative in files:
                (staged / relative).replace(destination / relative)
                published.append(relative)
        except BaseException:
            # Include interrupts: clean up new files and restore exactly the
            # files this run replaced, keeping any user's extra outputs intact.
            for relative in reversed(published):
                target, backup = destination / relative, backup_dir / relative
                if backup.exists():
                    backup.replace(target)
                else:
                    target.unlink()
            raise
