import axios from 'axios';

const API_URL = '/api/media';

export const getMediaItems = async () => {
  try {
    const response = await axios.get(API_URL);
    return { success: true, data: response.data.media };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch media items'
    };
  }
};

export const getMediaItem = async (mediaId) => {
  try {
    const response = await axios.get(`${API_URL}/${mediaId}`);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to fetch media item'
    };
  }
};

export const createMediaItem = async (mediaData) => {
  try {
    const response = await axios.post(API_URL, mediaData);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to create media item'
    };
  }
};

export const updateMediaItem = async (mediaId, mediaData) => {
  try {
    const response = await axios.put(`${API_URL}/${mediaId}`, mediaData);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to update media item'
    };
  }
};

export const deleteMediaItem = async (mediaId) => {
  try {
    const response = await axios.delete(`${API_URL}/${mediaId}`);
    return { success: true, data: response.data };
  } catch (error) {
    return { 
      success: false, 
      message: error.response?.data?.message || 'Failed to delete media item'
    };
  }
};