import os
import sys

# Ensure API is enabled before importing api module
os.environ["DDE_API_ENABLED"] = "true"

from modules.api import start_api_server

if __name__ == "__main__":
    print("Starting FastAPI Backend Server...")
    start_api_server()
