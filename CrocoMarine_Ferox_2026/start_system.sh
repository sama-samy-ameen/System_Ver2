#!/bin/bash

SESSION="ferox"
PI_IP="192.168.100.10"

# Kill old session if exists
tmux has-session -t $SESSION 2>/dev/null && tmux kill-session -t $SESSION

# Create session
tmux new-session -d -s $SESSION -n "Ferox System"

# Split into 4 panes
tmux split-window -h -t $SESSION:0
tmux split-window -v -t $SESSION:0.0
tmux split-window -v -t $SESSION:0.1
tmux select-layout -t $SESSION:0 tiled

# ================= FERox SYSTEM =================

# Pane 0 - Joystick (local)
tmux send-keys -t $SESSION:0.0 "bash -i -c 'ros2 run joystick Joystick_Node'" C-m

# Pane 1 - GUI (local)
tmux send-keys -t $SESSION:0.1 "bash -i -c 'python3 ./gui/gui/gui.py &'" C-m

# Pane 2 - Pico (runs on Pi)
tmux send-keys -t $SESSION:0.2 \
"sshpass -p "pi" ssh pi@$PI_IP \"bash -i -c 'ros2 run pico Pico_Node'\"" C-m

# Pane 3 - IMU (runs on pi)
# tmux send-keys -t $SESSION:0.3 \
# "sshpass -p "pi" ssh pi@$PI_IP \"bash -i -c 'ros2 run bno BNO_Node_OAK'\"" C-m


tmux attach -t $SESSION
