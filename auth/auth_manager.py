import hashlib
import os
import binascii
import re

class AuthManager:
    def __init__(self, db_manager):
        self.db = db_manager

    @staticmethod
    def _hash_password(password, salt=None):
        """Hash a password using PBKDF2 HMAC SHA256."""
        if salt is None:
            salt = hashlib.sha256(os.urandom(60)).hexdigest().encode('ascii')
        else:
            salt = salt.encode('ascii')
        
        pwdhash = hashlib.pbkdf2_hmac(
            'sha256', 
            password.encode('utf-8'), 
            salt, 
            100000
        )
        pwdhash = binascii.hexlify(pwdhash)
        return (pwdhash.decode('ascii'), salt.decode('ascii'))

    @staticmethod
    def _verify_password(stored_password_hash, stored_salt, provided_password):
        """Verify a stored password against one provided by user"""
        pwdhash, _ = AuthManager._hash_password(provided_password, stored_salt)
        return pwdhash == stored_password_hash

    def validate_email(self, email):
        """Simple regex for email validation"""
        if not email:
            return False
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def signup(self, username, password, confirm_password, email=None, currency='₹'):
        """Handles user registration and input validation."""
        username = username.strip()
        
        if not username or len(username) < 3:
            return False, "Username must be at least 3 characters long."
        
        if len(password) < 6:
            return False, "Password must be at least 6 characters long."
            
        if password != confirm_password:
            return False, "Passwords do not match!"
            
        if email and not self.validate_email(email):
            return False, "Invalid email format."

        # Hash the password
        pwd_hash, salt = self._hash_password(password)
        
        # Save user in DB
        user_id = self.db.add_user(username, pwd_hash, salt, email, currency)
        if user_id:
            # NOTE: Sample data insertion is disabled. New users will add records manually.
            # self.db.insert_sample_data(user_id)
            return True, user_id
        else:
            return False, "Username already exists. Choose another one."

    def login(self, username, password):
        """Handles user login."""
        username = username.strip()
        if not username or not password:
            return False, "Please enter both username and password."

        user = self.db.get_user_by_username(username)
        if not user:
            return False, "Invalid username or password."
            
        # Extract password hash and salt
        stored_hash = user['password_hash']
        stored_salt = user['salt']
        
        if self._verify_password(stored_hash, stored_salt, password):
            return True, {
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'currency': user['currency']
            }
        else:
            return False, "Invalid username or password."
