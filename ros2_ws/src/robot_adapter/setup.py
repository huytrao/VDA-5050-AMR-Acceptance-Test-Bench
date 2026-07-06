import os
from glob import glob

from setuptools import setup

package_name = 'robot_adapter'

setup(
    name=package_name,
    version='0.0.1',
    packages=['vda5050_to_ros2', 'ros2_to_vda5050'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools', 'paho-mqtt'],
    zip_safe=True,
    maintainer='VDA 5050 AMR Acceptance Test Bench',
    maintainer_email='traohuy098@gmail.com',
    description='VDA 5050 to ROS 2 Nav2 translation, both directions.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'vda5050_to_ros2_node = vda5050_to_ros2.node:main',
            'ros2_to_vda5050_node = ros2_to_vda5050.node:main',
        ],
    },
)
