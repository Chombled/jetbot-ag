"""Check box selection and scaling without loading a model."""

import unittest

from jetbot_vision.detection import best_box, scale_box


class DetectionTest(unittest.TestCase):
    """Boxes must always fit the tracker's frame."""

    def test_best_box_picks_highest_score(self):
        boxes = [(0, 0, 10, 10), (20, 20, 40, 40), (5, 5, 6, 6)]
        self.assertEqual(best_box(boxes, [0.6, 0.9, 0.7]), (20, 20, 40, 40))

    def test_best_box_empty(self):
        self.assertIsNone(best_box([], []))

    def test_scale_keeps_aspect(self):
        # 640x480 camera into a 224 wide frame: factor 0.35, height 168
        self.assertEqual(scale_box((320, 240, 640, 480), 640, 480, 224),
                         (112, 84, 112, 84))

    def test_scale_clips_to_frame(self):
        x, y, width, height = scale_box((-10, -5, 650, 500), 640, 480, 224)
        self.assertEqual((x, y), (0, 0))
        self.assertEqual(x + width, 224)
        self.assertEqual(y + height, 168)

    def test_scale_drops_vanishing_box(self):
        self.assertIsNone(scale_box((700, 10, 720, 20), 640, 480, 224))
        self.assertIsNone(scale_box((100, 10, 100.4, 20), 640, 480, 224))
