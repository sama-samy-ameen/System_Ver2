// CameraStream.js
import React, { useEffect, useState } from 'react';

import not_abjjjvailable from '../images/no_stream.png';



const camera_json = {
  "lf":   "http://192.168.100.10:8082/?action=stream",
  "rabo": "http://192.168.100.10:8081/?action=stream",
  "rb":   "http://192.168.100.10:8085/?action=stream",
  "dd":   "http://192.168.100.10:8087/?action=stream",
  "lb":   "http://192.168.100.10:8086/?action=stream",
  "rf":   "http://192.168.100.10:8084/?action=stream",
  "df":   "http://192.168.100.10:8083/?action=stream"
};


const CameraStream = ({ camId,flip }) => {
  const [imageSrc, setImageSrc] = useState('');
  const [hovered, setHovered] = useState(false);

// Determine transform logic
  let transformValue = 'none';
//edit this part if camera fixed in reversed way
  if ((flip && camId === 'dd') ) {
    transformValue = 'scaleY(-1)';
  } else if (camId=='rb' || camId=='df' || camId=="rabo" || camId=="dd" || camId=="lb") {
    // Corrected syntax: space-separated or using scale(x, y)
    transformValue = 'scale(-1, -1)'; 
  }




  return (
    <div 
      style={{ 
        position: 'relative', // Allows absolute positioning for the label
        height:"100%",
        top:"0",
        margin: '0',          // Remove margin so they "stick"
        padding: '0',
        lineHeight: '0',      // Removes tiny gap at bottom of images
        overflow: 'hidden'    // Keeps everything contained
      }} 
      onMouseEnter={() => setHovered(true)} 
      onMouseLeave={() => setHovered(false)}
    >
      {/* Overlaying the title so it doesn't push the image down */}
      {hovered && (
        <h3 style={{ 
          position: 'absolute', top: '10px', left: '10px', 
          color: 'white', backgroundColor: 'rgba(0,0,0,0.5)', 
          padding: '5px', margin: 0, zIndex: 10, fontSize: '20px' 
        }}>
          Camera {camId}
        </h3>
      )}

      <img 
  src={camera_json[camId] } 
  alt="..." 
  style={{ 
    marginTop:0,
    top:0,
    width:"100%",
    height:"100%",

    transform: transformValue
  

  }} 
/>
    </div>
  );
};
//    transform:( (flip&&camId=='dd')||camId=='rb'||camId=='rabo')?'scaleY(-1)':'scaleY(1)'
export default CameraStream;
