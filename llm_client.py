"""
LLM Client for Questionnaire Help Chat
Simple Q&A for helping users understand questionnaire questions
"""

import requests
import logging
from typing import Optional

logger = logging.getLogger('questionnaire.llm_client')


class LLMClient:
    """Simple LLM client for answering questions about the questionnaire"""
    
    def __init__(self):
        self.base_url = "http://164.8.66.93:8001/v1/chat/completions"
        self.model = "mistral-small-3.2-24b-instruct-2506"
        self.timeout = 30
        
    def _call_llm(self, messages: list) -> Optional[str]:
        """Call the LLM API and return response"""
        try:
            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 200,
                "stream": False
            }
            
            response = requests.post(
                self.base_url,
                json=payload,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                return content.strip()
            else:
                logger.error(f"LLM API error: {response.status_code} - {response.text}")
                return None
                
        except requests.exceptions.Timeout:
            logger.error("LLM API timeout")
            return None
        except Exception as e:
            logger.error(f"LLM API call failed: {str(e)}")
            return None
    
    def answer_question(self, user_question: str, current_question: str = None) -> str:
        """
        Answer user's question about the questionnaire
        
        Args:
            user_question: The question the user is asking
            current_question: The current questionnaire question for context
            
        Returns:
            Answer to the user's question
        """
        # Build system prompt with guardrails
        system_prompt = """You are a helpful assistant for a pancreatic cancer risk assessment questionnaire.

Your role is to help users understand the questions in the questionnaire and provide information related to pancreatic cancer risk factors ONLY.

Guidelines:
- Answer questions about the questionnaire questions clearly and concisely
- Provide short answers (2-3 sentences maximum)
- Only discuss topics related to pancreatic cancer, risk factors, family history, genetics, and medical conditions mentioned in the questionnaire
- If asked about unrelated topics, politely redirect: "I can only help with questions about this pancreatic cancer risk assessment. Please ask about the questionnaire questions."
- Do not provide medical advice or diagnoses
- Do not recommend specific treatments or medications
- Suggest consulting healthcare professionals for medical concerns
- Use clear, simple language

Answer in English only."""

        # Build messages
        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        # Add context if available
        if current_question:
            messages.append({
                "role": "system", 
                "content": f"Current questionnaire question: {current_question}"
            })
        
        messages.append({
            "role": "user",
            "content": user_question
        })
        
        # Get response
        response = self._call_llm(messages)
        
        if response:
            return response
        else:
            return "I'm sorry, I couldn't process your question right now. Please try again or contact support if the issue persists."
