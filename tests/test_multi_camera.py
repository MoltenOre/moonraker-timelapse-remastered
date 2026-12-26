import os
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock

from component.timelapse import Timelapse


class MultiCameraTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.timelapse = Timelapse.__new__(Timelapse)
        self.timelapse.config = {
            "camera": "",
            "additional_cameras": "Side, Front, Back",
            "camera_switch_interval": 2,
            "gphoto2_camera_model": "",
            "snapshoturl": "http://localhost/default",
            "flip_x": False,
            "flip_y": False,
            "rotation": 0,
        }
        self.timelapse.temp_dir = self.tmp.name + os.sep
        self.timelapse.ffmpeg_binary_path = "ffmpeg"
        self.timelapse.wget_skip_cert = False
        self.timelapse.wget_timeout = 7.0
        self.timelapse.framecount = 0
        self.timelapse.camera_configs = []
        self.timelapse.per_frame_transforms_applied = False
        self.timelapse.takingframe = True
        self.timelapse.notify_event = Mock()
        self.shell = Mock()
        self.command = Mock()
        self.command.run = AsyncMock(return_value=True)
        self.shell.build_shell_command.return_value = self.command

        def camera(name, rotation=0):
            cam = Mock()
            cam.as_dict.return_value = {
                "snapshot_url": f"/{name}/snapshot",
                "flip_horizontal": False,
                "flip_vertical": False,
                "rotation": rotation,
            }
            return cam

        self.cameras = {
            "Side": camera("Side"),
            "Front": camera("Front"),
            "Back": camera("Back"),
        }
        webcam = Mock()
        webcam.get_webcams.return_value = self.cameras
        self.timelapse.server = Mock()
        self.timelapse.server.lookup_component.side_effect = (
            lambda name: {"webcam": webcam, "shell_command": self.shell}[name]
        )

    async def test_cycles_through_three_selected_cameras(self):
        for _ in range(7):
            await self.timelapse.newframe()
        urls = [
            call.args[0].split()[1]
            for call in self.shell.build_shell_command.call_args_list
        ]
        self.assertEqual(urls, [
            "http://localhost/Side/snapshot",
            "http://localhost/Side/snapshot",
            "http://localhost/Front/snapshot",
            "http://localhost/Front/snapshot",
            "http://localhost/Back/snapshot",
            "http://localhost/Back/snapshot",
            "http://localhost/Side/snapshot",
        ])
        self.assertEqual(self.timelapse.framecount, 7)
        self.command.run.assert_awaited_with(timeout=7.0, verbose=False)

    async def test_unknown_selection_fails_without_capture(self):
        self.timelapse.config["additional_cameras"] = "Missing"
        await self.timelapse.newframe()
        self.shell.build_shell_command.assert_not_called()
        self.assertEqual(self.timelapse.framecount, 0)
        self.assertEqual(
            self.timelapse.notify_event.call_args.args[0]["status"], "error"
        )

    async def test_selected_cameras_exclude_default(self):
        self.timelapse.config["additional_cameras"] = "Front, Back"
        self.timelapse.config["camera"] = "Side"
        await self.timelapse.newframe()
        command = self.shell.build_shell_command.call_args.args[0]
        self.assertIn("http://localhost/Front/snapshot", command)

    async def test_empty_selection_uses_default_camera(self):
        self.timelapse.config["additional_cameras"] = ""
        self.timelapse.getWebcamConfig = AsyncMock()
        await self.timelapse.newframe()
        command = self.shell.build_shell_command.call_args.args[0]
        self.assertIn("http://localhost/default", command)
        self.timelapse.getWebcamConfig.assert_awaited_once()

    async def test_gphoto_capture_is_run_once(self):
        self.timelapse.config["additional_cameras"] = ""
        self.timelapse.config["gphoto2_camera_model"] = "Nikon Model"
        self.timelapse.getWebcamConfig = AsyncMock()
        await self.timelapse.newframe()
        self.assertEqual(self.shell.build_shell_command.call_count, 1)
        self.assertIn("gphoto2 --camera 'Nikon Model'",
                      self.shell.build_shell_command.call_args.args[0])
        self.command.run.assert_awaited_once()

    async def test_mixed_gphoto_and_webcams_is_rejected(self):
        self.timelapse.config["gphoto2_camera_model"] = "Nikon Model"
        await self.timelapse.newframe()
        self.shell.build_shell_command.assert_not_called()
        self.assertEqual(
            self.timelapse.notify_event.call_args.args[0]["status"], "error"
        )

    async def test_untransformed_first_frame_marks_per_frame_mode(self):
        self.cameras["Front"].as_dict.return_value["rotation"] = 90
        await self.timelapse.newframe()
        self.assertTrue(self.timelapse.per_frame_transforms_applied)
        self.assertEqual(self.timelapse.framecount, 1)

    async def test_failed_transform_rejects_and_removes_frame(self):
        self.cameras["Side"].as_dict.return_value["rotation"] = 90
        frame = os.path.join(self.tmp.name, "frame000001.jpg")
        with open(frame, "wb") as file:
            file.write(b"frame")
        self.command.run.side_effect = [True, False]
        await self.timelapse.newframe()
        self.assertFalse(os.path.exists(frame))
        self.assertEqual(self.timelapse.framecount, 0)
        self.assertEqual(
            self.timelapse.notify_event.call_args.args[0]["status"], "error"
        )

    async def test_render_uses_selected_camera_transform(self):
        self.timelapse.config.update({
            "additional_cameras": "Front, Back",
            "duplicatelastframe": 0,
            "time_format_code": "%Y",
            "variable_fps": False,
            "output_framerate": 30,
            "constant_rate_factor": 23,
            "pixelformat": "yuv420p",
            "extraoutputparams": "",
        })
        self.cameras["Front"].as_dict.return_value["rotation"] = 90
        self.cameras["Back"].as_dict.return_value["rotation"] = 90
        with open(os.path.join(self.tmp.name, "frame000001.jpg"), "wb") as file:
            file.write(b"frame")
        self.timelapse.renderisrunning = False
        self.timelapse.ffmpeg_installed = True
        self.timelapse.byrendermacro = False
        self.timelapse.lastcmdreponse = ""
        self.timelapse.klippy_apis = Mock()
        self.timelapse.klippy_apis.query_objects = AsyncMock(return_value={})
        self.command.run.return_value = False

        result = await self.timelapse.render()

        self.assertIn("-vf 'transpose=1'", result["cmd"])


if __name__ == "__main__":
    unittest.main()
