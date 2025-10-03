from flask import request, jsonify
from flask_restful import Resource
from flask_jwt_extended import jwt_required, get_jwt_identity
import uuid
from datetime import datetime

# In a real application, you would use a database
# This is a simple in-memory media store for demonstration
media_items = {}

class MediaList(Resource):
    @jwt_required()
    def get(self):
        """Get all media items"""
        return {'media': list(media_items.values())}, 200
    
    @jwt_required()
    def post(self):
        """Add a new media item"""
        data = request.get_json()
        
        # Validate input
        if not data or not data.get('name') or not data.get('path'):
            return {'message': 'Name and path are required'}, 400
        
        # Generate a unique ID
        media_id = str(uuid.uuid4())
        
        # Create media item
        media_item = {
            'id': media_id,
            'name': data['name'],
            'path': data['path'],
            'duration': data.get('duration', 0),
            'type': data.get('type', 'video'),
            'metadata': data.get('metadata', {}),
            'created_by': get_jwt_identity(),
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        # Store the media item
        media_items[media_id] = media_item
        
        return media_item, 201

class MediaItem(Resource):
    @jwt_required()
    def get(self, media_id):
        """Get a specific media item"""
        if media_id not in media_items:
            return {'message': 'Media item not found'}, 404
            
        return media_items[media_id], 200
    
    @jwt_required()
    def put(self, media_id):
        """Update a media item"""
        if media_id not in media_items:
            return {'message': 'Media item not found'}, 404
            
        data = request.get_json()
        
        # Update media item
        media_item = media_items[media_id]
        
        if data.get('name'):
            media_item['name'] = data['name']
        if data.get('path'):
            media_item['path'] = data['path']
        if data.get('duration'):
            media_item['duration'] = data['duration']
        if data.get('type'):
            media_item['type'] = data['type']
        if data.get('metadata'):
            media_item['metadata'] = data['metadata']
        
        media_item['updated_at'] = datetime.now().isoformat()
        
        return media_item, 200
    
    @jwt_required()
    def delete(self, media_id):
        """Delete a media item"""
        if media_id not in media_items:
            return {'message': 'Media item not found'}, 404
            
        # Delete the media item
        del media_items[media_id]
        
        return {'message': 'Media item deleted'}, 200