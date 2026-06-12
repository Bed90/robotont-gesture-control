# robotont-gesture-control
Building the container for the first time will take 5–7 minutes and requires around 5GB of free disk space. This step installs all ROS2 dependencies, Python packages, and compiles the workspace.
```bash
docker build -t gesture-control .
```

Before launching the container, you need to grant root permission to display windows on X server in order to display GUI (RViz).
```bash
xhost +local:root

sudo docker run -it --rm \
	--network host \
	--device /dev/video0 \
	--device /dev/dri \
	-e DISPLAY=$DISPLAY \
	-v /tmp/.X11-unix:/tmp/.X11-unix \
	gesture-control
```

* `--network host` - shares the host network so ROS2 discovery works
* `--device /dev/video0` - passes the webcam through to the container.
* `--device /dev/dri` - passes the GPU through for RViz hardware rendering.
* `-e DISPLAY=$DISPLAY` - tells the container which display to render on.
* `-v /tmp/.X11-unix:/tmp/.X11-unix` - mounts the X11 socket so GUI windows appear on your screen.
