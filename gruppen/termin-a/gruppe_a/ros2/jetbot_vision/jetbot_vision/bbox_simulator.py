"""Publish a repeating target detection scenario on the follower's bbox topic."""

from itertools import cycle

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import RegionOfInterest


class BboxSimulator(Node):
    """Hold each simulated target position for two seconds at 10 Hz."""

    def __init__(self):
        super().__init__('bbox_simulator')
        self.image_width = self.declare_parameter('image_width', 224).value
        if self.image_width < 1:
            raise ValueError('image_width must be positive')
        # Horizontal centers as fractions of the frame. None means no detection.
        self.centers = cycle((None, 0.25, 0.5, 0.75))
        self.frames_left = 0
        self.publisher = self.create_publisher(RegionOfInterest, 'bbox', 1)
        self.create_timer(0.1, self.publish_box)

    def publish_box(self):
        """Publish one camera frame, using an empty ROI for target loss."""
        if self.frames_left == 0:
            self.center = next(self.centers)
            self.frames_left = 20
        self.frames_left -= 1
        box = RegionOfInterest()
        if self.center is not None:
            box.width = max(1, self.image_width // 5)
            box.height = box.width
            box.x_offset = round(self.center * self.image_width - box.width / 2)
        self.publisher.publish(box)


def main(args=None):
    """Run the simulated detector until interrupted."""
    rclpy.init(args=args)
    node = BboxSimulator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
