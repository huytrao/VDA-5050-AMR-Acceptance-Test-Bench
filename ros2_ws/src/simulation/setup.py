import os
from glob import glob

from setuptools import setup

package_name = 'simulation'

setup(
    name=package_name,
    version='0.0.1',
    packages=[],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'worlds'),
            glob('gazebo_warehouse/worlds/*.world')),
        (os.path.join('share', package_name, 'models', 'blocking_obstacle'),
            glob('gazebo_warehouse/models/blocking_obstacle/*')),
        (os.path.join('share', package_name, 'config'),
            glob('gazebo_warehouse/config/*.yaml')),
        (os.path.join('share', package_name, 'maps'),
            glob('gazebo_warehouse/maps/*')),
        (os.path.join('share', package_name, 'launch'),
            glob('gazebo_warehouse/launch/*.launch.py')),
        (os.path.join('share', package_name, 'scenarios'),
            glob('scenarios/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='VDA 5050 AMR Acceptance Test Bench',
    maintainer_email='traohuy098@gmail.com',
    description='Gazebo warehouse world and scenario definitions for the acceptance test bench.',
    license='MIT',
    tests_require=['pytest'],
)
