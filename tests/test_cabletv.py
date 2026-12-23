"""Tests for cabletv.py. No network needed.  Run: python -m unittest discover tests"""
import json
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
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
        self.assert_problem(self.make("tall.mp4", size="2560x1440"), "height is 1440")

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


class CropMaths(unittest.TestCase):
    def test_box(self):
        self.assertEqual(cabletv.crop_box(1280, 720), (540, 720, "x"))
        self.assertEqual(cabletv.crop_box(640, 360), (270, 360, "x"))
        self.assertEqual(cabletv.crop_box(406, 720), (406, 540, "y"))
        self.assertEqual(cabletv.crop_box(540, 720)[:2], (540, 720))

    def test_clamp(self):
        self.assertEqual([cabletv.clamp_offset(n, 740) for n in (-5, 101, 9999)], [0, 100, 740])


@unittest.skipUnless(cabletv.find_tool("ffmpeg"), "ffmpeg not installed")
class Crop(unittest.TestCase):
    make = Inspect.make

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.dir = root / "channels" / "01_lofi"
        self.dir.mkdir(parents=True)
        self.kept = root / "originals" / "01_lofi" / "a.mp4"
        for name, value in (("ROOT", root), ("CHANNELS", root / "channels"),
                            ("ORIGINALS", root / "originals")):
            patcher = mock.patch.object(cabletv, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def crop(self, *args):
        return cabletv.main(["crop", str(self.dir / "a.mp4"), *args])

    def size(self, path):
        info = cabletv.inspect(path)[0]
        return info["width"], info["height"]

    def test_crop_keeps_original_and_can_repeat(self):
        path = self.make("a.mp4")
        before = path.read_bytes()
        self.assertEqual(self.crop("--offset", "0"), 0)
        self.assertEqual(self.size(path), (1024, 768))
        self.assertEqual(self.kept.read_bytes(), before)
        first = path.read_bytes()
        self.assertEqual(self.crop("--offset", "740"), 0)  # again, from the original
        self.assertEqual(self.size(path), (1024, 768))
        self.assertNotEqual(path.read_bytes(), first)
        self.assertEqual(self.kept.read_bytes(), before)
        self.assertEqual([p.name for p in self.dir.iterdir()], ["a.mp4"])

    def test_new_download_does_not_replace_original_silently(self):
        self.make("a.mp4")
        self.crop("--offset", "0")
        before = self.kept.read_bytes()
        self.make("a.mp4", size="640x360")
        self.assertEqual(self.crop("--offset", "0"), 1)
        self.assertEqual(self.kept.read_bytes(), before)
        self.assertEqual(self.crop("--offset", "0", "--replace-original"), 0)
        self.assertEqual(self.size(self.kept), (640, 360))

    def test_turned_left_at_30_fps(self):
        # White band along the top of the picture: it must end up on the left of the file.
        path = self.dir / "a.mp4"
        subprocess.run([cabletv.find_tool("ffmpeg"), "-v", "error", "-f", "lavfi", "-i",
                        "color=black:size=1280x720:rate=60:duration=1,drawbox=h=200:color=white:t=fill",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)
        self.assertEqual(self.crop("--offset", "0"), 0)
        self.assertAlmostEqual(cabletv.inspect(path)[0]["fps"], 30, delta=0.5)
        row = subprocess.run([cabletv.find_tool("ffmpeg"), "-v", "error", "-i", str(path), "-vf",
                              "scale=8:1:flags=area,format=gray", "-frames:v", "1", "-f", "rawvideo", "-"],
                             capture_output=True, check=True).stdout
        self.assertGreater(row[0], 200)
        self.assertLess(row[-1], 50)

    def test_validate_wants_cropped_files(self):
        self.make("a.mp4")
        self.assertEqual(cabletv.main(["validate"]), 1)
        self.crop("--offset", "0")
        self.assertEqual(cabletv.main(["validate"]), 0)

    def test_failures_change_nothing(self):
        path = self.make("a.mp4")
        before = path.read_bytes()
        self.assertEqual(self.crop("--offset", "741"), 1)
        with mock.patch.object(cabletv, "encode_crop", side_effect=cabletv.ToolError("no")):
            self.assertEqual(self.crop("--offset", "0"), 1)
        with mock.patch.object(cabletv, "pick_offset", return_value=None):
            self.assertEqual(self.crop(), 1)
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse(self.kept.exists())

    def test_picker_server(self):
        path = self.dir / "a.mp4"
        path.write_bytes(bytes(range(200)))
        urls, answer = [], []
        opened = threading.Event()
        with mock.patch.object(cabletv.webbrowser, "open", lambda u: (urls.append(u), opened.set())):
            thread = threading.Thread(target=lambda: answer.append(
                cabletv.pick_offset(path, 1280, 720, (540, 720, "x"), 370)), daemon=True)
            thread.start()
            self.assertTrue(opened.wait(5))

        def get(url, **headers):
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=5) as r:
                return r.status, r.read()

        self.assertIn(b'"boxWidth": 540', get(urls[0])[1])
        self.assertEqual(get(urls[0] + "video", Range="bytes=10-19"), (206, bytes(range(10, 20))))
        self.assertEqual(get(urls[0] + "video", Range="bytes=-5"), (206, bytes(range(195, 200))))
        with self.assertRaises(urllib.error.HTTPError):  # needs the secret path
            get(re.sub(r"[^/]+/$", "", urls[0]) + "video")
        body = json.dumps({"offset": 120}).encode()
        urllib.request.urlopen(urls[0] + "save", data=body, timeout=5).close()
        thread.join(5)
        self.assertEqual(answer, [120])


if __name__ == "__main__":
    unittest.main()
