#!/usr/bin/env python3
"""
Simple Hello World module with configurable greeting functionality.
"""

import sys
from typing import Optional


def hello_world(name: Optional[str] = None, greeting: str = "Hello") -> str:
    """
    Generate a greeting message.
    
    Args:
        name: Optional name to greet. If None, uses "World"
        greeting: The greeting word to use (default: "Hello")
    
    Returns:
        str: The formatted greeting message
        
    Raises:
        TypeError: If greeting is not a string
        ValueError: If greeting is empty
    """
    if not isinstance(greeting, str):
        raise TypeError(f"Greeting must be a string, got {type(greeting).__name__}")
    
    if not greeting.strip():
        raise ValueError("Greeting cannot be empty or whitespace only")
    
    target = name if name and name.strip() else "World"
    return f"{greeting.strip()}, {target.strip()}!"


def main() -> int:
    """
    Main entry point for command-line usage.
    
    Returns:
        int: Exit code (0 for success, 1 for error)
    """
    try:
        # Check for command line arguments
        if len(sys.argv) > 1:
            name = sys.argv[1]
            greeting = sys.argv[2] if len(sys.argv) > 2 else "Hello"
            message = hello_world(name, greeting)
        else:
            message = hello_world()
        
        print(message)
        return 0
        
    except (TypeError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())