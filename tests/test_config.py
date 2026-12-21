import os
import unittest
from unittest import mock

from lacuna_bq import config


class BenchmarkHandles(unittest.TestCase):
    def test_the_variable_replaces_the_placeholders(self):
        with mock.patch.dict(os.environ, {"BENCHMARK_HANDLES": " @one, @two ,"}):
            self.assertEqual(config.load()["benchmark_handles"], ["@one", "@two"])

    def test_without_it_the_file_is_used(self):
        with mock.patch.dict(os.environ, {"BENCHMARK_HANDLES": ""}):
            self.assertTrue(all(h.startswith("@your-") for h in config.load()["benchmark_handles"]))


if __name__ == "__main__":
    unittest.main()
