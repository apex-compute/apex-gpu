import pathlib
import runpy
import tempfile
import unittest


smi = runpy.run_path(str(pathlib.Path(__file__).with_name("apexgpu-smi")))


class SmiTest(unittest.TestCase):
    def test_live_snapshot_and_alignment(self):
        with tempfile.TemporaryDirectory() as directory:
            device = pathlib.Path(directory) / "0000:02:00.0"
            connector = device / "drm/card12/card12-HDMI-A-1"
            connector.mkdir(parents=True)
            (connector / "status").write_text("connected\n")
            (connector / "enabled").write_text("enabled\n")
            (device / "current_link_speed").write_text("16.0 GT/s PCIe\n")
            (device / "current_link_width").write_text("8\n")
            (device / "profile").write_text("2\n")
            (device / "resource").write_text(
                "0x00000000a0000000 0x00000000a000ffff 0x0000000000040200\n"
                "0x0000000000000000 0x0000000000000000 0x0000000000000000\n"
                "0x0000004000000000 0x00000041ffffffff 0x000000000014220c\n")
            display = device / "display"
            display.mkdir()
            for name, value in (("status", "0x3"), ("vblank_count", "123456"),
                                ("underflow_lines", "7"), ("read_errors", "19")):
                (display / name).write_text(value + "\n")
            gpu = smi["snapshot"](device)
            self.assertEqual(gpu["name"], "APEX U50")
            self.assertEqual(gpu["memory"], "8192 MiB")
            self.assertEqual(gpu["display"], "On")
            self.assertEqual(gpu["vblank"], "123456")
            self.assertEqual(gpu["underflow"], "7")
            self.assertEqual(gpu["errors"], "19")
            self.assertEqual(gpu["outputs"], ["HDMI-A-1: connected, enabled"])
            gpu2 = dict(gpu, name="APEX U50" * 20, display="Off")
            text = smi["render"]([gpu, gpu2], "test time")
            self.assertIn("GPU 0  APEX U50", text)
            self.assertIn("Display: Off", text)
            self.assertIn("Link: 16.0 GT/s x8", text)
            self.assertIn("Read errors: 19", text)
            self.assertNotIn("utilization", text.lower())
            self.assertNotIn("N/A =", text)
            self.assertEqual({len(line) for line in text.splitlines()
                              if line.startswith(("|", "+"))}, {81})

    def test_board_from_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            device = pathlib.Path(directory)
            (device / "profile").write_text("3\n")
            self.assertEqual(smi["snapshot"](device)["name"], "APEX KT7")
            (device / "profile").unlink()
            self.assertEqual(smi["snapshot"](device)["name"], "APEX GPU")

    def test_missing_device(self):
        text = smi["render"]([], "test time")
        self.assertIn("No APEX GPUs bound", text)
        with tempfile.TemporaryDirectory() as directory:
            gpu = smi["snapshot"](pathlib.Path(directory))
            self.assertEqual(gpu["outputs"], ["No DRM display connector"])
            self.assertEqual(gpu["display"], "N/A")
            self.assertEqual(gpu["memory"], "N/A")
            self.assertIn("unavailable", gpu["note"])


if __name__ == "__main__":
    unittest.main()
