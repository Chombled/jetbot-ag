"""Launch simulated detections, tracking, dry motor output and the RViz preview."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node

from launch import LaunchDescription


def generate_launch_description():
    """Connect the follower to the dry driver on a demo-only velocity topic."""
    package = 'jetbot_vision'
    config = Path(get_package_share_directory(package)) / 'rviz' / 'bbox_preview.rviz'
    velocity = [('cmd_vel', 'bbox_demo/cmd_vel')]
    return LaunchDescription([
        Node(package=package, executable='bbox_simulator'),
        Node(package=package, executable='bbox_follower', remappings=velocity),
        Node(package=package, executable='jetbot_motor_driver', remappings=velocity,
             parameters=[{'backend': 'dry'}], output='screen'),
        Node(package='rviz2', executable='rviz2', arguments=['-d', str(config)]),
    ])
