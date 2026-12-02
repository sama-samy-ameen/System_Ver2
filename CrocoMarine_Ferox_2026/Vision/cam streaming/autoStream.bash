#!/bin/bash

# --- Configuration ---
TMUX_SESSION="camStreaming"
                   


# --- Create new detached session with first pane (joystick node) ---
tmux new-session -d -s "$TMUX_SESSION" -n "main"

tmux send-keys -t "$TMUX_SESSION" "ros2 launch rosbridge_server rosbridge_websocket_launch.xml" C-m

# --- Split horizontally (or vertically) for GUI ---
tmux split-window -t "$TMUX_SESSION" -h   # use -v for vertical split
tmux send-keys -t "$TMUX_SESSION" "bash ~/Desktop/streaming/startStreamer.bash" C-m

# --- Split horizontally (or vertically) for GUI ---
tmux split-window -t "$TMUX_SESSION" -h   # use -v for vertical split
tmux send-keys -t "$TMUX_SESSION" "ros2 run depthai_ros_driver camera_node --ros-args   -p rgb.i_resolution:=480p   -p rgb.i_set_isp_scale:=true   -p rgb.i_isp_num:=1   -p rgb.i_isp_den:=3   -p nn.i_enable_nn:=false   -p rgb.i_fps:=30.0   -p stereo.i_fps:=25.0   -p rgb.qos_depth:=1   -p stereo.qos_depth:=1" C-m

# --- Split vertically for React Dashboard (npm start) ---
# This splits the active pane (the OAK-D one) vertically
tmux split-window -t "$TMUX_SESSION" -v
tmux send-keys -t "$TMUX_SESSION" "cd ~/Desktop/streaming/stream_all_cameras && npm start" C-m

# Optional: Balance the panes so they aren't cramped
tmux select-layout -t "$TMUX_SESSION" tiled
