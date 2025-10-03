import axios from 'axios';

const API_URL = '/api/scte-playout';

/**
 * Get current SCTE playout status
 * @param {string} channelId - The channel ID to filter status by (optional)
 */
export const getSCTEPlayoutStatus = async (channelId = null) => {
  try {
    const url = channelId ? `${API_URL}?channel_id=${channelId}` : API_URL;
    const response = await axios.get(url);
    return { success: true, data: response.data };
  } catch (error) {
    console.error('Error fetching SCTE playout status:', error);
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch SCTE playout status'
    };
  }
};

/**
 * Control SCTE playout (start, stop, pause, resume)
 * @param {string} action - The action to perform (start, stop, pause, resume)
 * @param {string} playlistId - The playlist ID (required for 'start' action)
 * @param {string} playlistType - The playlist type ('regular' or 'csv')
 * @param {string} channelId - The channel ID to use for playout (optional)
 */
export const controlSCTEPlayout = async (action, playlistId = null, playlistType = 'regular', channelId = null) => {
  try {
    const data = { action };
    
    // If starting playout, a playlist ID is required
    if (action === 'start' && playlistId) {
      data.playlist_id = playlistId;
      data.playlist_type = playlistType;
      
      // If channel ID is provided, get the channel's SCTE-35 configuration
      if (channelId) {
        // Import the channel service to get channel details
        const { getChannel } = require('./channelService');
        const channelResult = await getChannel(channelId);
        
        if (channelResult.success && channelResult.data) {
          // Add SCTE-35 configuration from channel settings
          data.scte35_pid = channelResult.data.scte35_pid || '500';
          data.scte35_provider_id = channelResult.data.scte35_provider_id || '1';
          data.scte35_event_id = channelResult.data.scte35_event_id || '1';
        }
      }
    }
    
    // Add channel ID if provided for any action
    if (channelId) {
      data.channel_id = channelId;
    }
    
    const response = await axios.post(API_URL, data);
    return { success: true, data: response.data };
  } catch (error) {
    console.error(`Error controlling SCTE playout (${action}):`, error);
    return { 
      success: false, 
      message: error.response?.data?.message || `Failed to ${action} SCTE playout`
    };
  }
};

/**
 * Start SCTE playout with the specified playlist
 * @param {string} playlistId - The playlist ID
 * @param {string} playlistType - The playlist type ('regular' or 'csv')
 * @param {string} channelId - The channel ID to use for playout (optional)
 */
export const startSCTEPlayout = async (playlistId, playlistType = 'regular', channelId = null) => {
  return controlSCTEPlayout('start', playlistId, playlistType, channelId);
};

/**
 * Stop SCTE playout
 * @param {string} channelId - The channel ID to stop playout for (optional)
 */
export const stopSCTEPlayout = async (channelId = null) => {
  return controlSCTEPlayout('stop', null, 'regular', channelId);
};

/**
 * Pause SCTE playout
 * @param {string} channelId - The channel ID to pause playout for (optional)
 */
export const pauseSCTEPlayout = async (channelId = null) => {
  return controlSCTEPlayout('pause', null, 'regular', channelId);
};

/**
 * Resume SCTE playout
 * @param {string} channelId - The channel ID to resume playout for (optional)
 */
export const resumeSCTEPlayout = async (channelId = null) => {
  return controlSCTEPlayout('resume', null, 'regular', channelId);
};