import axios from 'axios';

const API_URL = '/api/channels';

export const getChannels = async () => {
  try {
    const response = await axios.get(API_URL);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch channels'
    };
  }
};

export const getChannel = async (channelId) => {
  try {
    const response = await axios.get(`${API_URL}/${channelId}`);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch channel'
    };
  }
};

export const createChannel = async (channelData) => {
  try {
    const response = await axios.post(API_URL, channelData);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to create channel'
    };
  }
};

export const updateChannel = async (channelId, channelData) => {
  try {
    const response = await axios.put(`${API_URL}/${channelId}`, channelData);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to update channel'
    };
  }
};

export const deleteChannel = async (channelId) => {
  try {
    const response = await axios.delete(`${API_URL}/${channelId}`);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to delete channel'
    };
  }
};