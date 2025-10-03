import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';

// Components
import Dashboard from './components/Dashboard';
import Login from './components/auth/Login';
import Register from './components/auth/Register';
import Navbar from './components/Navbar';
import PlaylistList from './components/playlists/PlaylistList';
import PlaylistDetail from './components/playlists/PlaylistDetail';
import PlaylistForm from './components/playlists/PlaylistForm';
import MediaList from './components/media/MediaList';
import MediaDetail from './components/media/MediaDetail';
import MediaForm from './components/media/MediaForm';
import MediaUpload from './components/media/MediaUpload';
import CSVPlaylistList from './components/playlists/CSVPlaylistList';
import CSVPlaylistUpload from './components/playlists/CSVPlaylistUpload';

// Create theme
const theme = createTheme({
  palette: {
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
    background: {
      default: '#f5f5f5',
    },
  },
});

const App = () => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  
  // Check if user is authenticated on app load
  useEffect(() => {
    const token = localStorage.getItem('token');
    const userData = localStorage.getItem('user');
    
    if (token && userData) {
      setIsAuthenticated(true);
      setUser(JSON.parse(userData));
    }
  }, []);
  
  // Handle login
  const handleLogin = (userData, token) => {
    localStorage.setItem('token', token);
    localStorage.setItem('user', JSON.stringify(userData));
    setIsAuthenticated(true);
    setUser(userData);
  };
  
  // Handle logout
  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setIsAuthenticated(false);
    setUser(null);
  };
  
  // Protected route component
  const ProtectedRoute = ({ children }) => {
    if (!isAuthenticated) {
      return <Navigate to="/login" />;
    }
    return children;
  };
  
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Router>
        {isAuthenticated && <Navbar user={user} onLogout={handleLogout} />}
        <Routes>
          {/* Public routes */}
          <Route path="/login" element={<Login onLogin={handleLogin} />} />
          <Route path="/register" element={<Register />} />
          
          {/* Protected routes */}
          <Route path="/" element={
            <ProtectedRoute>
              <Dashboard />
            </ProtectedRoute>
          } />
          
          <Route path="/playlists" element={
            <ProtectedRoute>
              <PlaylistList />
            </ProtectedRoute>
          } />
          
          <Route path="/playlists/new" element={
            <ProtectedRoute>
              <PlaylistForm />
            </ProtectedRoute>
          } />
          
          <Route path="/playlists/:id" element={
            <ProtectedRoute>
              <PlaylistDetail />
            </ProtectedRoute>
          } />
          
          <Route path="/playlists/:id/edit" element={
            <ProtectedRoute>
              <PlaylistForm />
            </ProtectedRoute>
          } />
          
          {/* CSV Playlist Routes */}
          <Route path="/csv-playlists" element={
            <ProtectedRoute>
              <CSVPlaylistList />
            </ProtectedRoute>
          } />
          <Route path="/csv-playlists/upload" element={
            <ProtectedRoute>
              <CSVPlaylistUpload />
            </ProtectedRoute>
          } />
          
          <Route path="/media" element={
            <ProtectedRoute>
              <MediaList />
            </ProtectedRoute>
          } />
          
          <Route path="/media/new" element={
            <ProtectedRoute>
              <MediaForm />
            </ProtectedRoute>
          } />
          
          <Route path="/media/:id" element={
            <ProtectedRoute>
              <MediaDetail />
            </ProtectedRoute>
          } />
          
          <Route path="/media/:id/edit" element={
            <ProtectedRoute>
              <MediaForm />
            </ProtectedRoute>
          } />
          
          {/* Redirect to dashboard if authenticated, otherwise to login */}
          <Route path="*" element={
            isAuthenticated ? <Navigate to="/" /> : <Navigate to="/login" />
          } />
        </Routes>
      </Router>
    </ThemeProvider>
  );
};

export default App;