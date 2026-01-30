#!/usr/bin/env python3
"""
Molt-Py CLI Entry Point

Usage:
    molt-py gateway --port 18789
    molt-py agent --message "Hello"
    molt-py agent --interactive
    molt-py sessions list
    molt-py status
"""

from moltpy.cli import main

if __name__ == "__main__":
    main()
