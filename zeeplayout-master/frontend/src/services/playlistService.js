import axios from 'axios';

const API_URL = '/api/playlists';

export const getPlaylists = async () => {
  try {
    const response = await axios.get(API_URL);
    return { success: true, data: response.data.playlists };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch playlists'
    };
  }
};

export const getPlaylist = async (playlistId) => {
  try {
    const response = await axios.get(`${API_URL}/${playlistId}`);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch playlist'
    };
  }
};

export const createPlaylist = async (playlistData) => {
  try {
    const response = await axios.post(API_URL, playlistData);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to create playlist'
    };
  }
};

export const updatePlaylist = async (playlistId, playlistData) => {
  try {
    const response = await axios.put(`${API_URL}/${playlistId}`, playlistData);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to update playlist'
    };
  }
};

export const deletePlaylist = async (playlistId) => {
  try {
    const response = await axios.delete(`${API_URL}/${playlistId}`);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to delete playlist'
    };
  }
};