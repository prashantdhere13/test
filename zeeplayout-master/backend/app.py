from flask import Flask, jsonify, request
from flask_restful import Api
from flask_cors import CORS
from flask_jwt_extended import JWTManager
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)

# Configure app
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'dev-jwt-secret')

# Enable CORS
CORS(app)

# Setup JWT
jwt = JWTManager(app)

# Initialize API
api = Api(app)

# Import resources after app initialization to avoid circular imports
from resources.auth import UserLogin, UserRegister, TokenRefresh
from resources.media import MediaList, MediaItem
from resources.playlist import PlaylistList, PlaylistItem
from resources.playout import PlayoutControl
from resources.csv_playlist import CSVPlaylistList, CSVPlaylistItem
from resources.scte_playout import SCTEPlayoutControl
from resources.logo_upload import LogoUpload

# Register API endpoints
api.add_resource(UserRegister, '/api/auth/register')
api.add_resource(UserLogin, '/api/auth/login')
api.add_resource(TokenRefresh, '/api/auth/refresh')
api.add_resource(MediaList, '/api/media')
api.add_resource(MediaItem, '/api/media/<string:media_id>')
api.add_resource(PlaylistList, '/api/playlists')
api.add_resource(PlaylistItem, '/api/playlists/<string:playlist_id>')
api.add_resource(PlayoutControl, '/api/playout')
api.add_resource(CSVPlaylistList, '/api/csv-playlists')
api.add_resource(CSVPlaylistItem, '/api/csv-playlists/<string:playlist_id>')
api.add_resource(SCTEPlayoutControl, '/api/scte-playout')
api.add_resource(LogoUpload, '/api/channels/<string:channel_id>/logo')

# Health check endpoint
@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)