# frontend/utils/env.py
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
def load_env():
    """Load environment variables from .env file"""
    # Look for .env file in current directory and parent directories
    current_dir = Path.cwd()
    for path in [current_dir] + list(current_dir.parents):
        env_file = path / ".env"
        if env_file.exists():
            load_dotenv(env_file)
            return str(env_file)
    
    # If no .env found, load from current directory (will create if needed)
    env_file = current_dir / ".env"
    load_dotenv(env_file)
    return None

def get_api_base_url() -> str:
    """Get API base URL from environment"""
    load_env()
    return os.getenv("API_BASE_URL", "").rstrip("/")

def get_env_var(key: str, default: str = "") -> str:
    """Get environment variable with fallback"""
    load_env()
    return os.getenv(key, default)

def ensure_env_file():
    """Ensure .env file exists with default values"""
    env_file = Path.cwd() / ".env"
    
    if not env_file.exists():
        default_content = """# GoToBots Frontend Configuration
API_BASE_URL=http://localhost:8000

# Optional: Logging level
LOG_LEVEL=INFO
"""
        env_file.write_text(default_content)
        return str(env_file)
    
    return None

# Auto-create .env file if it doesn't exist
ensure_env_file()