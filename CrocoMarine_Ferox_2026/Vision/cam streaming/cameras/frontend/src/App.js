import React, { useState, useEffect } from 'react';
import CameraStream from './components/CameraStream';
import OAK from './components/oak';
import {Ros,Topic} from 'roslib';

function App() {
  const [cameraIds, setCameraIds] = useState(["lf", "oak", "rf", "rb", "dd", "lb","df"]);
  const [movingBack,setMovingBack]=useState(0)

useEffect(() => {
const ros = new Ros({
  url: 'ws://192.168.100.10:9090'
});
ros.on('connection', () => console.log('Connected!'));
ros.on('error', (error) => console.error(error));
ros.on('close', () => console.log('Connection closed.'));


// // Create a topic
const joyStick = new Topic({
  ros,
  name: '/joystick_to_main',
  messageType: 'custom_interfaces/msg/JoyRead'
});
// Subscribe

    joyStick.subscribe((msg) => {
         console.log('Received message on ' + joyStick.name + ': ' + msg.buttons);
         console.log("butoton is "+msg.buttons)
        if((msg.buttons>>8)&1){
          setMovingBack(1)
          console.log("moving back")
        }
        else{
          setMovingBack(0)
          console.log("moving front")
        }
    

})
}, [])

  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.key === "b") {
        // setCameraIds(["lb", "rabo", "rb", "lf", "dd", "rf","df"]);
        setMovingBack(1)
      } else {
        // setCameraIds(["lf", "oak", "rf", "lb", "dd", "rb", "df"]);
        setMovingBack(0)
      }
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, []);
useEffect(()=>{
  if (movingBack==1){
        setCameraIds(["rb", "rabo", "lb", "rf", "dd", "lf","df"]);

  }
  else{
        setCameraIds(["lf", "oak", "rf", "lb", "dd", "rb", "df"]);
  }
},[movingBack])

  // Main Container: 3 columns, 2 rows (each 50% height)
  const containerStyle = {
    display: 'grid',
    gridTemplateColumns: '1fr 1.555fr 1fr',
    gridTemplateRows: '50vh 50vh', 
    height: '100vh',
    width: '100vw',
    margin: 0,
    padding: 0,
    overflow: 'hidden'
  };

  // Middle Column Sub-grid: 2 rows with your specific ratio
  const middleColumnStyle = {
    display: 'grid',
    gridTemplateRows: '1.37fr 1fr',
    gridColumn: '2',
    gridRow: '1 / span 2'
  };

  const itemStyle = {
    width: '100%',
    height: '100%',
    overflow: 'hidden'
  };

  // Helper to render the correct component
  const renderCam = (id) => (
    <div key={id} style={itemStyle}>
      {id === "oak" ? <OAK /> : <CameraStream camId={id} flip={movingBack} />}
    </div>
  );

  return (
    <div className="App" style={containerStyle}>
      {/* 1. Left Column (First and Second Row) */}
      {renderCam(cameraIds[0])}
      
      {/* 2. Middle Column (Nested Grid for special height ratios) */}
      <div style={middleColumnStyle}>
        {renderCam(cameraIds[1])}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr'}}>
          {renderCam(cameraIds[4])}
          {renderCam(cameraIds[6])}
        </div>
        
      </div>

      {/* 3. Right Column (First and Second Row) */}
      {renderCam(cameraIds[2])}
      {renderCam(cameraIds[3])}
      {renderCam(cameraIds[5])}
    </div>
  );
}

export default App;
