"""Exercise the optional model installer without requiring network access."""
import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import packs


def response(data, content_range=None):
    stream = io.BytesIO(data)
    stream.status = 206 if content_range else 200
    stream.headers = {"Content-Range": content_range} if content_range else {}
    return stream


class PackInstall(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(packs, "PACKS", root))
        self.target = root / "nllb/model.bin"
        self.url = "https://example.org/model.bin"
        self.digest = hashlib.sha256(b"abcdef").hexdigest()
        self.enterContext(patch.object(packs, "FILES", {
            "nllb/model.bin": [self.url, self.digest],
            "clip/model_quantized.onnx": ["https://example.org/other", self.digest],
        }))
        self.open_url = self.enterContext(patch("model_setup.urlopen"))

    def test_missing_weights_use_ranges_and_verified_files_are_reused(self):
        self.open_url.side_effect = [response(b"abc", "bytes 0-2/6"),
                                     response(b"def", "bytes 3-5/6")]
        packs.install(["nllb"])
        self.assertEqual(self.target.read_bytes(), b"abcdef")
        packs.install(["nllb"])
        self.assertEqual(self.open_url.call_count, 2)
        for call, start in zip(self.open_url.call_args_list, [0, 3]):
            request = call.args[0]
            self.assertEqual(request.full_url, self.url)
            self.assertTrue(request.get_header("Range").startswith(f"bytes={start}-"))

    def test_server_can_return_whole_file_after_interruption(self):
        self.open_url.side_effect = [OSError("interrupted"), response(b"abcdef")]
        packs.install(["nllb"])
        self.assertEqual(self.target.read_bytes(), b"abcdef")
        self.assertEqual(self.open_url.call_count, 2)

    def test_bad_download_is_discarded(self):
        self.open_url.return_value = response(b"corrupt")
        with self.assertRaisesRegex(SystemExit, "Checksum mismatch"):
            packs.install(["nllb"])
        self.assertEqual(list(self.target.parent.iterdir()), [])
