import logging
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from expense_tracker import database

logging.disable(logging.CRITICAL)


class TempDBTestCase(unittest.TestCase):
    """Кожен тест працює з порожньою тимчасовою базою, справжня БД не чіпається."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        patcher = mock.patch.object(database, "get_db_path", return_value=self.tmp_path / "test.db")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self._tmp.cleanup)
