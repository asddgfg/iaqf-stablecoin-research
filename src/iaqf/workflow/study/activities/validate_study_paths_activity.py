"""Check the full study's input and final publication locations before acquisition."""

from pathlib import Path


def validate_study_paths(data_dir: Path, output_dir: Path) -> None:
    """Reject aliases that would mix raw evidence with the generated results.

    Children receive a private staging path. Only the parent can check their
    final destination against the raw input, including paths reached by symlink.
    """
    raw = data_dir.resolve()
    output = output_dir.resolve()
    if output.is_relative_to(raw) or raw.is_relative_to((output / "cleaned").resolve()):
        raise ValueError(
            "Keep raw inputs separate from the generated results/cleaned directory."
        )
