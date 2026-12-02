for i in {0..6}; do
    PORT=$((8081 + i))
    DEVICE="/dev/camera$i"
    
    echo "Starting stream for $DEVICE on port $PORT..."
    
    mjpg-streamer -i "/snap/mjpg-streamer/current/lib/mjpg-streamer/input_uvc.so -d $DEVICE -r 320x240 -f 30" \
                 -o "/snap/mjpg-streamer/current/lib/mjpg-streamer/output_http.so -p $PORT -w /snap/mjpg-streamer/current/share/mjpg-streamer/www" & 
done
