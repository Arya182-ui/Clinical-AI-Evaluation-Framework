import json
import logging
from .schema import Entity, EvaluationResult
from .llm_client import GroqClient

class EntityJudge:
    def __init__(self, client: GroqClient):
        self.client = client

    def evaluate_entity(self, entity: Entity) -> EvaluationResult:
        prompt = self._construct_prompt(entity)
        try:
            response_text = self.client.generate(prompt)
            response_text = self._clean_json_response(response_text)
            data = json.loads(response_text)
            return EvaluationResult(
                is_type_correct=data.get("is_type_correct", False),
                is_assertion_correct=data.get("is_assertion_correct", False),
                is_temporality_correct=data.get("is_temporality_correct", False),
                is_subject_correct=data.get("is_subject_correct", False),
                explanation=data.get("explanation", ""),
                corrected_type=data.get("corrected_type"),
                corrected_assertion=data.get("corrected_assertion"),
                corrected_temporality=data.get("corrected_temporality"),
                corrected_subject=data.get("corrected_subject")
            )
        except json.JSONDecodeError:
            logging.error(f"Failed to parse JSON response for entity: {entity.entity}")
            # Fail safe: mark as incorrect if we can't verify
            return EvaluationResult(
                is_type_correct=False, is_assertion_correct=False,
                is_temporality_correct=False, is_subject_correct=False,
                explanation="JSON Parse Error"
            )
        except Exception as e:
            logging.error(f"Error evaluating entity {entity.entity}: {str(e)}")
            return EvaluationResult(
                is_type_correct=False, is_assertion_correct=False,
                is_temporality_correct=False, is_subject_correct=False,
                explanation=f"Error: {str(e)}"
            )

    def _construct_prompt(self, entity: Entity) -> str:
        return f"""
You are a strict Clinical Data Evaluator.
Verify if the extracted Entity and its attributes are supported by the Text Snippet.

Text Snippet: "{entity.text}"

Extracted:
- Entity: "{entity.entity}"
- Type: {entity.entity_type}
- Assertion: {entity.assertion}
- Temporality: {entity.temporality}
- Subject: {entity.subject}

Task:
Return a JSON object indicating if each attribute is correct (true/false) based on the text. Only say 'true' if the text explicitly supports it.

REQUIRED JSON Structure:
{{
  "is_type_correct": boolean,
  "is_assertion_correct": boolean,
  "is_temporality_correct": boolean,
  "is_subject_correct": boolean,
  "explanation": "concise reason",
  "corrected_type": "string or null",
  "corrected_assertion": "string or null",
  "corrected_temporality": "string or null",
  "corrected_subject": "string or null"
}}
"""

    def _clean_json_response(self, response: str) -> str:
        """Removes markdown code blocks if present."""
        if "```json" in response:
            return response.split("```json")[1].split("```")[0].strip()
        if "```" in response:
            return response.split("```")[1].split("```")[0].strip()
        return response.strip()
