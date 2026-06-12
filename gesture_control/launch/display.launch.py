import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
	ld = LaunchDescription()
	
	ld.add_action(Node(
		package='usb_cam',
		executable='usb_cam_node_exe',
	))

	ld.add_action(Node(
		package='gesture_control',
		executable='perception.py',
	))

	ld.add_action(Node(
		package='gesture_control',
		executable='interpretation',
		parameters=[{
			'lin_speed': 0.5, 
			'ang_speed': 1.0
			}],
	))

	ld.add_action(Node(
		package='robotont_simple_simulator',
		executable='simple_driver_node',
		name='driver',
	))

	ld.add_action(IncludeLaunchDescription(
		PythonLaunchDescriptionSource(
			os.path.join(get_package_share_directory('robotont_description'), 'launch/display_robot_model.launch.py')
		),
		launch_arguments={
			'rviz_fixed_frame': 'odom',
			'rviz_config': os.path.join(get_package_share_directory('gesture_control'), 'config', 'gesture.rviz')
		}.items()
	))

	return ld