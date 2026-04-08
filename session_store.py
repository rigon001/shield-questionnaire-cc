"""
Shared session storage for multi-worker deployments
Uses file-based storage to share sessions across Gunicorn workers
"""

import json
import os
import pickle
import time
from pathlib import Path
from typing import Dict, Optional
from filelock import FileLock
import logging

logger = logging.getLogger("shield_questionnaire")

class SessionStore:
    """File-based session storage that works across multiple workers"""
    
    def __init__(self, storage_dir: str = ".sessions"):
        """
        Initialize session store
        
        Args:
            storage_dir: Directory to store session files
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        self.session_timeout = 3600  # 1 hour timeout
        
    def _get_session_path(self, session_id: str) -> Path:
        """Get the file path for a session"""
        return self.storage_dir / f"{session_id}.pkl"
    
    def _get_lock_path(self, session_id: str) -> Path:
        """Get the lock file path for a session"""
        return self.storage_dir / f"{session_id}.lock"
    
    def set(self, session_id: str, state_machine) -> None:
        """
        Store a state machine for a session
        
        Args:
            session_id: Session identifier
            state_machine: StateMachine instance to store
        """
        session_path = self._get_session_path(session_id)
        lock_path = self._get_lock_path(session_id)
        
        try:
            with FileLock(str(lock_path), timeout=5):
                data = {
                    'state_machine': state_machine,
                    'timestamp': time.time()
                }
                with open(session_path, 'wb') as f:
                    pickle.dump(data, f)
                logger.debug(f"Stored session {session_id}")
        except Exception as e:
            logger.error(f"Error storing session {session_id}: {e}")
            raise
    
    def get(self, session_id: str):
        """
        Retrieve a state machine for a session
        
        Args:
            session_id: Session identifier
            
        Returns:
            StateMachine instance or None if not found or expired
        """
        session_path = self._get_session_path(session_id)
        lock_path = self._get_lock_path(session_id)
        
        if not session_path.exists():
            return None
        
        try:
            with FileLock(str(lock_path), timeout=5):
                with open(session_path, 'rb') as f:
                    data = pickle.load(f)
                
                # Check if session has expired
                age = time.time() - data['timestamp']
                if age > self.session_timeout:
                    logger.info(f"Session {session_id} expired (age: {age:.0f}s)")
                    self.delete(session_id)
                    return None
                
                logger.debug(f"Retrieved session {session_id}")
                return data['state_machine']
        except FileNotFoundError:
            return None
        except Exception as e:
            logger.error(f"Error retrieving session {session_id}: {e}")
            return None
    
    def delete(self, session_id: str) -> None:
        """
        Delete a session
        
        Args:
            session_id: Session identifier
        """
        session_path = self._get_session_path(session_id)
        lock_path = self._get_lock_path(session_id)
        
        try:
            if session_path.exists():
                session_path.unlink()
            if lock_path.exists():
                lock_path.unlink()
            logger.debug(f"Deleted session {session_id}")
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {e}")
    
    def cleanup_expired(self) -> int:
        """
        Clean up expired sessions
        
        Returns:
            Number of sessions cleaned up
        """
        cleaned = 0
        current_time = time.time()
        
        for session_path in self.storage_dir.glob("*.pkl"):
            try:
                session_id = session_path.stem
                lock_path = self._get_lock_path(session_id)
                
                with FileLock(str(lock_path), timeout=5):
                    with open(session_path, 'rb') as f:
                        data = pickle.load(f)
                    
                    age = current_time - data['timestamp']
                    if age > self.session_timeout:
                        self.delete(session_id)
                        cleaned += 1
            except Exception as e:
                logger.error(f"Error cleaning up session {session_path}: {e}")
        
        if cleaned > 0:
            logger.info(f"Cleaned up {cleaned} expired sessions")
        
        return cleaned
