"""ROS 2 adapter for one pixel-space target box per camera frame."""

from math import isfinite
from time import monotonic

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import RegionOfInterest

from jetbot_vision.tracker import Tracker


class BboxFollower(Node):
    """Publish differential-drive velocity commands at 10 Hz."""

    def __init__(self):
        super().__init__('bbox_follower')
        self.tracker = Tracker(
            image_width=self.declare_parameter('image_width', 224).value,
            confirm_frames=self.declare_parameter('confirm_frames', 3).value,
            tolerance=self.declare_parameter('center_tolerance', 0.10).value,
            timeout=self.declare_parameter('detection_timeout', 0.5).value,
        )
        self.forward_speed = self.declare_parameter('forward_speed', 0.08).value
        self.turn_speed = self.declare_parameter('turn_speed', 0.4).value
        if not all(isfinite(v) and v > 0 for v in (self.forward_speed, self.turn_speed)):
            raise ValueError('forward_speed and turn_speed must be positive and finite')
        self.publisher = self.create_publisher(Twist, 'cmd_vel', 1)
        self.create_subscription(RegionOfInterest, 'bbox', self.on_box,
                                 qos_profile_sensor_data)
        self.create_timer(0.1, self.publish_velocity)

    def on_box(self, box):
        """Update acquisition and alignment once per incoming box."""
        self.tracker.observe(box.x_offset, box.width, box.height, monotonic())

    def publish_velocity(self):
        """Refresh the current command and check for a stale target."""
        cmd = Twist()
        cmd.linear.x, cmd.angular.z = self.tracker.velocity(
            monotonic(), self.forward_speed, self.turn_speed)
        self.publisher.publish(cmd)


def main(args=None):
    """Run the follower until ROS shuts down."""
    rclpy.init(args=args)
    node = BboxFollower()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.publisher.publish(Twist())
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
