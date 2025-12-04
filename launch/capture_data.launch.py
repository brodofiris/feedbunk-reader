#!/usr/bin/env python3

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        # Declare arguments
        DeclareLaunchArgument(
            'camera_name',
            default_value='camera',
            description='Camera unique name'
        ),
        
        # RealSense camera node with BOTH depth and color enabled
        Node(
            package='realsense2_camera',
            executable='realsense2_camera_node',
            name=LaunchConfiguration('camera_name'),
            namespace='',
            parameters=[{
                'enable_depth': True,
                'enable_color': True,  # RGB enabled for data capture
                'enable_infra1': False,
                'enable_infra2': False,
                'depth_module.profile': '640x480x30',
                'rgb_camera.profile': '640x480x30',
                'align_depth.enable': True,  # Align depth to color frame
                'pointcloud.enable': False,
            }],
            output='screen',
            emulate_tty=True,
        ),
        
        # Data capture node
        Node(
            package='realsense2_camera',  # Will run as standalone script
            executable='capture_data.py',
            name='data_capture',
            output='screen',
            emulate_tty=True,
        ),
    ])
