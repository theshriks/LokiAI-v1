#!/usr/bin/env python3
"""
Simple Action Logger
Logs all actions to a simple log file
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import os

class SimpleActionLogger:
    def __init__(self, log_dir: str = "./action_logs"):
        """Initialize the logger"""
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Create log file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = self.log_dir / f"actions_{timestamp}.log"
        self.console_log = self.log_dir / f"console_{timestamp}.log"
        
        # Write header
        with open(self.log_file, 'w') as f:
            f.write(f"Action Log - Started at {datetime.now().isoformat()}\n")
            f.write("=" * 80 + "\n")
        
        with open(self.console_log, 'w') as f:
            f.write(f"Console Log - Started at {datetime.now().isoformat()}\n")
            f.write("=" * 80 + "\n")
    
    def log_action(self, action_type: str, details: Dict[str, Any]):
        """Log an action with timestamp"""
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "action_type": action_type,
            "details": details
        }
        
        # Write to log file
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(log_entry) + "\n")
        
        # Also write to console log
        with open(self.console_log, 'a') as f:
            f.write(f"[{timestamp}] {action_type}: {json.dumps(details)}\n")
        
        # Also print to console for immediate feedback
        print(f"[{timestamp}] {action_type}: {json.dumps(details)}")
        
        return log_entry
    
    def log_tool_call(self, tool_name: str, params: Dict[str, Any], 
                     result: Optional[Dict[str, Any]] = None, 
                     error: Optional[str] = None):
        """Log a tool call"""
        details = {
            "tool": tool_name,
            "params": params,
            "result": result,
            "error": error,
            "success": error is None
        }
        return self.log_action("tool_call", details)
    
    def log_user_input(self, user_input: str):
        """Log user input"""
        return self.log_action("user_input", {"input": user_input})
    
    def log_agent_response(self, response: str):
        """Log agent response"""
        return self.log_action("agent_response", {"response": response[:500]})
    
    def log_error(self, error_msg: str, context: Optional[Dict] = None):
        """Log an error"""
        return self.log_action("error", {
            "error": error_msg,
            "context": context or {}
        })

# Global logger instance
_logger = None

def get_logger():
    """Get or create the global logger instance"""
    global _logger
    if _logger is None:
        _logger = SimpleActionLogger()
    return _logger

def log_tool_call(tool_name: str, params: Dict[str, Any], 
                  result: Optional[Dict[str, Any]] = None, 
                  error: Optional[str] = None):
    """Log a tool call"""
    logger = get_logger()
    return logger.log_tool_call(tool_name, params, result, error)

def log_user_input(user_input: str):
    """Log user input"""
    logger = get_logger()
    return logger.log_user_input(user_input)

def log_agent_response(response: str):
    """Log agent response"""
    logger = get_logger()
    return logger.log_agent_response(response)

def log_error(error_msg: str, context: Optional[Dict] = None):
    """Log an error"""
    logger = get_logger()
    return logger.log_error(error_msg, context)

# Example usage
if __name__ == "__main__":
    # Example usage
    logger = SimpleActionLogger()
    
    # Example 1: Log a tool call
    logger.log_tool_call(
        tool_name="readFile",
        params={"path": "/path/to/file.txt"},
        result={"size": 1024, "lines": 50}
    )
    
    # Example 2: Log user input
    logger.log_user_input("Show me the current directory")
    
    # Example 3: Log agent response
    logger.log_agent_response("The current directory contains: file1.txt, file2.txt")
    
    # Example 4: Log an error
    logger.log_error("File not found", {"file": "config.json"})
    
    print(f"Logs saved to: {logger.log_file}")
    print(f"Console log: {logger.console_log}")