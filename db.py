"""
Database module for storing questionnaire responses
Uses SQLite for simplicity and portability
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


class QuestionnaireDatabase:
    """Simple database for storing questionnaire responses"""
    
    def __init__(self, db_path: str = "shield_responses.db"):
        """
        Initialize database connection
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.connection = None
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema"""
        self.connection = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        
        cursor = self.connection.cursor()
        
        # Create responses table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL UNIQUE,
                flow_id TEXT NOT NULL,
                flow_name TEXT,
                language TEXT,
                responses_json TEXT NOT NULL,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create index on session_id
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_session_id 
            ON responses(session_id)
        ''')
        
        # Create index on completed_at
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_completed_at 
            ON responses(completed_at)
        ''')
        
        self.connection.commit()
        logger.info(f"Database initialized at {self.db_path}")
    
    def save_response(
        self,
        session_id: str,
        flow_id: str,
        flow_name: str,
        language: str,
        responses: Dict[str, Any],
        is_complete: bool = False
    ) -> int:
        """
        Save or update a questionnaire response
        
        Args:
            session_id: Session identifier
            flow_id: Questionnaire flow ID
            flow_name: Questionnaire name
            language: Language code
            responses: Response data
            is_complete: Whether the questionnaire is complete
            
        Returns:
            Row ID
        """
        cursor = self.connection.cursor()
        
        responses_json = json.dumps(responses)
        now = datetime.now().isoformat()
        
        # Check if record exists
        cursor.execute('SELECT id, started_at FROM responses WHERE session_id = ?', (session_id,))
        existing = cursor.fetchone()
        
        if existing:
            # Update existing record
            row_id = existing['id']
            started_at = existing['started_at']
            
            if is_complete:
                cursor.execute('''
                    UPDATE responses 
                    SET responses_json = ?,
                        completed_at = ?,
                        updated_at = ?
                    WHERE session_id = ?
                ''', (responses_json, now, now, session_id))
            else:
                cursor.execute('''
                    UPDATE responses 
                    SET responses_json = ?,
                        updated_at = ?
                    WHERE session_id = ?
                ''', (responses_json, now, session_id))
        else:
            # Insert new record
            cursor.execute('''
                INSERT INTO responses 
                (session_id, flow_id, flow_name, language, responses_json, started_at, completed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                session_id,
                flow_id,
                flow_name,
                language,
                responses_json,
                now,
                now if is_complete else None
            ))
            row_id = cursor.lastrowid
        
        self.connection.commit()
        logger.debug(f"Saved response for session {session_id} (complete: {is_complete})")
        
        return row_id
    
    def get_response(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a response by session ID
        
        Args:
            session_id: Session identifier
            
        Returns:
            Response data or None
        """
        cursor = self.connection.cursor()
        cursor.execute('SELECT * FROM responses WHERE session_id = ?', (session_id,))
        row = cursor.fetchone()
        
        if row:
            return {
                'id': row['id'],
                'session_id': row['session_id'],
                'flow_id': row['flow_id'],
                'flow_name': row['flow_name'],
                'language': row['language'],
                'responses': json.loads(row['responses_json']),
                'started_at': row['started_at'],
                'completed_at': row['completed_at'],
                'created_at': row['created_at'],
                'updated_at': row['updated_at']
            }
        
        return None
    
    def get_all_completed_responses(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get all completed responses
        
        Args:
            limit: Optional limit on number of results
            
        Returns:
            List of response data
        """
        cursor = self.connection.cursor()
        
        query = 'SELECT * FROM responses WHERE completed_at IS NOT NULL ORDER BY completed_at DESC'
        if limit:
            query += f' LIMIT {limit}'
        
        cursor.execute(query)
        rows = cursor.fetchall()
        
        return [
            {
                'id': row['id'],
                'session_id': row['session_id'],
                'flow_id': row['flow_id'],
                'flow_name': row['flow_name'],
                'language': row['language'],
                'responses': json.loads(row['responses_json']),
                'started_at': row['started_at'],
                'completed_at': row['completed_at'],
                'created_at': row['created_at'],
                'updated_at': row['updated_at']
            }
            for row in rows
        ]
    
    def delete_response(self, session_id: str) -> bool:
        """
        Delete a response
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if deleted, False if not found
        """
        cursor = self.connection.cursor()
        cursor.execute('DELETE FROM responses WHERE session_id = ?', (session_id,))
        self.connection.commit()
        
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info(f"Deleted response for session {session_id}")
        
        return deleted
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get database statistics
        
        Returns:
            Statistics dictionary
        """
        cursor = self.connection.cursor()
        
        cursor.execute('SELECT COUNT(*) as total FROM responses')
        total = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as completed FROM responses WHERE completed_at IS NOT NULL')
        completed = cursor.fetchone()['completed']
        
        cursor.execute('SELECT COUNT(DISTINCT flow_id) as flows FROM responses')
        flows = cursor.fetchone()['flows']
        
        return {
            'total_responses': total,
            'completed_responses': completed,
            'incomplete_responses': total - completed,
            'distinct_flows': flows
        }
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed")
