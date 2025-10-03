import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  MenuItem,
  Select,
  InputLabel,
  FormControl,
  Alert,
  CircularProgress
} from '@mui/material';
import {
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon
} from '@mui/icons-material';
import { getChannels, createChannel, updateChannel, deleteChannel } from '../../services/channelService';

const Channels = () => {
  const [channels, setChannels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [openDialog, setOpenDialog] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [currentChannel, setCurrentChannel] = useState({
    name: '',
    description: '',
    output_format: 'rtmp',
    output_url: 'rtmp://localhost/live/stream',
    timezone: 'UTC',
    logo_path: '',
    scte35_pid: '500',
    scte35_provider_id: '1',
    scte35_event_id: '1'
  });
  const [logoFile, setLogoFile] = useState(null);
  const [logoPreview, setLogoPreview] = useState('');

  useEffect(() => {
    fetchChannels();
  }, []);

  const fetchChannels = async () => {
    try {
      setLoading(true);
      const result = await getChannels();
      if (result.success) {
        setChannels(result.data || []);
      } else {
        setError(result.message || 'Failed to fetch channels');
      }
    } catch (err) {
      setError('An unexpected error occurred');
      console.error('Error fetching channels:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleOpenDialog = (channel = null) => {
    if (channel) {
      setCurrentChannel(channel);
      setIsEditing(true);
      // Set logo preview if channel has a logo
      if (channel.logo_path) {
        setLogoPreview(channel.logo_path);
      } else {
        setLogoPreview('');
      }
    } else {
      setCurrentChannel({
        name: '',
        description: '',
        output_format: 'rtmp',
        output_url: 'rtmp://localhost/live/stream',
        timezone: 'UTC',
        logo_path: '',
        scte35_pid: '500',
        scte35_provider_id: '1',
        scte35_event_id: '1'
      });
      setIsEditing(false);
      setLogoPreview('');
    }
    setLogoFile(null);
    setOpenDialog(true);
  };
  
  const handleLogoChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setLogoFile(file);
      // Create a preview URL
      const previewUrl = URL.createObjectURL(file);
      setLogoPreview(previewUrl);
    }
  };

  const handleCloseDialog = () => {
    setOpenDialog(false);
  };

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setCurrentChannel({
      ...currentChannel,
      [name]: value
    });
  };

  const handleSubmit = async () => {
    try {
      setError('');
      
      // First create or update the channel
      setSuccess('');
      
      if (!currentChannel.name) {
        setError('Channel name is required');
        return;
      }

      let result;
      if (isEditing) {
        result = await updateChannel(currentChannel.id, currentChannel);
      } else {
        result = await createChannel(currentChannel);
      }
      
      if (result.success) {
        // If a logo file was selected, upload it
        if (logoFile) {
          const channelId = isEditing ? currentChannel.id : result.data.id;
          const formData = new FormData();
          formData.append('logo', logoFile);
          
          try {
            // Upload the logo
            const response = await fetch(`/api/channels/${channelId}/logo`, {
              method: 'POST',
              headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
              },
              body: formData
            });
            
            const logoResult = await response.json();
            
            if (response.ok) {
              console.log('Logo uploaded successfully:', logoResult);
            } else {
              console.error('Error uploading logo:', logoResult);
              setError(`Channel saved but logo upload failed: ${logoResult.message || 'Unknown error'}`);
              // Continue with success since the channel was saved
            }
          } catch (logoError) {
            console.error('Error uploading logo:', logoError);
            setError(`Channel saved but logo upload failed: ${logoError.message || 'Unknown error'}`);
            // Continue with success since the channel was saved
          }
        }
        
        setSuccess(isEditing ? 'Channel updated successfully' : 'Channel created successfully');
        fetchChannels();
        handleCloseDialog();
      } else {
        setError(result.message || 'Failed to save channel');
      }
    } catch (err) {
      setError('An unexpected error occurred');
      console.error('Error saving channel:', err);
    }
  };

  const handleDelete = async (channelId) => {
    if (channelId === 'default') {
      setError('Cannot delete the default channel');
      return;
    }

    if (window.confirm('Are you sure you want to delete this channel?')) {
      try {
        setError('');
        setSuccess('');
        
        const result = await deleteChannel(channelId);
        if (result.success) {
          setSuccess('Channel deleted successfully');
          fetchChannels();
        } else {
          setError(result.message || 'Failed to delete channel');
        }
      } catch (err) {
        setError('An unexpected error occurred');
        console.error('Error deleting channel:', err);
      }
    }
  };

  return (
    <Box sx={{ p: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4">Channels</Typography>
        <Button
          variant="contained"
          color="primary"
          startIcon={<AddIcon />}
          onClick={() => handleOpenDialog()}
        >
          Add Channel
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {success && (
        <Alert severity="success" sx={{ mb: 2 }}>
          {success}
        </Alert>
      )}

      {loading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      ) : (
        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Name</TableCell>
                <TableCell>Description</TableCell>
                <TableCell>Output Format</TableCell>
                <TableCell>Output URL</TableCell>
                <TableCell>Timezone</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {channels.length > 0 ? (
                channels.map((channel) => (
                  <TableRow key={channel.id}>
                    <TableCell>{channel.name}</TableCell>
                    <TableCell>{channel.description}</TableCell>
                    <TableCell>{channel.output_format.toUpperCase()}</TableCell>
                    <TableCell>{channel.output_url}</TableCell>
                    <TableCell>{channel.timezone}</TableCell>
                    <TableCell>
                      <IconButton
                        color="primary"
                        onClick={() => handleOpenDialog(channel)}
                        size="small"
                      >
                        <EditIcon />
                      </IconButton>
                      <IconButton
                        color="error"
                        onClick={() => handleDelete(channel.id)}
                        size="small"
                        disabled={channel.id === 'default'}
                      >
                        <DeleteIcon />
                      </IconButton>
                    </TableCell>
                  </TableRow>
                ))
              ) : (
                <TableRow>
                  <TableCell colSpan={6} align="center">
                    No channels found
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      )}

      <Dialog open={openDialog} onClose={handleCloseDialog} maxWidth="md" fullWidth>
        <DialogTitle>{isEditing ? 'Edit Channel' : 'Add Channel'}</DialogTitle>
        <DialogContent>
          <Box sx={{ pt: 2, display: 'flex', flexDirection: 'column', gap: 2 }}>
            <TextField
              label="Channel Name"
              name="name"
              value={currentChannel.name}
              onChange={handleInputChange}
              fullWidth
              required
            />
            <TextField
              label="Description"
              name="description"
              value={currentChannel.description}
              onChange={handleInputChange}
              fullWidth
              multiline
              rows={2}
            />
            <FormControl fullWidth>
              <InputLabel>Output Format</InputLabel>
              <Select
                name="output_format"
                value={currentChannel.output_format}
                onChange={handleInputChange}
                label="Output Format"
              >
                <MenuItem value="rtmp">RTMP</MenuItem>
                <MenuItem value="hls">HLS</MenuItem>
                <MenuItem value="udp">UDP</MenuItem>
                <MenuItem value="srt">SRT</MenuItem>
              </Select>
            </FormControl>
            <TextField
              label="Output URL"
              name="output_url"
              value={currentChannel.output_url}
              onChange={handleInputChange}
              fullWidth
              placeholder="rtmp://localhost/live/stream"
            />
            <FormControl fullWidth>
              <InputLabel>Timezone</InputLabel>
              <Select
                name="timezone"
                value={currentChannel.timezone}
                onChange={handleInputChange}
                label="Timezone"
              >
                <MenuItem value="UTC">UTC</MenuItem>
                <MenuItem value="America/New_York">America/New_York</MenuItem>
                <MenuItem value="Europe/London">Europe/London</MenuItem>
                <MenuItem value="Asia/Tokyo">Asia/Tokyo</MenuItem>
                <MenuItem value="Asia/Kolkata">Asia/Kolkata</MenuItem>
                <MenuItem value="Australia/Sydney">Australia/Sydney</MenuItem>
              </Select>
            </FormControl>
            
            {/* SCTE-35 Configuration */}
            <Typography variant="subtitle1" sx={{ mt: 2, mb: 1 }}>SCTE-35 Configuration</Typography>
            <TextField
              label="SCTE-35 PID"
              name="scte35_pid"
              value={currentChannel.scte35_pid}
              onChange={handleInputChange}
              fullWidth
              placeholder="500"
              helperText="PID to use for SCTE-35 markers (default: 500)"
            />
            <TextField
              label="SCTE-35 Provider ID"
              name="scte35_provider_id"
              value={currentChannel.scte35_provider_id}
              onChange={handleInputChange}
              fullWidth
              placeholder="1"
              helperText="Provider ID for SCTE-35 metadata"
            />
            <TextField
              label="SCTE-35 Event ID"
              name="scte35_event_id"
              value={currentChannel.scte35_event_id}
              onChange={handleInputChange}
              fullWidth
              placeholder="1"
              helperText="Event ID for SCTE-35 metadata"
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseDialog}>Cancel</Button>
          <Button onClick={handleSubmit} variant="contained" color="primary">
            {isEditing ? 'Update' : 'Create'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default Channels;