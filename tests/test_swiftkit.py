"""SourceKit's view of Swift, through sourcekitd: its comments, run over the lines that follow one another, and a
string that holds `//` none of them."""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

from support import BroomCase

from broom import swiftkit
from broom.swiftkit import SwiftFile, comments, library, open_text


def text(*rows: str) -> str:
    """A file's text from its lines."""
    return "\n".join(rows) + "\n"


class SourceKitCase(BroomCase):
    def setUp(self) -> None:
        super().setUp()
        if library() is None:
            self.skipTest("sourcekitd missing")

    def read(self, *rows: str) -> SwiftFile:
        """SourceKit's view of a file of `rows`."""
        f = open_text(text(*rows))
        assert f is not None
        return f


class SwiftKitTest(SourceKitCase):
    def test_comments_run_over_lines_that_follow_one_another(self) -> None:
        f = self.read("// one", "// two", "let x = 1  // trailing", "// three", "/// doc", 'let s = "// not one"',
                      "/* block", "   still */")
        self.assertEqual([(c.line, c.end, len(c.texts), c.slashes, c.alone) for c in comments(f)],
                         [(1, 2, 2, True, True), (3, 3, 1, True, False), (4, 4, 1, True, True), (7, 8, 1, False, True)])


class SwiftKitInitTest(BroomCase):
    """Concurrent initialization of sourcekitd must serialize and initialize once."""

    def test_library_initializes_sourcekitd_once_across_threads(self) -> None:
        swiftkit._load_library.cache_clear()
        self.addCleanup(swiftkit._load_library.cache_clear)

        fw = self.tmp / "sourcekitd.framework" / "sourcekitd"
        fw.parent.mkdir(parents=True)
        fw.write_text("")

        sentinel = object()
        barrier = threading.Barrier(4)

        def slow_bind(lib: object) -> object:
            time.sleep(0.05)
            return lib

        with (
            mock.patch.object(swiftkit, "toolchain_lib", return_value=self.tmp),
            mock.patch.object(swiftkit.ctypes, "CDLL", return_value=sentinel),
            mock.patch.object(swiftkit, "bind", side_effect=slow_bind) as bind_mock,
            ThreadPoolExecutor(max_workers=4) as pool,
        ):
            def call() -> object:
                barrier.wait()
                return swiftkit.library()

            results = [fut.result() for fut in [pool.submit(call) for _ in range(4)]]

        self.assertTrue(all(r is sentinel for r in results))
        self.assertEqual(bind_mock.call_count, 1)
