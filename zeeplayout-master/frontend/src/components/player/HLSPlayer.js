import React, { useEffect, useRef } from 'react';
import Hls from 'hls.js';
import { Box, Typography, Paper } from '@mui/material';

const HLSPlayer = ({ streamUrl, title }) => {
  const videoRef = useRef(null);
  const hlsRef = useRef(null);

  useEffect(() => {
    const video = videoRef.current;

    // Function to initialize HLS
    const initializeHls = () => {
      if (Hls.isSupported() && video) {
        // Destroy existing HLS instance if it exists
        if (hlsRef.current) {
          hlsRef.current.destroy();
        }

        // Create new HLS instance
        const hls = new Hls({
          enableWorker: true,
          lowLatencyMode: true,
        });
        
        hlsRef.current = hls;
        
        // Bind HLS to video element
        hls.attachMedia(video);
        
        // Load source
        hls.on(Hls.Events.MEDIA_ATTACHED, () => {
          hls.loadSource(streamUrl);
        });
        
        // Handle errors
        hls.on(Hls.Events.ERROR, (event, data) => {
          console.error('HLS error:', data);
          if (data.fatal) {
            switch (data.type) {
              case Hls.ErrorTypes.NETWORK_ERROR:
                // Try to recover network error
                console.log('Fatal network error encountered, trying to recover');
                hls.startLoad();
                break;
              case Hls.ErrorTypes.MEDIA_ERROR:
                console.log('Fatal media error encountered, trying to recover');
                hls.recoverMediaError();
                break;
              default:
                // Cannot recover
                console.log('Fatal error, cannot recover');
                hls.destroy();
                break;
            }
          }
        });
      } else if (video && video.canPlayType('application/vnd.apple.mpegurl')) {
        // For browsers that support HLS natively (Safari)
        video.src = streamUrl;
      } else {
        console.error('HLS is not supported in this browser');
      }
    };

    if (streamUrl) {
      initializeHls();
    }

    // Cleanup on unmount
    return () => {
      if (hlsRef.current) {
        hlsRef.current.destroy();
      }
    };
  }, [streamUrl]);

  return (
    <Paper elevation={3} sx={{ p: 2, mb: 3 }}>
      {title && (
        <Typography variant="h6" gutterBottom>
          {title}
        </Typography>
      )}
      <Box sx={{ position: 'relative', paddingTop: '56.25%', width: '100%' }}>
        <video
          ref={videoRef}
          controls
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            width: '100%',
            height: '100%',
            backgroundColor: '#000',
          }}
        />
      </Box>
    </Paper>
  );
};

export default HLSPlayer;