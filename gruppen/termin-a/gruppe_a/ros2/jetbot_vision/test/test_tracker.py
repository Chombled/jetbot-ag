"""Exercise acquisition, alignment and target loss without ROS hardware."""

import unittest

from jetbot_vision.tracker import Mode, Tracker


class TrackerTest(unittest.TestCase):
    """Check transitions and both velocity components together."""

    def setUp(self):
        self.tracker = Tracker(image_width=100)

    def check_motion(self, now, mode, linear, angular):
        self.assertEqual(self.tracker.velocity(now, 0.1, 0.4), (linear, angular))
        self.assertEqual(self.tracker.mode, mode)

    def test_follow(self):
        for frame in range(2):
            self.tracker.observe(0, 20, 10, frame / 10)
            self.check_motion(frame / 10, Mode.FIND, 0, 0.4)
        self.tracker.observe(0, 20, 10, 0.2)
        self.check_motion(0.2, Mode.ALIGN, 0, 0.4)
        for x in (30, 40, 50):
            self.tracker.observe(x, 20, 10, 0.3)
            self.check_motion(0.3, Mode.DRIVE, 0.1, 0)
        self.tracker.observe(80, 20, 10, 0.4)
        self.check_motion(0.4, Mode.ALIGN, 0, -0.4)
        self.check_motion(1, Mode.FIND, 0, 0.4)

    def test_gap_resets_acquisition_even_without_timer(self):
        for t in (0, 0.1, 0.7):
            self.tracker.observe(40, 20, 10, t)
        self.check_motion(0.7, Mode.FIND, 0, 0.4)

    def test_invalid_box_resets_driving_and_debounce(self):
        for x, width, height in ((0, 0, 0), (0, 10, 0), (95, 10, 10)):
            with self.subTest(box=(x, width, height)):
                tracker = Tracker(image_width=100, confirm_frames=2)
                tracker.observe(40, 20, 10, 0)
                tracker.observe(40, 20, 10, 0.1)
                self.assertEqual(tracker.mode, Mode.DRIVE)
                tracker.observe(x, width, height, 0.2)
                self.assertEqual(tracker.velocity(0.2, 0.1, 0.4), (0, 0.4))
                tracker.observe(40, 20, 10, 0.3)
                self.assertEqual(tracker.mode, Mode.FIND)
