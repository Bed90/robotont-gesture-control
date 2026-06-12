cmake_minimum_required(VERSION 3.8)
project(gesture_control)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

find_package(rclcpp REQUIRED)
find_package(rclpy REQUIRED)

find_package(geometry_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(std_msgs REQUIRED)
find_package(cv_bridge REQUIRED)

# Cpp nodes
add_executable(interpretation src/interpretation.cpp)
ament_target_dependencies(interpretation rclcpp std_msgs geometry_msgs)

install(TARGETS interpretation
  DESTINATION lib/${PROJECT_NAME}
)

# Python nodes
ament_python_install_package(${PROJECT_NAME})

install(PROGRAMS
  scripts/perception.py
  DESTINATION lib/${PROJECT_NAME}
)

# Launch files
install(DIRECTORY
  launch config
  DESTINATION share/${PROJECT_NAME}/
)

ament_package()
