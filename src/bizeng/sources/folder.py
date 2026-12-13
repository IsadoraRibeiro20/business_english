"""Folder source: Portuguese `.md` / `.txt` / `.vtt` files the user drops in a folder.

The id is a hash of the file content (same as the manual source), so a file is
processed once even if renamed; editing it makes it a new lesson.
"""

from datetime import UTC, datetime
from pathlib import Path

from bizeng.models import Meeting
from bizeng.sources.manual import meeting_id_for
from bizeng.sources.vtt import parse_vtt

SUFFIXES = {".md", ".txt", ".vtt"}


def load_file(path: Path) -> Meeting:
    raw = path.read_text("utf-8-sig")
    if not raw.strip():
        raise ValueError(f"Empty file: {path.name}")
    started = datetime.fromtimestamp(path.stat().st_mtime, UTC)
    title = path.stem.replace("_", " ").replace("-", " ").strip()
    if path.suffix.lower() == ".vtt":
        segments = parse_vtt(raw)
        if not segments:
            raise ValueError(f"No captions found in {path.name}")
        body = "\n".join(s.text for s in segments)
        return Meeting(
            id=meeting_id_for(body), title=title, started_at=started,
            transcript=segments, source="folder", path=str(path),
            attendees=sorted({s.speaker for s in segments if s.speaker}),
        )
    return Meeting(
        id=meeting_id_for(raw), title=title, started_at=started,
        notes_md=raw.strip(), source="folder", path=str(path),
    )


class FolderSource:
    def __init__(self, folder: str | Path):
        self.folder = Path(folder).expanduser()

    def _files(self) -> list[Path]:
        if not self.folder.is_dir():
            raise FileNotFoundError(f"Topics folder not found: {self.folder}")
        files = [p for p in self.folder.iterdir()
                 if p.is_file() and p.suffix.lower() in SUFFIXES and not p.name.startswith(".")]
        return sorted(files, key=lambda p: (p.stat().st_mtime, p.name))

    def all(self) -> list[Meeting]:
        out: list[Meeting] = []
        for p in self._files():
            try:
                out.append(load_file(p))
            except ValueError:
                continue  # empty/invalid files are skipped, not fatal
        return out

    def latest(self) -> Meeting | None:
        items = self.all()
        return items[-1] if items else None

    def since(self, ts: datetime) -> list[Meeting]:
        return [m for m in self.all() if m.started_at >= ts]

    def pending(self, done_ids: set[str]) -> list[Meeting]:
        """Files without a lesson yet, oldest first."""
        return [m for m in self.all() if m.id not in done_ids]
