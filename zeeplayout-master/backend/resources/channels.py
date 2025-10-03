from flask import request, jsonify
from flask_restful import Resource
from flask_jwt_extended import jwt_required, get_jwt_identity
import uuid
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('channels')

# Dictionary to store channel information
channels = {}

# Default channel (for backward compatibility)
DEFAULT_CHANNEL_ID = 'default'

# Initialize default channel
channels[DEFAULT_CHANNEL_ID] = {
    'id': DEFAULT_CHANNEL_ID,
    'name': 'Default Channel',
    'description': 'Default playout channel',
    'output_format': 'rtmp',
    'output_url': 'rtmp://localhost/live/stream',
    'timezone': 'UTC',
    'logo_path': '',  # Path to channel logo image
    'scte35_pid': '500',  # Default SCTE-35 PID
    'scte35_provider_id': '1',  # Default SCTE-35 Provider ID
    'scte35_event_id': '1',  # Default SCTE-35 Event ID
    'created_at': datetime.now().isoformat(),
    'updated_at': datetime.now().isoformat()
}

class ChannelList(Resource):
    @jwt_required()
    def get(self):
        """Get all channels"""
        return list(channels.values()), 200
    
    @jwt_required()
    def post(self):
        """Create a new channel"""
        data = request.get_json()
        
        # Validate input
        if not data or not data.get('name'):
            return {'message': 'Channel name is required'}, 400
        
        # Generate a unique ID for the channel
        channel_id = str(uuid.uuid4())
        
        # Create the channel
        channel = {
            'id': channel_id,
            'name': data['name'],
            'description': data.get('description', ''),
            'output_format': data.get('output_format', 'rtmp'),
            'output_url': data.get('output_url', 'rtmp://localhost/live/stream'),
            'timezone': data.get('timezone', 'UTC'),
            'logo_path': data.get('logo_path', ''),  # Path to channel logo image
            'scte35_pid': data.get('scte35_pid', '500'),  # SCTE-35 PID
            'scte35_provider_id': data.get('scte35_provider_id', '1'),  # SCTE-35 Provider ID
            'scte35_event_id': data.get('scte35_event_id', '1'),  # SCTE-35 Event ID
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        # Add the channel to the dictionary
        channels[channel_id] = channel
        
        return channel, 201

class ChannelItem(Resource):
    @jwt_required()
    def get(self, channel_id):
        """Get a specific channel"""
        if channel_id not in channels:
            return {'message': 'Channel not found'}, 404
        
        return channels[channel_id], 200
    
    @jwt_required()
    def put(self, channel_id):
        """Update a channel"""
        if channel_id not in channels:
            return {'message': 'Channel not found'}, 404
        
        data = request.get_json()
        
        # Validate input
        if not data:
            return {'message': 'No data provided'}, 400
        
        # Update the channel
        channel = channels[channel_id]
        
        if 'name' in data:
            channel['name'] = data['name']
        
        if 'description' in data:
            channel['description'] = data['description']
        
        if 'output_format' in data:
            channel['output_format'] = data['output_format']
        
        if 'output_url' in data:
            channel['output_url'] = data['output_url']
        
        if 'timezone' in data:
            channel['timezone'] = data['timezone']
        
        if 'logo_path' in data:
            channel['logo_path'] = data['logo_path']
        
        if 'scte35_pid' in data:
            channel['scte35_pid'] = data['scte35_pid']
        
        if 'scte35_provider_id' in data:
            channel['scte35_provider_id'] = data['scte35_provider_id']
        
        if 'scte35_event_id' in data:
            channel['scte35_event_id'] = data['scte35_event_id']
        
        channel['updated_at'] = datetime.now().isoformat()
        
        return channel, 200
    
    @jwt_required()
    def delete(self, channel_id):
        """Delete a channel"""
        # Don't allow deleting the default channel
        if channel_id == DEFAULT_CHANNEL_ID:
            return {'message': 'Cannot delete the default channel'}, 400
        
        if channel_id not in channels:
            return {'message': 'Channel not found'}, 404
        
        # Delete the channel
        del channels[channel_id]
        
        return {'message': 'Channel deleted'}, 200