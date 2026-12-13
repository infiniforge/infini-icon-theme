"""Optimize finished theme SVGs when the SVGO CLI is installed."""

from pathlib import Path
import shutil
import subprocess
import tempfile


def optimize_icons(*groups: dict[str, bytes]) -> None:
    svgo = shutil.which("svgo")
    if svgo is None:
        return

    # Aliases and fallback assets can reuse the same image. Optimize it once.
    unique_images = dict.fromkeys(data for group in groups for data in group.values())
    if not unique_images:
        return

    config = Path(__file__).with_name("svgo.config.cjs").resolve()
    with tempfile.TemporaryDirectory(prefix="infini-icon-svgo-") as temp:
        paths = {data: Path(temp) / f"{index}.svg" for index, data in enumerate(unique_images)}
        for data, path in paths.items():
            path.write_bytes(data)
        subprocess.run([svgo, "--multipass", "--quiet", "--config", str(config),
                        "--folder", temp], check=True)
        optimized = {data: path.read_bytes() for data, path in paths.items()}

    for group in groups:
        for filename, data in group.items():
            group[filename] = optimized[data]
