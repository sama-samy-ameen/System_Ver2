// OAK.js
import React, { useEffect, useState, useRef } from "react";
// Import named exports instead of a default ROSLIB object
import { Ros, Topic } from "roslib";
import no_stream from "../images/no_stream.png";

const ROSBRIDGE_URL = "ws://192.168.100.10:9090";

function OAK() {
  const [frame, setFrame] = useState(null);
  const [recording, setRecording] = useState(false);
  const [hovered, setHovered] = useState(false);

  const canvasRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const rosRef = useRef(null);

  useEffect(() => {
    // 1. Initialize ROS connection using named Ros class
    const ros = new Ros({
      url: ROSBRIDGE_URL
    });

    ros.on("connection", () => {
      console.log("Connected to rosbridge websocket server.");
    });

    ros.on("error", (error) => {
      console.error("Error connecting to rosbridge websocket server: ", error);
    });

    ros.on("close", () => {
      console.log("Connection to rosbridge websocket server closed.");
    });

    rosRef.current = ros;

    // 2. Setup the Subscriber using named Topic class
    const imageTopic = new Topic({
      ros: ros,
      name: "/camera/rgb/image_raw/compressed",
      messageType: "sensor_msgs/msg/CompressedImage",
      queue_length : 1 // Limits the buffer size to 1

    });

    // 3. Receive and process the base64 compressed data payload
    imageTopic.subscribe((message) => {
      const imageSrc = `data:image/jpeg;base64,${message.data}`;
      setFrame(imageSrc);
      drawToCanvas(imageSrc);
    });

    // Clean up connections on component unmount
    return () => {
      imageTopic.unsubscribe();
      ros.close();
    };
  }, []);

  const drawToCanvas = (src) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const img = new Image();
    img.onload = () => {
      canvas.width = img.width;
      canvas.height = img.height;
      ctx.drawImage(img, 0, 0);
    };
    img.src = src;
  };

  const startRecording = () => {
    const canvas = canvasRef.current;
    const stream = canvas.captureStream(30);
    const mediaRecorder = new MediaRecorder(stream, { mimeType: "video/webm" });
    chunksRef.current = [];
    mediaRecorder.ondataavailable = (e) => e.data.size > 0 && chunksRef.current.push(e.data);
    mediaRecorder.onstop = () => {
      const blob = new Blob(chunksRef.current, { type: "video/webm" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `oak_recording_${Date.now()}.webm`;
      a.click();
    };
    mediaRecorder.start();
    mediaRecorderRef.current = mediaRecorder;
    setRecording(true);
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      setRecording(false);
    }
  };

  return (
    <div 
      style={{ 
        position: 'relative',
        height: "100%",
        top: "0",
        margin: '0',          
        padding: '0',
        lineHeight: '0',      
        overflow: 'hidden'    
      }} 
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <canvas ref={canvasRef} style={{ display: "none" }} />

      {/* Camera Label Overlay */}
      {hovered && (
        <h3 style={{ 
          position: 'absolute', top: '10px', left: '10px', 
          color: 'white', backgroundColor: 'rgba(0,0,0,0.5)', 
          padding: '5px', margin: 0, zIndex: 10, fontSize: '20px' 
        }}>
          Camera OAK (ROS 2)
        </h3>
      )}

      {/* Recording Controls Overlay */}
      {hovered && (
        <div style={{ 
          position: 'absolute', bottom: '10px', left: '50%', 
          transform: 'translateX(-50%)', zIndex: 20 
        }}>
          <button 
            onClick={!recording ? startRecording : stopRecording}
            style={{
              backgroundColor: recording ? '#ff4d4d' : '#4CAF50',
              color: 'white', border: 'none', padding: '5px 10px',
              borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold'
            }}
          >
            {recording ? "STOP REC" : "START REC"}
          </button>
        </div>
      )}

      <img
        src={frame || no_stream}
        alt="OAK Stream"
        style={{
          marginTop: 0,
          top: 0,
          marginBottom: 0,
          bottom: 0,
          width: "100%",
          height: "100%",
        }}
      />
    </div>
  );
}

export default OAK;
