"""Tests for cabletv.py. No network needed.  Run: python -m unittest discover tools"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import cabletv


class Names(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.channels = Path(tmp.name)
        patcher = mock.patch.object(cabletv, "CHANNELS", self.channels)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_channel_names(self):
        for good in ("01_lofi", "0_short_clips", "12_japanese_city_pop"):
            self.assertEqual(cabletv.check_channel(good), good)
        for bad in ("lofi", "01-lofi", "01_", "_lofi", "01_../../x", "01_a\\b", "01_a:b"):
            with self.subTest(bad), self.assertRaises(cabletv.ToolError):
                cabletv.check_channel(bad)

    def test_channel_number_clash(self):
        (self.channels / "01_lofi").mkdir()
        cabletv.check_channel("01_lofi")
        with self.assertRaises(cabletv.ToolError):
            cabletv.check_channel("1_jazz")

    def test_filenames(self):
        cases = {
            'AC/DC: "Live" | 100%?': "AC DC Live 100%",
            "video.mp4": "video",
            "ends with dots...": "ends with dots",
            "con": "_con",
            "夜の東京 🌃": "夜の東京 🌃",
        }
        for title, expected in cases.items():
            self.assertEqual(cabletv.safe_filename(title), expected)
        with self.assertRaises(cabletv.ToolError):
            cabletv.safe_filename("???")

    def test_clock(self):
        self.assertEqual([cabletv.clock(s) for s in (5, 59.6, 2783, 3661)],
                         ["0:05", "1:00", "46:23", "1:01:01"])


@unittest.skipUnless(cabletv.find_tool("ffmpeg"), "ffmpeg not installed")
class Inspect(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.dir = Path(tmp.name)

    def make(self, name, size="1280x720", rate=30, codec="libx264", pix="yuv420p", audio=True):
        path = self.dir / name
        cmd = [cabletv.find_tool("ffmpeg"), "-v", "error", "-y",
               "-f", "lavfi", "-i", f"testsrc=size={size}:rate={rate}:duration=2"]
        if audio:
            cmd += ["-f", "lavfi", "-i", "sine=duration=2", "-c:a", "aac"]
        cmd += ["-c:v", codec, "-pix_fmt", pix, "-movflags", "+faststart", str(path)]
        subprocess.run(cmd, check=True)
        return path

    def test_good_file(self):
        info, problems, warnings = cabletv.inspect(self.make("good.mp4"), 2)
        self.assertEqual((problems, warnings), ([], []))
        self.assertEqual((info["codec"], info["width"], info["height"]), ("h264", 1280, 720))

    def assert_problem(self, path, text, expected=None):
        problems = cabletv.inspect(path, expected)[1]
        self.assertTrue(any(text in p for p in problems), problems)

    def test_wrong_codec(self):
        self.assert_problem(self.make("mpeg4.mp4", codec="mpeg4"), "needs h264")

    def test_too_tall(self):
        self.assert_problem(self.make("tall.mp4", size="1920x1080"), "height is 1080")

    def test_wrong_pixel_format(self):
        self.assert_problem(self.make("444.mp4", pix="yuv444p"), "pixel format")

    def test_wrong_duration(self):
        self.assert_problem(self.make("short.mp4"), "source lasts 60s", 60)

    def test_truncated_and_empty(self):
        data = self.make("whole.mp4").read_bytes()
        cut = self.dir / "cut.mp4"
        cut.write_bytes(data[: len(data) * 2 // 3])
        self.assertTrue(cabletv.inspect(cut)[1])
        empty = self.dir / "empty.mp4"
        empty.touch()
        self.assert_problem(empty, "unreadable")

    def test_warnings(self):
        path = self.make("warn.mp4", size="640x360", rate=60, audio=False)
        _, problems, warnings = cabletv.inspect(path)
        self.assertEqual(problems, [])
        self.assertEqual(len(warnings), 3)


if __name__ == "__main__":
    unittest.main()
