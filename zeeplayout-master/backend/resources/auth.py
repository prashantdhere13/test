from flask import request
from flask_restful import Resource
from flask_jwt_extended import create_access_token
from passlib.hash import pbkdf2_sha256
from datetime import timedelta

# In a real application, you would use a database
# This is a simple in-memory user store for demonstration
users = {}

class UserRegister(Resource):
    def post(self):
        """Register a new user"""
        data = request.get_json()
        
        # Validate input
        if not data or not data.get('username') or not data.get('password'):
            return {'message': 'Username and password are required'}, 400
            
        # Check if user already exists
        if data['username'] in users:
            return {'message': 'User already exists'}, 400
            
        # Create user
        users[data['username']] = {
            'username': data['username'],
            'password': pbkdf2_sha256.hash(data['password']),
            'role': data.get('role', 'user')
        }
        
        return {'message': 'User created successfully'}, 201

class UserLogin(Resource):
    def post(self):
        """Login a user"""
        data = request.get_json()
        
        # Validate input
        if not data or not data.get('username') or not data.get('password'):
            return {'message': 'Username and password are required'}, 400
            
        # Check if user exists
        if data['username'] not in users:
            return {'message': 'Invalid credentials'}, 401
            
        # Verify password
        if not pbkdf2_sha256.verify(data['password'], users[data['username']]['password']):
            return {'message': 'Invalid credentials'}, 401
            
        # Generate access token
        access_token = create_access_token(
            identity=data['username'],
            expires_delta=timedelta(hours=24)
        )
        
        return {
            'message': 'Login successful',
            'access_token': access_token,
            'username': data['username'],
            'role': users[data['username']]['role']
        }, 200