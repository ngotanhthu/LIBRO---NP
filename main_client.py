"""
Root entry point shortcut for LIBRO Desktop Client.
Allows running: python main_client.py
"""
import sys
import os

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from client.main_client import main

if __name__ == "__main__":
    main()
