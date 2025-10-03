import axios from 'axios';

const API_URL = '/api/csv-playlists';

/**
 * Get all CSV playlists
 */
export const getCSVPlaylists = async () => {
  try {
    const response = await axios.get(API_URL);
    return { success: true, data: response.data.csv_playlists };
  } catch (error) {
    console.error('Error fetching CSV playlists:', error);
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch CSV playlists'
    };
  }
};

/**
 * Get a specific CSV playlist by ID
 */
export const getCSVPlaylist = async (playlistId) => {
  try {
    const response = await axios.get(`${API_URL}/${playlistId}`);
    return { success: true, data: response.data };
  } catch (error) {
    console.error('Error fetching CSV playlist:', error);
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch CSV playlist'
    };
  }
};

/**
 * Upload a CSV playlist file with optional subtitle files
 */
export const uploadCSVPlaylist = async (formData) => {
  try {
    const response = await axios.post(API_URL, formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    });
    
    return { success: true, data: response.data };
  } catch (error) {
    console.error('Error uploading CSV playlist:', error);
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to upload CSV playlist'
    };
  }
};

/**
 * Delete a CSV playlist
 */
export const deleteCSVPlaylist = async (playlistId) => {
  try {
    const response = await axios.delete(`${API_URL}/${playlistId}`);
    return { success: true, data: response.data };
  } catch (error) {
    console.error('Error deleting CSV playlist:', error);
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to delete CSV playlist'
    };
  }
};