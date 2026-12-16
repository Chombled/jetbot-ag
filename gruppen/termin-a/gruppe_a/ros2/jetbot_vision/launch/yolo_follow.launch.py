"""
Follow the robot the trained YOLO model sees in the JetBot camera.

    ros2 launch jetbot_vision yolo_follow.launch.py
    ros2 launch jetbot_vision yolo_follow.launch.py dry_run:=false
    ros2 launch jetbot_vision yolo_follow.launch.py weights:=/path/to/other.pt

weights defaults to models/best.pt of this package (copied there before
colcon build; *.pt files are git-ignored, so they are not in the repo).

dry_run:=true (default) sends the follower's commands to a local dry motor
driver that only logs them. dry_run:=false publishes on /cmd_vel, where the
motor driver on the robot picks them up: the robot moves.
"""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from launch import LaunchDescription

SHARE = Path(get_package_share_directory('jetbot_vision'))
ARGUMENTS = {
    'weights': (str(SHARE / 'models' / 'best.pt'), 'trained model: .pt, .onnx or .engine'),
    'image_topic': ('/camera/image_raw', 'camera topic of jetbot_camera_node'),
    'compressed': ('true', 'use <image_topic>/compressed (recommended over WLAN)'),
    'target_class': ('jetbot', 'class to follow, empty for any class'),
    'confidence': ('0.5', 'minimum detection confidence'),
    'imgsz': ('640', 'inference size, 640 matches training; 320 is faster'),
    'device': ('', 'cpu, 0 for the first GPU, empty for automatic'),
    'image_width': ('224', 'frame width shared by detector and follower'),
    'dry_run': ('true', 'log motor commands instead of publishing /cmd_vel'),
    'rviz': ('false', 'show the detection preview in RViz'),
}


def generate_launch_description():
    """Connect camera, detector, follower and (optionally dry) motor output."""
    package = 'jetbot_vision'
    config = SHARE / 'rviz' / 'bbox_preview.rviz'
    arg = LaunchConfiguration
    dry_run = arg('dry_run')
    demo_velocity = [('cmd_vel', 'yolo_demo/cmd_vel')]
    image_width = {'image_width': ParameterValue(arg('image_width'), value_type=int)}

    detector = Node(package=package, executable='yolo_detector', output='screen', parameters=[{
        'weights': ParameterValue(arg('weights'), value_type=str),
        'image_topic': arg('image_topic'),
        'compressed': ParameterValue(arg('compressed'), value_type=bool),
        'target_class': ParameterValue(arg('target_class'), value_type=str),
        'confidence': ParameterValue(arg('confidence'), value_type=float),
        'imgsz': ParameterValue(arg('imgsz'), value_type=int),
        'device': ParameterValue(arg('device'), value_type=str),
    }, image_width])

    return LaunchDescription([
        *(DeclareLaunchArgument(name, default_value=default, description=text)
          for name, (default, text) in ARGUMENTS.items()),
        detector,
        Node(package=package, executable='bbox_follower', parameters=[image_width],
             remappings=demo_velocity, condition=IfCondition(dry_run)),
        Node(package=package, executable='jetbot_motor_driver', remappings=demo_velocity,
             parameters=[{'backend': 'dry'}], output='screen',
             condition=IfCondition(dry_run)),
        Node(package=package, executable='bbox_follower', parameters=[image_width],
             condition=UnlessCondition(dry_run)),
        Node(package='rviz2', executable='rviz2', arguments=['-d', str(config)],
             condition=IfCondition(arg('rviz'))),
    ])
