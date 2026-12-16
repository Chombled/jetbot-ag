from glob import glob

from setuptools import find_packages, setup

package_name = 'jetbot_vision'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch',
            ['launch/bbox_demo.launch.py', 'launch/yolo_follow.launch.py']),
        ('share/' + package_name + '/rviz', ['rviz/bbox_preview.rviz']),
        # Weights are git-ignored (*.pt): install whatever is in models/ locally.
        ('share/' + package_name + '/models', glob('models/*.pt')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='fabian-land',
    maintainer_email='fabian-land@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'bbox_follower = jetbot_vision.bbox_follower:main',
            'bbox_simulator = jetbot_vision.bbox_simulator:main',
            'jetbot_motor_driver = jetbot_vision.jetbot_motor_driver:main',
            'yolo_detector = jetbot_vision.yolo_detector:main',
        ],
    },
)
