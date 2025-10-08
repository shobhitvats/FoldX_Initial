"""
Configuration Module for FoldX API
===================================
Centralized configuration management using environment variables.

Usage:
    from config import Config
    app.config.from_object(Config)
"""

import os
from pathlib import Path


class Config:
    """Base configuration class."""
    
    # Flask Configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file upload
    
    # FoldX Configuration
    FOLDX_BINARY = os.environ.get('FOLDX_BINARY', 'foldx')
    FOLDX_ROTABASE = os.environ.get('FOLDX_ROTABASE')
    
    # Temporary Directory Configuration
    TEMP_DIR = os.environ.get('TEMP_DIR', '/tmp')
    
    # Logging Configuration
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE', 'foldx_api.log')
    
    # Timeout Configuration (in seconds)
    REPAIR_TIMEOUT = int(os.environ.get('REPAIR_TIMEOUT', 300))  # 5 minutes
    BUILD_TIMEOUT = int(os.environ.get('BUILD_TIMEOUT', 600))    # 10 minutes


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Testing environment configuration."""
    DEBUG = True
    TESTING = True
    # Use different temp directory for tests
    TEMP_DIR = '/tmp/foldx_tests'


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(env_name=None):
    """
    Get configuration object based on environment name.
    
    Args:
        env_name: Environment name ('development', 'production', 'testing')
                  If None, uses FLASK_ENV environment variable
    
    Returns:
        Configuration class
    """
    if env_name is None:
        env_name = os.environ.get('FLASK_ENV', 'development')
    
    return config.get(env_name, config['default'])
