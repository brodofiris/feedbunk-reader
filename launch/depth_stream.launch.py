#!/usr/bin/env python3

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
import os


def generate_launch_description():
    # Get the RViz config file path
    pkg_dir = os.path.dirname(os.path.realpath(__file__))
    rviz_config = os.path.join(os.path.dirname(pkg_dir), 'rviz_config.rviz')
    
    return LaunchDescription([
        # Declare arguments
        DeclareLaunchArgument(
            'camera_name',
            default_value='camera',
            description='Camera unique name'
        ),
        
        DeclareLaunchArgument(
            'enable_depth',
            default_value='true',
            description='Enable depth stream'
        ),
        
        DeclareLaunchArgument(
            'enable_color',
            default_value='false',
            description='Enable RGB stream'
        ),
        
        # RealSense camera node
        Node(
            package='realsense2_camera',
            executable='realsense2_camera_node',
            name=LaunchConfiguration('camera_name'),
            namespace='',
            parameters=[{
                'enable_depth': LaunchConfiguration('enable_depth'),
                'enable_color': LaunchConfiguration('enable_color'),
                'enable_infra1': False,
                'enable_infra2': False,
                'depth_module.profile': '640x480x30',
                'align_depth.enable': False,
                'pointcloud.enable': False,
            }],
            output='screen',
            emulate_tty=True,
        ),
        
        # RViz2 for visualization
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', rviz_config],
            output='screen'
        ),
    ])
