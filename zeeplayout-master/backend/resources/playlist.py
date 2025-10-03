from flask import request, jsonify
from flask_restful import Resource
from flask_jwt_extended import jwt_required, get_jwt_identity
import uuid
from datetime import datetime

# In a real application, you would use a database
# This is a simple in-memory playlist store for demonstration
playlists = {}

class PlaylistList(Resource):
    @jwt_required()
    def get(self):
        """Get all playlists"""
        return {'playlists': list(playlists.values())}, 200
    
    @jwt_required()
    def post(self):
        """Create a new playlist"""
        data = request.get_json()
        
        # Validate input
        if not data or not data.get('name') or not data.get('date'):
            return {'message': 'Name and date are required'}, 400
        
        # Generate a unique ID
        playlist_id = str(uuid.uuid4())
        
        # Create playlist
        playlist = {
            'id': playlist_id,
            'name': data['name'],
            'date': data['date'],
            'items': data.get('items', []),
            'created_by': get_jwt_identity(),
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        # Store the playlist
        playlists[playlist_id] = playlist
        
        return playlist, 201

class PlaylistItem(Resource):
    @jwt_required()
    def get(self, playlist_id):
        """Get a specific playlist"""
        if playlist_id not in playlists:
            return {'message': 'Playlist not found'}, 404
            
        return playlists[playlist_id], 200
    
    @jwt_required()
    def put(self, playlist_id):
        """Update a playlist"""
        if playlist_id not in playlists:
            return {'message': 'Playlist not found'}, 404
            
        data = request.get_json()
        
        # Update playlist
        playlist = playlists[playlist_id]
        
        if data.get('name'):
            playlist['name'] = data['name']
        if data.get('date'):
            playlist['date'] = data['date']
        if data.get('items'):
            playlist['items'] = data['items']
        
        playlist['updated_at'] = datetime.now().isoformat()
        
        return playlist, 200
    
    @jwt_required()
    def delete(self, playlist_id):
        """Delete a playlist"""
        if playlist_id not in playlists:
            return {'message': 'Playlist not found'}, 404
            
        # Delete the playlist
        del playlists[playlist_id]
        
        return {'message': 'Playlist deleted'}, 200