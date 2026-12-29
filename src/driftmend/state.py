"""What `run` keeps of a script: an example of each form, and a record of each run.

    .driftmend/transform.py/
        forms/1/example-0001/file/2019.xlsx   the file whose table was accepted
                            /table.csv        that table
               /last-0004/file/2022.xlsx      the last good file of that form
        pending/                              the last run that stopped
        runs/0004.json                        what was decided in each run, and why

The number of a folder is the run that wrote it. A new one is written whole before the
old one goes away, so a run that is cut in the middle leaves nothing half done.
"""

import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

FOLDER = ".driftmend"
_FILE = "file"
_TABLE = "table.csv"
_PENDING = "pending.json"


@dataclass(frozen=True, slots=True)
class Kept:
    """An Excel file that was kept, with the name that it had."""

    file: Path
    # The run that wrote it.
    number: int
    table: Path


@dataclass(frozen=True, slots=True)
class KnownForm:
    """One of the forms that a report had, and that the script reads well."""

    number: int
    example: Kept
    last: Kept


@dataclass(frozen=True, slots=True)
class Pending:
    """A table that was made and not delivered."""

    file: Path
    table: Path | None
    # The tables that the script makes now of each example, if they are others.
    examples: dict[int, Path]
    data: dict


class State:
    def __init__(self, script: Path, root: Path | None = None):
        root = root or script.resolve().parent / FOLDER
        self._root = root
        self.folder = root / script.name

    # forms

    def list_forms(self) -> list[KnownForm]:
        forms = []
        for folder in _list_numbered(self.folder / "forms"):
            example, last = (_find_kept(folder, kind) for kind in ("example", "last"))
            if example:
                forms.append(KnownForm(int(folder.name), example, last or example))
        return forms

    def add_form(self, run: int, file: Path, table: bytes) -> int:
        """Keep the first good file of a form, and its table."""
        known = _list_numbered(self.folder / "forms")
        number = int(known[-1].name) + 1 if known else 1
        self.set_example(number, run, file, table)
        return number

    def set_example(self, form: int, run: int, file: Path, table: bytes) -> None:
        self._keep(form, "example", run, file, table)

    def set_last(self, form: int, run: int, file: Path) -> None:
        self._keep(form, "last", run, file, None)

    def _keep(
        self, form: int, kind: str, run: int, file: Path, table: bytes | None
    ) -> None:
        folder = self._make(self.folder / "forms" / str(form))
        old = list(folder.glob(f"{kind}-*"))
        with tempfile.TemporaryDirectory(dir=folder, prefix=".") as temporary:
            new = Path(temporary, "new")
            _copy(file, new / _FILE)
            if table is not None:
                (new / _TABLE).write_bytes(table)
            target = folder / f"{kind}-{run:04}"
            if target.exists():
                # Twice in one run: the second one is the good one.
                old.remove(target)
                target.rename(Path(temporary, "old"))
            new.rename(target)
        for path in old:
            shutil.rmtree(path)

    # what stopped

    def set_pending(
        self,
        file: Path,
        table: bytes | None,
        examples: dict[int, bytes],
        data: dict,
    ) -> None:
        self.clear_pending()
        folder = self._make(self.folder / "pending")
        _copy(file, folder / _FILE)
        if table is not None:
            (folder / _TABLE).write_bytes(table)
        for form, content in examples.items():
            (folder / f"form-{form}.csv").write_bytes(content)
        # The last one: without it, there is nothing pending.
        write_whole(folder / _PENDING, json.dumps(data, ensure_ascii=False).encode())

    def get_pending(self) -> Pending | None:
        folder = self.folder / "pending"
        if not (folder / _PENDING).exists():
            return None
        table = folder / _TABLE
        return Pending(
            next((folder / _FILE).iterdir()),
            table if table.exists() else None,
            {int(p.stem.split("-")[1]): p for p in sorted(folder.glob("form-*.csv"))},
            json.loads((folder / _PENDING).read_text("utf-8")),
        )

    def clear_pending(self) -> None:
        folder = self.folder / "pending"
        if folder.exists():
            (folder / _PENDING).unlink(missing_ok=True)
            shutil.rmtree(folder)

    # records

    def start_run(self) -> int:
        """Take the next number, also if another run starts at the same time."""
        folder = self._make(self.folder / "runs")
        number = max((int(p.stem) for p in folder.glob("*.json")), default=0) + 1
        while True:
            try:
                (folder / f"{number:04}.json").open("x").close()
            except FileExistsError:
                number += 1
            else:
                return number

    def save_record(self, number: int, record: dict) -> None:
        content = json.dumps(record, ensure_ascii=False, indent=1).encode()
        write_whole(self.folder / "runs" / f"{number:04}.json", content)

    def list_records(self) -> list[dict]:
        paths = sorted((self.folder / "runs").glob("*.json"), key=lambda p: int(p.stem))
        # An empty one is of a run that was cut, or that has not finished.
        return [
            json.loads(text) if (text := path.read_text("utf-8")) else _cut(path)
            for path in paths
        ]

    def _make(self, folder: Path) -> Path:
        folder.mkdir(parents=True, exist_ok=True)
        ignore = self._root / ".gitignore"
        if not ignore.exists():
            # The files can be private.
            ignore.write_text("*\n")
        return folder


def write_whole(path: Path, content: bytes) -> None:
    """Write a file so that nobody can see half of it."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(content)
        # mkstemp only lets the user read it. It has to be like any other file.
        mask = os.umask(0)
        os.umask(mask)
        mode = path.stat().st_mode & 0o777 if path.exists() else 0o666 & ~mask
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


def _copy(file: Path, folder: Path) -> None:
    folder.mkdir(parents=True)
    shutil.copyfile(file, folder / file.name)


def _cut(path: Path) -> dict:
    return {"number": int(path.stem), "outcome": "not finished"}


def _list_numbered(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    paths = [path for path in folder.iterdir() if path.name.isdigit()]
    return sorted(paths, key=lambda path: int(path.name))


def _find_kept(folder: Path, kind: str) -> Kept | None:
    paths = sorted(folder.glob(f"{kind}-*"), key=lambda p: int(p.name.split("-")[1]))
    if not paths:
        return None
    path = paths[-1]
    number = int(path.name.split("-")[1])
    return Kept(next((path / _FILE).iterdir()), number, path / _TABLE)
