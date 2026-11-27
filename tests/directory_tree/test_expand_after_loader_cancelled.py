import asyncio
from pathlib import Path

from textual.app import App, ComposeResult
from textual.widgets import DirectoryTree


class DirectoryTreeApp(App[None]):
    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path

    def compose(self) -> ComposeResult:
        yield DirectoryTree(self.path)


async def test_expand_after_loader_cancelled_does_not_block_exit(
    tmp_path: Path,
) -> None:
    """Expanding a folder after the _loader worker is cancelled must not block app exit.

    https://github.com/Textualize/textual/issues/6799
    """
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "file.txt").write_text("x")
    app = DirectoryTreeApp(tmp_path)
    async with app.run_test() as pilot:
        tree = app.query_one(DirectoryTree)
        await pilot.pause(0.5)  # the root has loaded
        sub = next(node for node in tree.root.children if node.label.plain == "sub")
        # As happens while the app shuts down.
        app.workers.cancel_group(tree, "_loader")
        sub.expand()
        await pilot.pause()
    # If the bug is present, exiting the `run_test()` context above hangs forever.


async def test_expand_still_loads_children(tmp_path: Path) -> None:
    """Expanding a folder still loads its contents when the loader is running."""
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "file.txt").write_text("x")
    app = DirectoryTreeApp(tmp_path)
    async with app.run_test() as pilot:
        tree = app.query_one(DirectoryTree)
        await pilot.pause(0.5)  # the root has loaded
        sub = next(node for node in tree.root.children if node.label.plain == "sub")
        sub.expand()
        # Wait until the loader has populated the expanded node.
        for _ in range(100):
            if any(node.label.plain == "file.txt" for node in sub.children):
                break
            await asyncio.sleep(0.05)
        assert any(node.label.plain == "file.txt" for node in sub.children)
