import axios from 'axios';

const API_URL = '/api/playout';

export const getPlayoutStatus = async (channelId = null) => {
  try {
    const url = channelId ? `${API_URL}?channel_id=${channelId}` : API_URL;
    const response = await axios.get(url);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch playout status'
    };
  }
};

export const controlPlayout = async (action, playlistId = null, channelId = null) => {
  try {
    const data = { action };
    
    // If starting playout, a playlist ID is required
    if (action === 'start' && playlistId) {
      data.playlist_id = playlistId;
    }
    
    // If a channel ID is provided, include it in the request
    if (channelId) {
      data.channel_id = channelId;
    }
    
    const response = await axios.post(API_URL, data);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to control playout'
    };
  }
};

// Helper functions for common actions
export const startPlayout = async (playlistId, channelId = null) => {
  return controlPlayout('start', playlistId, channelId);
};

export const stopPlayout = async (channelId = null) => {
  return controlPlayout('stop', null, channelId);
};

export const pausePlayout = async (channelId = null) => {
  return controlPlayout('pause', null, channelId);
};

export const resumePlayout = async (channelId = null) => {
  return controlPlayout('resume', null, channelId);
};