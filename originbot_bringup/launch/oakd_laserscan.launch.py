#!/usr/bin/python3

# Copyright (c) 2024, www.guyuehome.com
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, GroupAction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, TextSubstitution
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node, PushRosNamespace
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    # Configurable arguments so this can adapt to different DepthAI setups
    use_depthai_driver = DeclareLaunchArgument(
        'use_depthai_driver', default_value=TextSubstitution(text='true'),
        description='Start depthai_ros_driver camera.launch.py for OAK-D')

    oak_ns = DeclareLaunchArgument(
        'oak_namespace', default_value=TextSubstitution(text='oak'),
        description='ROS namespace for OAK-D nodes')

    depth_topic = DeclareLaunchArgument(
        'depth_topic', default_value=TextSubstitution(text='/oak/depth/image_raw'),
        description='Depth image topic to convert to LaserScan')

    camera_info_topic = DeclareLaunchArgument(
        'camera_info_topic', default_value=TextSubstitution(text='/oak/depth/camera_info'),
        description='Camera info topic associated with the depth stream')

    output_scan_topic = DeclareLaunchArgument(
        'output_scan_topic', default_value=TextSubstitution(text='/scan'),
        description='LaserScan output topic (Nav2 expects /scan)')

    output_frame_id = DeclareLaunchArgument(
        'output_frame_id', default_value=TextSubstitution(text='camera_link'),
        description='Frame id to set on LaserScan (must exist in TF)')

    # Optionally include the DepthAI driver launch (requires depthai_ros_driver to be installed)
    depthai_include = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('depthai_ros_driver'),
                'launch', 'camera.launch.py'
            )
        ),
        condition=IfCondition(LaunchConfiguration('use_depthai_driver')),
    )

    # Convert depth image + camera info into a 2D LaserScan for Nav2/AMCL
    depth_to_scan = Node(
        package='depthimage_to_laserscan',
        executable='depthimage_to_laserscan_node',
        name='depthimage_to_laserscan',
        remappings=[
            ('depth', LaunchConfiguration('depth_topic')),
            ('camera_info', LaunchConfiguration('camera_info_topic')),
            ('scan', LaunchConfiguration('output_scan_topic')),
        ],
        parameters=[
            {'output_frame_id': LaunchConfiguration('output_frame_id')},
            {'range_min': 0.1},
            {'range_max': 3.0},
            {'scan_time': 0.033},   # ~30 FPS
            # Optional: restrict vertical band to reduce noise; uncomment to use a fixed height
            # {'scan_height': 10},
        ],
        arguments=['--ros-args', '--log-level', 'warn']
    )

    return LaunchDescription([
        use_depthai_driver,
        oak_ns,
        depth_topic,
        camera_info_topic,
        output_scan_topic,
        output_frame_id,
        GroupAction([
            PushRosNamespace(LaunchConfiguration('oak_namespace')),
        ]),
        depthai_include,
        depth_to_scan,
    ])


if __name__ == '__main__':
    generate_launch_description()

