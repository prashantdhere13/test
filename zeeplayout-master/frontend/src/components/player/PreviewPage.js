import React, { useState, useEffect } from 'react';
import { Box, Container, Typography, Paper, Button, FormControl, InputLabel, Select, MenuItem } from '@mui/material';
import { ArrowBack as ArrowBackIcon } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import HLSPlayer from './HLSPlayer';
import { getPlayoutStatus } from '../../services/playoutService';

const PreviewPage = () => {
  const navigate = useNavigate();
  const [playoutStatus, setPlayoutStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [streamUrl, setStreamUrl] = useState('');
  
  // Fetch playout status on component mount
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        setLoading(true);
        const statusResult = await getPlayoutStatus();
        if (statusResult.success) {
          setPlayoutStatus(statusResult.data);
          
          // If HLS is the output format, set the stream URL
          if (statusResult.data.output_format === 'hls') {
            // Construct the HLS stream URL based on the backend configuration
            // This assumes the HLS segments are served from the same domain as the app
            const hlsPath = statusResult.data.hls_path || 'hls';
            setStreamUrl(`${window.location.origin}/${hlsPath}/playlist.m3u8`);
          }
        }
      } catch (error) {
        console.error('Error fetching playout status:', error);
      } finally {
        setLoading(false);
      }
    };
    
    fetchStatus();
    
    // Set up polling for playout status
    const intervalId = setInterval(fetchStatus, 5000); // Poll every 5 seconds
    
    // Clean up interval on component unmount
    return () => clearInterval(intervalId);
  }, []);
  
  const handleBack = () => {
    navigate(-1); // Go back to previous page
  };
  
  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Button 
        startIcon={<ArrowBackIcon />} 
        onClick={handleBack}
        sx={{ mb: 2 }}
      >
        Back to Dashboard
      </Button>
      
      <Paper elevation={3} sx={{ p: 3, mb: 4 }}>
        <Typography variant="h4" gutterBottom>
          Live Stream Preview
        </Typography>
        
        {loading ? (
          <Typography>Loading stream information...</Typography>
        ) : !playoutStatus || playoutStatus.status === 'stopped' ? (
          <Typography>No active stream available. Please start a playout with HLS output format.</Typography>
        ) : playoutStatus.output_format !== 'hls' ? (
          <Typography>Current playout is not using HLS format. Please start a playout with HLS output format.</Typography>
        ) : (
          <Box>
            <Typography variant="subtitle1" gutterBottom>
              Currently playing: {playoutStatus.current_item?.title || 'Unknown'}
            </Typography>
            <HLSPlayer 
              streamUrl={streamUrl} 
              title="Live Stream"
            />
            <Box sx={{ mt: 2 }}>
              <Typography variant="body2">
                Stream URL: {streamUrl}
              </Typography>
              <Typography variant="body2">
                Status: {playoutStatus.status}
              </Typography>
              {playoutStatus.current_playlist && (
                <Typography variant="body2">
                  Playlist: {playoutStatus.current_playlist}
                </Typography>
              )}
            </Box>
          </Box>
        )}
      </Paper>
    </Container>
  );
};

export default PreviewPage;