#!/usr/bin/env python3
"""
Basic tests for the hello_world module.
"""

import unittest
from hello_world import hello_world


class TestHelloWorld(unittest.TestCase):
    """Test cases for hello_world function."""
    
    def test_default_hello_world(self):
        """Test default behavior."""
        result = hello_world()
        self.assertEqual(result, "Hello, World!")
    
    def test_with_name(self):
        """Test with custom name."""
        result = hello_world("Alice")
        self.assertEqual(result, "Hello, Alice!")
    
    def test_with_custom_greeting(self):
        """Test with custom greeting."""
        result = hello_world("Bob", "Hi")
        self.assertEqual(result, "Hi, Bob!")
    
    def test_empty_name_defaults_to_world(self):
        """Test that empty name defaults to World."""
        result = hello_world("")
        self.assertEqual(result, "Hello, World!")
        
        result = hello_world("   ")
        self.assertEqual(result, "Hello, World!")
    
    def test_whitespace_handling(self):
        """Test whitespace is properly stripped."""
        result = hello_world("  Alice  ", "  Hi  ")
        self.assertEqual(result, "Hi, Alice!")
    
    def test_invalid_greeting_type(self):
        """Test error handling for invalid greeting type."""
        with self.assertRaises(TypeError):
            hello_world("Alice", 123)
    
    def test_empty_greeting(self):
        """Test error handling for empty greeting."""
        with self.assertRaises(ValueError):
            hello_world("Alice", "")
        
        with self.assertRaises(ValueError):
            hello_world("Alice", "   ")


if __name__ == "__main__":
    unittest.main()