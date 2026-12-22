# Jetson deployment preparation (not device-tested)
This portable simulation-only ARM64 CPU image is intended for a compatible Linux Jetson host. It does not access GPIO, ROS, motors, cameras or CUDA. Run on a Jetson only after confirming JetPack, OS and container compatibility. From immune_os, build with:
    docker build --platform linux/arm64 -f nvidia_suite/jetson/Dockerfile -t aegis-sim .
On Linux host networking permits the loopback-only service to remain accessible locally. Use an isolated writable audit data volume; never expose this unauthenticated gateway to the internet.
    docker run --rm --network host -v aegis-sim-audit:/data aegis-sim
The optional CUDA Warp backend requires a separately verified compatible Jetson driver, Python wheel and runtime. No Jetson hardware or GPU test was performed.
