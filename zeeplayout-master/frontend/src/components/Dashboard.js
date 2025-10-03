import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Grid,
  Paper,
  Typography,
  Button,
  Card,
  CardContent,
  CardActions,
  Divider,
  List,
  ListItem,
  ListItemText,
  CircularProgress,
} from '@mui/material';
import {
  PlayArrow as PlayIcon,
  Pause as PauseIcon,
  Stop as StopIcon,
  Movie as MovieIcon,
  PlaylistPlay as PlaylistIcon,
  InsertDriveFile as CSVIcon,
  Settings as SettingsIcon
} from '@mui/icons-material';

// Import channel selector
import ChannelSelector from './channels/ChannelSelector';

// Import services
import { getPlaylists } from '../services/playlistService';
import { getMediaItems } from '../services/mediaService';
import { getPlayoutStatus, startPlayout, stopPlayout, pausePlayout, resumePlayout } from '../services/playoutService';

const Dashboard = () => {
  const [playlists, setPlaylists] = useState([]);
  const [mediaItems, setMediaItems] = useState([]);
  const [playoutStatus, setPlayoutStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedChannelId, setSelectedChannelId] = useState('default');
  const navigate = useNavigate();

  // Fetch data on component mount
  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        
        // Fetch playlists
        const playlistsResult = await getPlaylists();
        if (playlistsResult.success) {
          setPlaylists(playlistsResult.data || []);
        }
        
        // Fetch media items
        const mediaResult = await getMediaItems();
        if (mediaResult.success) {
          setMediaItems(mediaResult.data || []);
        }
        
        // Fetch playout status
        const statusResult = await getPlayoutStatus(selectedChannelId);
        if (statusResult.success) {
          setPlayoutStatus(statusResult.data);
        }
      } catch (error) {
        console.error('Error fetching dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };
    
    fetchData();
    
    // Set up polling for playout status
    const intervalId = setInterval(async () => {
      try {
        const statusResult = await getPlayoutStatus(selectedChannelId);
        if (statusResult.success) {
          setPlayoutStatus(statusResult.data);
        }
      } catch (error) {
        console.error('Error fetching playout status:', error);
      }
    }, 5000); // Poll every 5 seconds
    
    // Clean up interval on component unmount
    return () => clearInterval(intervalId);
  }, [selectedChannelId]);

  // Handle playout control actions
  const handlePlayoutControl = async (action, playlistId = null) => {
    try {
      let result;
      
      switch (action) {
        case 'start':
          result = await startPlayout(playlistId, selectedChannelId);
          break;
        case 'stop':
          result = await stopPlayout(selectedChannelId);
          break;
        case 'pause':
          result = await pausePlayout(selectedChannelId);
          break;
        case 'resume':
          result = await resumePlayout(selectedChannelId);
          break;
        default:
          console.error('Unknown action:', action);
          return;
      }
      
      if (result.success) {
        // Update playout status
        setPlayoutStatus(result.data.status);
      }
    } catch (error) {
      console.error('Error controlling playout:', error);
    }
  };

  // Navigate to other pages
  const navigateTo = (path) => {
    navigate(path);
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box sx={{ flexGrow: 1, p: 3 }}>
      <Typography variant="h4" gutterBottom>
        Dashboard
      </Typography>
      
      {/* Playout Control */}
      <Paper sx={{ p: 2, mb: 3 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
          <Typography variant="h6">
            Playout Control
          </Typography>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <ChannelSelector 
              value={selectedChannelId} 
              onChange={setSelectedChannelId} 
              sx={{ minWidth: 200 }}
            />
            <Button 
              variant="outlined" 
              startIcon={<SettingsIcon />}
              onClick={() => navigate('/channels')}
              size="small"
            >
              Manage Channels
            </Button>
          </Box>
        </Box>
        <Box sx={{ mb: 2 }}>
          <Typography variant="body1">
            Status: <strong>{playoutStatus?.status || 'Unknown'}</strong>
          </Typography>
          {playoutStatus?.current_playlist && (
            <Typography variant="body1">
              Current Playlist: <strong>{playoutStatus.current_playlist}</strong>
            </Typography>
          )}
        </Box>
        <Box sx={{ display: 'flex', gap: 2 }}>
          {playoutStatus?.status === 'stopped' && (
            <Button 
              variant="contained" 
              color="primary" 
              startIcon={<PlayIcon />}
              onClick={() => {
                // If there are playlists, use the first one
                if (playlists.length > 0) {
                  handlePlayoutControl('start', playlists[0].id);
                }
              }}
              disabled={playlists.length === 0}
            >
              Start
            </Button>
          )}
          {playoutStatus?.status === 'playing' && (
            <>
              <Button 
                variant="contained" 
                color="secondary" 
                startIcon={<PauseIcon />}
                onClick={() => handlePlayoutControl('pause')}
              >
                Pause
              </Button>
              <Button 
                variant="contained" 
                color="error" 
                startIcon={<StopIcon />}
                onClick={() => handlePlayoutControl('stop')}
              >
                Stop
              </Button>
            </>
          )}
          {playoutStatus?.status === 'paused' && (
            <>
              <Button 
                variant="contained" 
                color="primary" 
                startIcon={<PlayIcon />}
                onClick={() => handlePlayoutControl('resume')}
              >
                Resume
              </Button>
              <Button 
                variant="contained" 
                color="error" 
                startIcon={<StopIcon />}
                onClick={() => handlePlayoutControl('stop')}
              >
                Stop
              </Button>
            </>
          )}
        </Box>
      </Paper>
      
      <Grid container spacing={3}>
        {/* Playlists */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                <Typography variant="h6" component="div">
                  <PlaylistIcon sx={{ mr: 1, verticalAlign: 'middle' }} />
                  Playlists
                </Typography>
                <Button 
                  variant="contained" 
                  size="small"
                  onClick={() => navigateTo('/playlists/new')}
                >
                  New Playlist
                </Button>
              </Box>
              <Divider />
              {playlists.length > 0 ? (
                <List>
                  {playlists.slice(0, 5).map((playlist) => (
                    <ListItem 
                      key={playlist.id}
                      secondaryAction={
                        <Button 
                          size="small" 
                          variant="outlined"
                          onClick={() => navigateTo(`/playlists/${playlist.id}`)}
                        >
                          View
                        </Button>
                      }
                    >
                      <ListItemText 
                        primary={playlist.name} 
                        secondary={`Date: ${playlist.date} | Items: ${playlist.items?.length || 0}`} 
                      />
                    </ListItem>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" sx={{ p: 2, textAlign: 'center' }}>
                  No playlists found
                </Typography>
              )}
            </CardContent>
            <CardActions>
              <Button size="small" onClick={() => navigateTo('/playlists')}>View All</Button>
            </CardActions>
          </Card>
        </Grid>
        
        {/* CSV Playlists with SCTE Markers */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                <Typography variant="h6" component="div">
                  <CSVIcon sx={{ mr: 1, verticalAlign: 'middle' }} />
                  CSV Playlists with SCTE
                </Typography>
                <Button 
                  variant="contained" 
                  size="small"
                  onClick={() => navigateTo('/csv-playlists/upload')}
                >
                  Upload CSV
                </Button>
              </Box>
              <Divider />
              <Typography variant="body2" sx={{ p: 2, textAlign: 'center' }}>
                Manage playlists with SCTE markers for ad insertion
              </Typography>
            </CardContent>
            <CardActions>
              <Button size="small" onClick={() => navigateTo('/csv-playlists')}>View CSV Playlists</Button>
            </CardActions>
          </Card>
        </Grid>
        
        {/* Media */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                <Typography variant="h6" component="div">
                  <MovieIcon sx={{ mr: 1, verticalAlign: 'middle' }} />
                  Media
                </Typography>
                <Button 
                  variant="contained" 
                  size="small"
                  onClick={() => navigateTo('/media/new')}
                >
                  Add Media
                </Button>
              </Box>
              <Divider />
              {mediaItems.length > 0 ? (
                <List>
                  {mediaItems.slice(0, 5).map((media) => (
                    <ListItem 
                      key={media.id}
                      secondaryAction={
                        <Button 
                          size="small" 
                          variant="outlined"
                          onClick={() => navigateTo(`/media/${media.id}`)}
                        >
                          View
                        </Button>
                      }
                    >
                      <ListItemText 
                        primary={media.name} 
                        secondary={`Type: ${media.type} | Duration: ${media.duration}s`} 
                      />
                    </ListItem>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" sx={{ p: 2, textAlign: 'center' }}>
                  No media items found
                </Typography>
              )}
            </CardContent>
            <CardActions>
              <Button size="small" onClick={() => navigateTo('/media')}>View All</Button>
            </CardActions>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Dashboard;