import React, { useState, useEffect } from 'react';
import { Box, Typography, Paper, List, ListItem, ListItemText, ListItemSecondaryAction, IconButton, Button, Divider, Alert } from '@mui/material';
import { Delete as DeleteIcon, PlayArrow as PlayIcon } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { getCSVPlaylists, deleteCSVPlaylist } from '../../services/csvPlaylistService';
import { startSCTEPlayout } from '../../services/sctePlayoutService';
import ChannelSelector from '../channels/ChannelSelector';

const CSVPlaylistList = () => {
  const [playlists, setPlaylists] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [playoutMessage, setPlayoutMessage] = useState('');
  const [selectedChannelId, setSelectedChannelId] = useState('default');
  const navigate = useNavigate();

  useEffect(() => {
    fetchPlaylists();
  }, []);

  const fetchPlaylists = async () => {
    setLoading(true);
    setError('');
    
    try {
      const result = await getCSVPlaylists();
      if (result.success) {
        setPlaylists(result.data || []);
      } else {
        setError(result.message || 'Failed to fetch CSV playlists');
      }
    } catch (err) {
      setError('An unexpected error occurred. Please try again.');
      console.error('Fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (playlistId) => {
    if (window.confirm('Are you sure you want to delete this playlist?')) {
      try {
        const result = await deleteCSVPlaylist(playlistId);
        if (result.success) {
          // Remove the deleted playlist from the state
          setPlaylists(playlists.filter(playlist => playlist.id !== playlistId));
        } else {
          setError(result.message || 'Failed to delete playlist');
        }
      } catch (err) {
        setError('An unexpected error occurred while deleting the playlist.');
        console.error('Delete error:', err);
      }
    }
  };

  const handleStartPlayout = async (playlistId) => {
    try {
      const result = await startSCTEPlayout(playlistId, 'csv', selectedChannelId);
      if (result.success) {
        setPlayoutMessage(`SCTE playout started successfully on channel ${selectedChannelId}!`);
        // Navigate to dashboard to see playout status
        setTimeout(() => {
          navigate('/');
        }, 1500);
      } else {
        setError(result.message || 'Failed to start SCTE playout');
      }
    } catch (err) {
      setError('An unexpected error occurred while starting playout.');
      console.error('Playout error:', err);
    }
  };

  return (
    <Paper elevation={3} sx={{ p: 3, maxWidth: 800, mx: 'auto', mt: 4 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h5">CSV Playlists with SCTE Markers</Typography>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <ChannelSelector 
            value={selectedChannelId} 
            onChange={setSelectedChannelId} 
            sx={{ minWidth: 200 }}
          />
          <Button 
            variant="contained" 
            color="primary"
            onClick={() => navigate('/csv-playlists/upload')}
          >
            Upload New CSV
          </Button>
        </Box>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {playoutMessage && (
        <Alert severity="success" sx={{ mb: 2 }}>
          {playoutMessage}
        </Alert>
      )}

      {loading ? (
        <Typography>Loading playlists...</Typography>
      ) : playlists.length > 0 ? (
        <List>
          {playlists.map((playlist, index) => (
            <React.Fragment key={playlist.id}>
              {index > 0 && <Divider />}
              <ListItem>
                <ListItemText
                  primary={playlist.name}
                  secondary={
                    <>
                      <Typography component="span" variant="body2">
                        Date: {playlist.date} | Items: {playlist.items?.length || 0}
                      </Typography>
                      <br />
                      <Typography component="span" variant="body2" color="textSecondary">
                        SCTE Markers: {playlist.items?.filter(item => item.cue_point > 0).length || 0}
                      </Typography>
                    </>
                  }
                />
                <ListItemSecondaryAction>
                  <IconButton 
                    edge="end" 
                    aria-label="play"
                    onClick={() => handleStartPlayout(playlist.id)}
                    sx={{ mr: 1 }}
                  >
                    <PlayIcon />
                  </IconButton>
                  <IconButton 
                    edge="end" 
                    aria-label="delete"
                    onClick={() => handleDelete(playlist.id)}
                  >
                    <DeleteIcon />
                  </IconButton>
                </ListItemSecondaryAction>
              </ListItem>
            </React.Fragment>
          ))}
        </List>
      ) : (
        <Box sx={{ textAlign: 'center', py: 3 }}>
          <Typography variant="body1" gutterBottom>
            No CSV playlists found
          </Typography>
          <Typography variant="body2" color="textSecondary">
            Upload a CSV file to create a playlist with SCTE markers
          </Typography>
        </Box>
      )}

      <Box sx={{ mt: 4 }}>
        <Typography variant="h6" gutterBottom>
          About CSV Playlists with SCTE Markers
        </Typography>
        <Typography variant="body2" paragraph>
          CSV playlists allow you to define content with SCTE-35 markers for ad insertion. 
          Each row in the CSV represents a content segment with its duration and a cue point 
          for SCTE marker insertion.
        </Typography>
        <Typography variant="body2">
          When played out, the system will automatically insert SCTE-35 markers at the specified 
          cue points, enabling seamless ad slate playback during broadcast.
        </Typography>
      </Box>
    </Paper>
  );
};

export default CSVPlaylistList;