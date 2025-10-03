import React, { useState } from 'react';
import { Box, Button, Typography, Paper, Alert, CircularProgress, FormControl, InputLabel, Select, MenuItem } from '@mui/material';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import { uploadCSVPlaylist } from '../../services/csvPlaylistService';
import { useNavigate } from 'react-router-dom';

const CSVPlaylistUpload = () => {
  const [file, setFile] = useState(null);
  const [subtitleFiles, setSubtitleFiles] = useState([]);
  const [subtitleFormat, setSubtitleFormat] = useState('dvb');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const navigate = useNavigate();

  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0];
    if (selectedFile && selectedFile.name.endsWith('.csv')) {
      setFile(selectedFile);
      setError('');
    } else {
      setFile(null);
      setError('Please select a valid CSV file');
    }
  };

  const handleSubtitleFilesChange = (event) => {
    const files = Array.from(event.target.files);
    const validExtensions = ['.pac', '.stl', '.srt'];
    
    const validFiles = files.filter(file => {
      const extension = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
      return validExtensions.includes(extension);
    });
    
    if (validFiles.length !== files.length) {
      setError('Some subtitle files have invalid formats. Only .pac, .stl, and .srt are supported.');
    } else {
      setError('');
    }
    
    setSubtitleFiles(validFiles);
  };

  const handleSubtitleFormatChange = (event) => {
    setSubtitleFormat(event.target.value);
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a CSV file first');
      return;
    }

    setLoading(true);
    setError('');
    setSuccess(false);

    try {
      // Create a FormData object to send both CSV and subtitle files
      const formData = new FormData();
      formData.append('file', file);
      formData.append('subtitle_format', subtitleFormat);
      
      // Append all subtitle files
      subtitleFiles.forEach((subtitleFile, index) => {
        formData.append(`subtitle_file_${index}`, subtitleFile);
      });
      
      const result = await uploadCSVPlaylist(formData);
      if (result.success) {
        setSuccess(true);
        setFile(null);
        setSubtitleFiles([]);
        // Redirect to CSV playlist list after a short delay
        setTimeout(() => {
          navigate('/csv-playlists');
        }, 1500);
      } else {
        setError(result.message || 'Failed to upload CSV playlist');
      }
    } catch (err) {
      setError('An unexpected error occurred. Please try again.');
      console.error('Upload error:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Paper elevation={3} sx={{ p: 3, maxWidth: 600, mx: 'auto', mt: 4 }}>
      <Typography variant="h5" gutterBottom>
        Upload CSV Playlist
      </Typography>
      
      <Typography variant="body2" color="text.secondary" paragraph>
        Upload a CSV file containing your playlist with SCTE markers. The CSV must include columns for: 
        <strong>asset_id</strong>, <strong>duration</strong>, <strong>cue_point</strong>, and <strong>title</strong>.
        Optional columns for live events: <strong>event_type</strong> (recorded/live), <strong>input_protocol</strong> (rtmp/srt, required for live events), and <strong>source_url</strong> (required for live events).
      </Typography>

      <Box sx={{ my: 3, textAlign: 'center' }}>
        <input
          accept=".csv"
          style={{ display: 'none' }}
          id="csv-file-upload"
          type="file"
          onChange={handleFileChange}
          disabled={loading}
        />
        <label htmlFor="csv-file-upload">
          <Button
            variant="outlined"
            component="span"
            startIcon={<CloudUploadIcon />}
            disabled={loading}
          >
            Select CSV File
          </Button>
        </label>
      </Box>

      {file && (
        <>
          <Box sx={{ my: 2, textAlign: 'center' }}>
            <Typography variant="body2">
              Selected file: <strong>{file.name}</strong>
            </Typography>
          </Box>
          
          <Box sx={{ my: 3, textAlign: 'center' }}>
            <Typography variant="body2" sx={{ mb: 1 }}>
              Upload subtitle files (.pac, .stl, .srt) that match asset IDs in your playlist:
            </Typography>
            <input
              accept=".pac,.stl,.srt"
              style={{ display: 'none' }}
              id="subtitle-files-upload"
              type="file"
              multiple
              onChange={handleSubtitleFilesChange}
              disabled={loading}
            />
            <label htmlFor="subtitle-files-upload">
              <Button
                variant="outlined"
                component="span"
                startIcon={<CloudUploadIcon />}
                disabled={loading}
              >
                Select Subtitle Files
              </Button>
            </label>
          </Box>
          
          {subtitleFiles.length > 0 && (
            <Box sx={{ my: 2, textAlign: 'center' }}>
              <Typography variant="body2">
                Selected subtitle files: <strong>{subtitleFiles.length}</strong>
              </Typography>
              <Box sx={{ maxHeight: '100px', overflowY: 'auto', mt: 1 }}>
                {subtitleFiles.map((file, index) => (
                  <Typography key={index} variant="body2" sx={{ fontSize: '0.8rem' }}>
                    {file.name}
                  </Typography>
                ))}
              </Box>
            </Box>
          )}
          
          <Box sx={{ my: 3 }}>
            <FormControl fullWidth>
              <InputLabel id="subtitle-format-label">Subtitle Output Format</InputLabel>
              <Select
                labelId="subtitle-format-label"
                id="subtitle-format"
                value={subtitleFormat}
                label="Subtitle Output Format"
                onChange={handleSubtitleFormatChange}
                disabled={loading}
              >
                <MenuItem value="dvb">DVB Subtitles (for SRT stream)</MenuItem>
                <MenuItem value="vtt">WebVTT (for HLS stream)</MenuItem>
                <MenuItem value="both">Both DVB and WebVTT</MenuItem>
              </Select>
            </FormControl>
          </Box>
          
          <Box sx={{ my: 2, textAlign: 'center' }}>
            <Button
              variant="contained"
              color="primary"
              onClick={handleUpload}
              disabled={loading}
              sx={{ mt: 2 }}
            >
              {loading ? <CircularProgress size={24} /> : 'Upload Playlist'}
            </Button>
          </Box>
        </>
      )}

      {error && (
        <Alert severity="error" sx={{ mt: 2 }}>
          {error}
        </Alert>
      )}

      {success && (
        <Alert severity="success" sx={{ mt: 2 }}>
          CSV playlist and subtitle files uploaded successfully!
        </Alert>
      )}

      <Box sx={{ mt: 3 }}>
        <Typography variant="h6" gutterBottom>
          CSV Format Requirements
        </Typography>
        <Typography variant="body2" component="div">
          Your CSV file should follow this format:
          <Box component="pre" sx={{ 
            backgroundColor: '#f5f5f5', 
            p: 2, 
            borderRadius: 1,
            overflowX: 'auto',
            fontSize: '0.8rem'
          }}>
            asset_id,duration,cue_point,title,event_type,source_url<br/>
            asset001,120,30,News Segment 1,recorded,<br/>
            asset002,180,60,Sports Highlight,recorded,<br/>
            asset003,240,120,Weather Report,recorded,<br/>
            live001,1800,900,Live Sports Event,live,rtmp://example.com/live/stream1
          </Box>
          <ul>
            <li><strong>asset_id</strong>: The ID of the media asset to play</li>
            <li><strong>duration</strong>: The duration of the content in seconds</li>
            <li><strong>cue_point</strong>: The time in seconds when the SCTE marker should be inserted</li>
            <li><strong>title</strong>: The title of the content segment</li>
            <li><strong>event_type</strong> (optional): The type of event - 'recorded' (default) or 'live'</li>
            <li><strong>source_url</strong> (optional): The URL for live stream input (required when event_type is 'live')</li>
          </ul>
        </Typography>
        
        <Typography variant="h6" gutterBottom sx={{ mt: 2 }}>
          Subtitle Files
        </Typography>
        <Typography variant="body2" component="div">
          <ul>
            <li>Subtitle files must be in .pac, .stl, or .srt format</li>
            <li>Filename should match or contain the asset_id from the CSV file</li>
            <li>Files will be automatically converted to DVB subtitles for SRT streams and/or WebVTT for HLS streams</li>
            <li>Subtitles will be synchronized with the content based on the asset_id</li>
          </ul>
        </Typography>
      </Box>
    </Paper>
  );
};

export default CSVPlaylistUpload;