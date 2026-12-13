"""
Root entry point shortcut for LIBRO TCP Socket Server.
Allows running: python main_server.py
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from server.main_server import SmartLibraryServer

def main():
    server = SmartLibraryServer()
    server.start()

if __name__ == "__main__":
    main()
