import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-key-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = 86400  # 24 hours in seconds

    # Database configuration (MySQL)
    DB_HOST = '127.0.0.1'
    DB_PORT = 3306
    DB_NAME = 'launchtoai'
    DB_USER = 'root'
    DB_PASSWORD = 'Panchal@1234'
