import os
import json
from typing import List, Dict, Optional, Any

class GroqClient:
    """Wrapper for Groq API using OpenAI compatibility."""
    GROQ_BASE_URL = "https://api.groq.com/openai/v1"
    GROQ_MODEL = "llama-3.3-70b-versatile"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not configured. Set it in environment variables.")
        
        try:
            # Try new OpenAI client (v1.0+)
            from openai import OpenAI
            self.client = OpenAI(api_key=self.api_key, base_url=self.GROQ_BASE_URL)
            self.use_legacy = False
        except ImportError:
            # Fallback to old OpenAI client (v0.28)
            import openai
            openai.api_key = self.api_key
            openai.api_base = self.GROQ_BASE_URL
            self.use_legacy = True

    def query_agent(self, messages: List[Dict[str, str]], temperature: float = 0.0) -> str:
        if not self.use_legacy:
            response = self.client.chat.completions.create(
                model=self.GROQ_MODEL,
                messages=messages,
                temperature=temperature,
                response_format={"type": "json_object"}
            )
            return response.choices[0].message.content or ""
        else:
            # Legacy OpenAI API call
            import openai
            response = openai.ChatCompletion.create(
                model=self.GROQ_MODEL,
                messages=messages,
                temperature=temperature,
                # Old API doesn't support response_format="json_object" usually, 
                # but Groq might ignore it or we handle it in prompt.
            )
            return response.choices[0]["message"]["content"] or ""

    def generate(self, prompt: str) -> str:
        """Helper to send a single generic user prompt."""
        return self.query_agent([{"role": "user", "content": prompt}])
