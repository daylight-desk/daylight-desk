import pathlib
import subprocess
import unittest


class CollectionCheckTest(unittest.TestCase):
    def test_collection_metadata_rendering(self):
        result = subprocess.run(["node", str(pathlib.Path(__file__).with_name("collection_check_ui.cjs"))], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
