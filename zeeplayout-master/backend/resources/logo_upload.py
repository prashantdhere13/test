from flask import request, jsonify, current_app
from flask_restful import Resource
from flask_jwt_extended import jwt_required, get_jwt_identity
import os
import uuid
import logging
from werkzeug.utils import secure_filename
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('logo_upload')

# Import channels module
from .channels import channels

# Define allowed file extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# Function to check if file extension is allowed
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

class LogoUpload(Resource):
    @jwt_required()
    def post(self, channel_id):
        """Upload a logo for a specific channel"""
        # Check if the channel exists
        if channel_id not in channels:
            return {'message': 'Channel not found'}, 404
        
        # Check if the post request has the file part
        if 'logo' not in request.files:
            return {'message': 'No file part'}, 400
        
        file = request.files['logo']
        
        # If user does not select file, browser also
        # submit an empty part without filename
        if file.filename == '':
            return {'message': 'No selected file'}, 400
        
        if file and allowed_file(file.filename):
            # Create logos directory if it doesn't exist
            logos_dir = os.path.join(os.getcwd(), 'logos')
            os.makedirs(logos_dir, exist_ok=True)
            
            # Generate a unique filename
            filename = secure_filename(file.filename)
            unique_filename = f"{channel_id}_{uuid.uuid4()}_{filename}"
            file_path = os.path.join(logos_dir, unique_filename)
            
            # Save the file
            file.save(file_path)
            
            # Update the channel with the logo path
            channels[channel_id]['logo_path'] = file_path
            channels[channel_id]['updated_at'] = datetime.now().isoformat()
            
            logger.info(f"Logo uploaded for channel {channel_id}: {file_path}")
            
            return {'message': 'Logo uploaded successfully', 'logo_path': file_path}, 201
        
        return {'message': 'File type not allowed'}, 400
    
    @jwt_required()
    def delete(self, channel_id):
        """Remove a logo from a specific channel"""
        # Check if the channel exists
        if channel_id not in channels:
            return {'message': 'Channel not found'}, 404
        
        # Check if the channel has a logo
        if not channels[channel_id].get('logo_path'):
            return {'message': 'Channel does not have a logo'}, 400
        
        # Get the logo path
        logo_path = channels[channel_id]['logo_path']
        
        # Remove the logo file if it exists
        if os.path.exists(logo_path):
            try:
                os.remove(logo_path)
                logger.info(f"Logo file removed: {logo_path}")
            except Exception as e:
                logger.error(f"Error removing logo file: {str(e)}")
        
        # Update the channel
        channels[channel_id]['logo_path'] = ''
        channels[channel_id]['updated_at'] = datetime.now().isoformat()
        
        return {'message': 'Logo removed successfully'}, 200