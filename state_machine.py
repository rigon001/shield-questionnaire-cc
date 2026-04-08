"""
State Machine Orchestrator for SHIELD Questionnaire Flows
Handles navigation through questionnaire states and manages responses with conditional logic
"""
import yaml
import json
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path

# Setup logger
logger = logging.getLogger(__name__)


class StateMachine:
    """
    Finite-state machine for managing questionnaire flows with conditional branching
    """
    
    def __init__(self, flow_file: str, metadata: Optional[Dict[str, Any]] = None):
        """
        Initialize the state machine with a questionnaire flow definition
        
        Args:
            flow_file: Path to YAML flow definition file
            metadata: Optional metadata (e.g., language, questionnaire id)
        """
        self.flow_file = flow_file
        self.metadata = metadata or {}
        self.language_override = self.metadata.get("language")
        self.flow_data = self._load_flow()
        self.current_state = "welcome"
        self.responses: Dict[str, Any] = {}
        self.history: List[str] = []
        
    def _load_flow(self) -> Dict[str, Any]:
        """Load questionnaire flow from YAML file"""
        with open(self.flow_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def get_flow_info(self) -> Dict[str, str]:
        """Get basic information about the flow"""
        info = {
            "name": self.flow_data.get("name", "Unknown"),
            "description": self.flow_data.get("description", ""),
            "version": self.flow_data.get("version", "1.0"),
            "language": self.flow_data.get("language", "en")
        }
        
        # Override language if provided externally
        if self.language_override:
            info["language"] = self.language_override
        
        return info
    
    def get_language(self) -> str:
        """Get the questionnaire language code (e.g., 'en', 'sl', 'es')"""
        return self.language_override or self.flow_data.get("language", "en")
    
    def get_current_state(self) -> Dict[str, Any]:
        """Get the current state details"""
        if self.current_state not in self.flow_data["states"]:
            raise ValueError(f"Invalid state: {self.current_state}")
        
        state = self.flow_data["states"][self.current_state].copy()
        state["state_id"] = self.current_state
        logger.debug(f"[GET_CURRENT_STATE] Returning state: {self.current_state}, type: {state.get('type')}, question_id: {state.get('question_id')}")
        return state
    
    def is_complete(self) -> bool:
        """Check if the questionnaire is complete"""
        current = self.get_current_state()
        return current.get("type") == "end"
    
    def _evaluate_condition(self, condition: str) -> bool:
        """
        Evaluate a conditional expression
        
        Args:
            condition: Condition string (e.g., "age > 50", "family_history == 'yes'")
            
        Returns:
            Boolean result of condition
        """
        try:
            # Create a safe evaluation context with responses
            eval_context = {}
            for key, value in self.responses.items():
                if isinstance(value, dict):
                    eval_context[key] = value.get("value")
                else:
                    eval_context[key] = value
            
            # Evaluate the condition
            result = eval(condition, {"__builtins__": {}}, eval_context)
            return bool(result)
        except Exception as e:
            logger.warning(f"Error evaluating condition '{condition}': {e}")
            return False
    
    def record_response(self, value: Any) -> str:
        """
        Record a response and transition to next state
        
        Args:
            value: The response value (depends on question type)
            
        Returns:
            The next state ID
        """
        logger.info(f"[RECORD_RESPONSE] Current state ID: {self.current_state}")
        logger.info(f"[RECORD_RESPONSE] Value received: {value}")
        logger.info(f"[RECORD_RESPONSE] Current history: {self.history}")
        
        current = self.get_current_state()
        state_type = current.get("type")
        logger.info(f"[RECORD_RESPONSE] Current state data: type={state_type}, question_id={current.get('question_id')}")
        
        if state_type == "end":
            raise ValueError("Cannot record response - questionnaire is complete")
        
        # For info states, just move to next
        if state_type == "info":
            next_state = current.get("next")
            if not next_state:
                raise ValueError("Info state must have a 'next' field")
            self.history.append(self.current_state)
            self.current_state = next_state
            return next_state
        
        # For question states with options
        if state_type == "question":
            question_id = current.get("question_id")
            options = current.get("options", [])
            
            if not options:
                # Free text question
                next_state = current.get("next")
                if not next_state:
                    raise ValueError("Question without options must have a 'next' field")
                
                self.responses[question_id] = {
                    "value": value,
                    "text": str(value),
                    "question": current.get("question")
                }
                self.history.append(self.current_state)
                self.current_state = next_state
                return next_state
            
            # Validate response value
            valid_values = [opt["value"] for opt in options]
            logger.info(f"[RECORD_RESPONSE] Validating question state. Question ID: {question_id}")
            logger.info(f"[RECORD_RESPONSE] Valid values: {valid_values}")
            logger.info(f"[RECORD_RESPONSE] Received value: {value}")
            if value not in valid_values:
                logger.error(f"[RECORD_RESPONSE] Validation failed! Value '{value}' not in {valid_values}")
                raise ValueError(f"Invalid response value: {value}. Must be one of {valid_values}")
            
            # Find the next state and text for selected option
            next_state = None
            option_text = None
            for opt in options:
                if opt["value"] == value:
                    next_state = opt.get("next")
                    option_text = opt.get("text")
                    break
            
            if not next_state:
                raise ValueError(f"No next state found for value: {value}")
            
            # Record the response
            self.responses[question_id] = {
                "value": value,
                "text": option_text,
                "question": current.get("question")
            }
            self.history.append(self.current_state)
            self.current_state = next_state
            return next_state
        
        # For number input states
        if state_type == "number":
            question_id = current.get("question_id")
            min_val = current.get("min")
            max_val = current.get("max")
            
            # Validate number
            try:
                value = float(value)
                if min_val is not None and value < min_val:
                    raise ValueError(f"Value must be at least {min_val}")
                if max_val is not None and value > max_val:
                    raise ValueError(f"Value must be at most {max_val}")
            except (ValueError, TypeError) as e:
                raise ValueError(f"Invalid number value: {e}")
            
            # Record the response first (needed for conditional evaluation)
            self.responses[question_id] = {
                "value": value,
                "text": str(value),
                "question": current.get("question")
            }
            
            # Check for conditional routing
            conditional_next = current.get("conditional_next")
            if conditional_next:
                for condition_rule in conditional_next:
                    condition = condition_rule.get("condition")
                    if condition and self._evaluate_condition(condition):
                        next_state = condition_rule.get("next")
                        if next_state:
                            self.history.append(self.current_state)
                            self.current_state = next_state
                            return next_state
                # If no condition matches, use default next if provided
                next_state = current.get("next")
                if next_state:
                    self.history.append(self.current_state)
                    self.current_state = next_state
                    return next_state
                raise ValueError("No matching condition and no default next state")
            
            # Simple next state (no conditions)
            next_state = current.get("next")
            if not next_state:
                raise ValueError("Number state must have a 'next' or 'conditional_next' field")
            
            self.history.append(self.current_state)
            self.current_state = next_state
            return next_state
        
        # For multi-select questions
        if state_type == "multiselect":
            question_id = current.get("question_id")
            options = current.get("options", [])
            
            # Validate that value is a list
            if not isinstance(value, list):
                value = [value]
            
            valid_values = [opt["value"] for opt in options]
            for v in value:
                if v not in valid_values:
                    raise ValueError(f"Invalid value: {v}. Must be one of {valid_values}")
            
            # Get texts for selected values
            selected_texts = [
                opt["text"] for opt in options if opt["value"] in value
            ]
            
            # Record the response first (needed for conditional evaluation)
            self.responses[question_id] = {
                "value": value,
                "text": ", ".join(selected_texts),
                "question": current.get("question")
            }
            
            # Check for conditional routing
            conditional_next = current.get("conditional_next")
            if conditional_next:
                for condition_rule in conditional_next:
                    condition = condition_rule.get("condition")
                    if condition and self._evaluate_condition(condition):
                        next_state = condition_rule.get("next")
                        if next_state:
                            self.history.append(self.current_state)
                            self.current_state = next_state
                            return next_state
                # If no condition matches, use default next if provided
                next_state = current.get("next")
                if next_state:
                    self.history.append(self.current_state)
                    self.current_state = next_state
                    return next_state
                raise ValueError("No matching condition and no default next state")
            
            # Simple next state (no conditions)
            next_state = current.get("next")
            if not next_state:
                raise ValueError("Multiselect state must have a 'next' or 'conditional_next' field")
            
            self.history.append(self.current_state)
            self.current_state = next_state
            return next_state
        
        raise ValueError(f"Unknown state type: {state_type}")
    
    def go_back(self) -> Optional[str]:
        """
        Navigate back to previous state
        
        Returns:
            The previous state ID, or None if at the beginning
        """
        logger.info(f"[GO_BACK] Starting go_back. Current state: {self.current_state}")
        logger.info(f"[GO_BACK] History before: {self.history}")
        logger.info(f"[GO_BACK] Responses before: {list(self.responses.keys())}")
        
        if not self.history:
            logger.info("[GO_BACK] No history, cannot go back")
            return None
        
        # Get current state info
        current_state_data = self.flow_data["states"][self.current_state]
        current_state_type = current_state_data.get("type")
        logger.info(f"[GO_BACK] Current state type: {current_state_type}")
        
        # Remove response for the current state (the one we're leaving)
        if current_state_type in ["question", "number", "multiselect"]:
            question_id = current_state_data.get("question_id")
            if question_id and question_id in self.responses:
                logger.info(f"[GO_BACK] Deleting response for current state question_id: {question_id}")
                del self.responses[question_id]
        
        # Get previous state info
        prev_state_id = self.history[-1]
        prev_state = self.flow_data["states"][prev_state_id]
        logger.info(f"[GO_BACK] Previous state ID: {prev_state_id}, type: {prev_state.get('type')}")
        
        # Remove response for the previous state (the one we're going back to)
        # This allows the user to re-answer it
        if prev_state.get("type") in ["question", "number", "multiselect"]:
            question_id = prev_state.get("question_id")
            if question_id and question_id in self.responses:
                logger.info(f"[GO_BACK] Deleting response for previous state question_id: {question_id}")
                del self.responses[question_id]
        
        # Move back
        self.current_state = self.history.pop()
        logger.info(f"[GO_BACK] After go_back. Current state: {self.current_state}")
        logger.info(f"[GO_BACK] History after: {self.history}")
        logger.info(f"[GO_BACK] Responses after: {list(self.responses.keys())}")
        return self.current_state
    
    def get_responses(self) -> Dict[str, Any]:
        """Get all recorded responses"""
        return self.responses.copy()
    
    def get_responses_values_only(self) -> Dict[str, Any]:
        """Get responses with only values"""
        return {
            question_id: response["value"] if isinstance(response, dict) else response
            for question_id, response in self.responses.items()
        }
    
    def get_responses_json(self) -> str:
        """Get all responses as JSON string"""
        return json.dumps(self.responses, indent=2)
    
    def get_responses_values_json(self) -> str:
        """Get responses as JSON string with only values"""
        return json.dumps(self.get_responses_values_only(), indent=2)
    
    def get_progress(self) -> Dict[str, Any]:
        """
        Get progress information
        
        Returns:
            Dict with progress stats
        """
        total_questions = sum(
            1 for state in self.flow_data["states"].values()
            if state.get("type") in ["question", "number", "multiselect"]
        )
        answered = len(self.responses)
        
        # If questionnaire is complete, show 100%
        is_complete = self.is_complete()
        if is_complete:
            percentage = 100.0
        else:
            percentage = round((answered / total_questions * 100) if total_questions > 0 else 0, 1)
        
        return {
            "total_questions": total_questions,
            "answered": answered,
            "percentage": percentage,
            "can_go_back": len(self.history) > 0,
            "is_complete": is_complete
        }
    
    def reset(self):
        """Reset the state machine to initial state"""
        self.current_state = "welcome"
        self.responses = {}
        self.history = []


class QuestionnaireManager:
    """
    Manager for multiple questionnaire flows
    """
    
    def __init__(self, flows_directory: str = "flows"):
        """
        Initialize the manager
        
        Args:
            flows_directory: Directory containing flow YAML files
        """
        self.flows_dir = Path(flows_directory)
        self.available_flows = self._discover_flows()
    
    def _normalize_language(self, language: Optional[str]) -> Optional[str]:
        """Normalize a language code"""
        if language is None:
            return None
        return str(language).strip().lower()
    
    def _build_flow_key(self, flow_id: str, language: Optional[str]) -> str:
        """Create a unique key for a flow/language combination"""
        normalized_language = self._normalize_language(language)
        return f"{normalized_language}:{flow_id}" if normalized_language else flow_id
    
    def _find_flow_file(self, directory: Path) -> Optional[Path]:
        """Locate the YAML file for a questionnaire"""
        preferred_names = ("domain.yaml", "domain.yml", "flow.yaml", "flow.yml")
        for name in preferred_names:
            candidate = directory / name
            if candidate.exists():
                return candidate
        
        # Fallback: first YAML/YML file
        for yaml_file in sorted(directory.glob("*.ya?ml")):
            return yaml_file
        
        return None
    
    def _load_flow_record(self, yaml_path: Path, fallback_id: str, default_language: Optional[str] = None) -> Dict[str, Any]:
        """Load metadata for a flow file"""
        flow_data: Dict[str, Any] = {}
        try:
            with open(yaml_path, 'r', encoding='utf-8') as f:
                loaded = yaml.safe_load(f)
                if isinstance(loaded, dict):
                    flow_data = loaded
        except Exception as e:
            logger.error(f"Error loading flow metadata from {yaml_path}: {e}")
        
        display_name = flow_data.get("name") or fallback_id.replace("_", " ").title()
        description = flow_data.get("description", "")
        language = self._normalize_language(flow_data.get("language") or default_language)
        questionnaire_id = flow_data.get("id") or flow_data.get("questionnaire_id") or fallback_id
        
        return {
            "file": str(yaml_path),
            "name": display_name,
            "description": description,
            "language": language,
            "questionnaire_id": questionnaire_id,
            "language_required": bool(default_language)
        }
    
    def _discover_flows(self) -> Dict[str, Dict[str, Any]]:
        """Discover all available questionnaire flows"""
        flows: Dict[str, Dict[str, Any]] = {}
        
        if not self.flows_dir.exists():
            return flows
        
        # New structure: flows/<language>/<questionnaire>/domain.yml
        for language_dir in sorted(self.flows_dir.iterdir()):
            if not language_dir.is_dir():
                continue
            
            language_code = self._normalize_language(language_dir.name)
            
            for questionnaire_dir in sorted(language_dir.iterdir()):
                if not questionnaire_dir.is_dir():
                    continue
                
                flow_file = self._find_flow_file(questionnaire_dir)
                if not flow_file:
                    continue
                
                fallback_id = questionnaire_dir.name
                record = self._load_flow_record(flow_file, fallback_id=fallback_id, default_language=language_code)
                record["language_required"] = True
                
                key = self._build_flow_key(record["questionnaire_id"], language_code)
                flows[key] = record
        
        return flows
    
    def list_flows(self) -> List[Dict[str, Any]]:
        """List all available flows"""
        flows = [
            {
                "id": info["questionnaire_id"],
                "name": info["name"],
                "description": info["description"],
                "language": info.get("language"),
                "language_required": info.get("language_required", False)
            }
            for info in self.available_flows.values()
        ]
        
        flows.sort(key=lambda item: (item["name"].lower(), item.get("language") or ""))
        return flows
    
    def create_state_machine(self, flow_id: str, language: Optional[str] = None) -> StateMachine:
        """
        Create a new state machine instance for a flow
        
        Args:
            flow_id: The flow identifier
            language: Language/locale code (optional)
            
        Returns:
            StateMachine instance
        """
        flow_info: Optional[Dict[str, Any]] = None
        
        if language:
            key = self._build_flow_key(flow_id, language)
            flow_info = self.available_flows.get(key)
            if not flow_info:
                raise ValueError(f"Unknown flow '{flow_id}' for language '{language}'.")
        else:
            key = self._build_flow_key(flow_id, None)
            flow_info = self.available_flows.get(key)
            
            if not flow_info:
                matches = [
                    info for info in self.available_flows.values()
                    if info["questionnaire_id"] == flow_id
                ]
                
                if len(matches) == 1:
                    flow_info = matches[0]
        
        if not flow_info:
            available = sorted({info['questionnaire_id'] for info in self.available_flows.values()})
            raise ValueError(f"Unknown flow: {flow_id}. Available flows: {available}")
        
        return StateMachine(
            flow_info["file"],
            metadata={
                "language": flow_info.get("language"),
                "questionnaire_id": flow_info.get("questionnaire_id")
            }
        )
