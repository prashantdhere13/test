import React, { useState, useEffect } from 'react';
import { FormControl, InputLabel, Select, MenuItem, Box, CircularProgress } from '@mui/material';
import { getChannels } from '../../services/channelService';

const ChannelSelector = ({ value, onChange, sx = {} }) => {
  const [channels, setChannels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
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

    fetchChannels();
  }, []);

  const handleChange = (event) => {
    if (onChange) {
      onChange(event.target.value);
    }
  };

  return (
    <FormControl sx={{ ...sx }}>
      <InputLabel id="channel-select-label">Channel</InputLabel>
      <Select
        labelId="channel-select-label"
        id="channel-select"
        value={value}
        label="Channel"
        onChange={handleChange}
        disabled={loading}
        size="small"
      >
        {loading ? (
          <MenuItem value="" disabled>
            <Box sx={{ display: 'flex', alignItems: 'center' }}>
              <CircularProgress size={20} sx={{ mr: 1 }} />
              Loading channels...
            </Box>
          </MenuItem>
        ) : channels.length > 0 ? (
          channels.map((channel) => (
            <MenuItem key={channel.id} value={channel.id}>
              {channel.name}
            </MenuItem>
          ))
        ) : (
          <MenuItem value="default">Default Channel</MenuItem>
        )}
      </Select>
    </FormControl>
  );
};

export default ChannelSelector;