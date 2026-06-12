FROM ros:jazzy

WORKDIR /ws

COPY gesture_control src/gesture_control
COPY robotont_description src/robotont_description
COPY robotont_simple_simulator src/robotont_simple_simulator

RUN apt-get update && apt-get install -y \
	python3-pip \
	python3-colcon-common-extensions \
	ros-jazzy-usb-cam \
	ros-jazzy-image-pipeline \
	ros-jazzy-tf-transformations && \
	rosdep update && \
	rosdep install --from-paths src --ignore-src -r -y && \
	rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir --break-system-packages -r src/gesture_control/requirements.txt
RUN /bin/bash -c "source /opt/ros/jazzy/setup.bash && colcon build"

CMD ["/bin/bash", "-c",	"source /opt/ros/jazzy/setup.bash && source /ws/install/setup.bash && ros2 launch gesture_control display.launch.py"]
