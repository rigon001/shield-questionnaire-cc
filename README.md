# SHIELD Pancreatic Cancer Risk Assessment Questionnaire

A web-based questionnaire system for assessing pancreatic cancer risk factors under the SHIELD program. This application uses a state machine architecture with AI-powered help chat to guide users through the assessment process.

## Features

- **State Machine Flow**: Question flow defined in YAML with conditional branching based on responses
- **Multiple Question Types**: 
  - Single choice questions
  - Multiple selection
  - Numeric input with validation
  - Information screens
- **AI-Powered Help Chat**: Integrated chatbot using vLLM for question clarification (pancreatic cancer topics only)
- **Natural Language Input**: Questions answered by clicking buttons or numeric input
- **Session Management**: Multi-worker safe session storage with automatic cleanup
- **Progress Tracking**: Visual progress bar with step indicators
- **Response Persistence**: SQLite database for storing completed assessments
- **Responsive Design**: Mobile-friendly interface
- **Export Results**: JSON export functionality for data analysis

## Installation

### Prerequisites

- Python 3.8 or higher
- vLLM server running (for AI features)
- SQLite3

### Setup

1. Clone or navigate to the questionnaire directory:
```bash
cd /home/ai4hope/shield/questionnaire
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Linux/Mac
# or
venv\Scripts\activate  # On Windows
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure the vLLM endpoint (if needed):
Edit `llama_client.py` and update the `base_url`:
```python
self.base_url = "http://your-vllm-server:8001/v1/chat/completions"
```

## Running the Application

### Development Mode

Run with Uvicorn for development:
```bash
uvicorn app:app --host 0.0.0.0 --port 8005 --reload
```

### Production Mode

Use Gunicorn with multiple workers:
```bash
# Start the server
./run_gunicorn.sh

# Stop the server
./stop_gunicorn.sh
```

The application will be available at: `http://localhost:8005`

## Project Structure

```
questionnaire/
├── app.py                      # Main FastAPI application
├── state_machine.py            # State machine logic and flow management
├── llm_client.py               # vLLM API client for help chat only
├── session_store.py            # Multi-worker session management
├── db.py                       # SQLite database operations
├── logging_config.py           # Centralized logging configuration
├── requirements.txt            # Python dependencies
├── run_gunicorn.sh             # Production startup script
├── stop_gunicorn.sh            # Production shutdown script
├── flows/
│   └── en/
│       └── shield_risk_assessment/
│           └── domain.yml      # Question flow definition
├── templates/
│   ├── base.html               # Base template
│   ├── index.html              # Home page
│   ├── questionnaire.html      # Main questionnaire interface
│   ├── results.html            # Results display
│   └── error.html              # Error page
├── static/
│   ├── css/
│   │   ├── base.css            # Global styles
│   │   ├── index.css           # Home page styles
│   │   ├── questionnaire.css   # Questionnaire styles
│   │   └── results.css         # Results page styles
│   └── js/
│       └── questionnaire.js    # Client-side logic
├── logs/                       # Application logs
├── .sessions/                  # Session data storage
└── questionnaire.db            # SQLite database

```

## API Endpoints

### User-Facing Pages
- `GET /` - Home page with available questionnaires
- `GET /start/{flow_id}` - Start a questionnaire
- `GET /results` - View results after completion

### API Endpoints
- `GET /api/current_state` - Get current question state
- `POST /api/submit_response` - Submit an answer
- `POST /api/help` - Get help with current question (AI chat)
- `POST /api/go_back` - Navigate to previous question
- `GET /api/health` - Health check endpoint

## Configuration

### LLM Settings

Edit `llm_client.py` to configure the vLLM endpoint:
```python
self.base_url = "http://your-vllm-server:8001/v1/chat/completions"
```

The LLM is configured with guardrails to only answer questions related to:
- Pancreatic cancer risk assessment
- Family history and genetics
- Medical conditions mentioned in the questionnaire
- Understanding questionnaire questions

The LLM will NOT answer unrelated questions and will politely redirect users.

### Application Settings

Edit `app.py` to configure:
- Port number (default: 8005)
- CORS settings
- Session timeout

### Flow Definition

Questionnaire flows are defined in YAML files under `flows/<language>/<flow_id>/domain.yml`.

Example structure:
```yaml
flow_id: shield_risk_assessment
name: SHIELD Pancreatic Cancer Risk Assessment
description: Assess risk factors for pancreatic cancer
language: en

states:
  welcome:
    type: info
    message: Welcome message
    next: question_1
    
  question_1:
    type: question
    question: Your question text
    help: Optional help text
    options:
      - text: Option 1
        value: option1
      - text: Option 2
        value: option2
    next: 
      option1: next_state_1
      option2: next_state_2
```

### Database

The SQLite database (`questionnaire.db`) is created automatically on first run. It stores:
- Session ID
- Flow ID
- All responses (as JSON)
- Timestamps
- Completion status

## Help Chat Feature

The integrated help chat allows users to ask questions about the current questionnaire question.

**Guardrails:**
- Only answers questions related to pancreatic cancer risk assessment
- Provides short, concise answers (2-3 sentences)
- Redirects off-topic questions back to the questionnaire
- Does not provide medical advice or diagnoses
- Recommends consulting healthcare professionals when appropriate

Quick help examples:
- "What does FDR mean?"
- "Why are you asking about my family history?"
- "What is a pancreatic cyst?"

## Removed Features

- Sessions are stored as pickle files in `.sessions/`
- File locking ensures multi-worker safety
- Automatic cleanup of expired sessions (1-hour timeout)
- Session IDs are stored in browser cookies

## Logging

Logs are stored in the `logs/` directory:
- `app.log` - Application logs with rotation (10MB max, 5 backups)
- `access.log` - HTTP access logs (production mode)
- `error.log` - Error logs (production mode)

## Development

### Adding New Questions

1. Edit `flows/en/shield_risk_assessment/domain.yml`
2. Add new state with appropriate type
3. Update conditional logic in previous states
4. Restart the application

### Adding New Languages

1. Create directory: `flows/<lang_code>/shield_risk_assessment/`
2. Copy and translate `domain.yml`
3. Update `flow_id` to include language code
4. Application will auto-discover new flows

### Testing

Test individual components:
```bash
# Test database
python -c "from db import QuestionnaireDatabase; db = QuestionnaireDatabase(); print('DB OK')"

# Test state machine
python -c "from state_machine import QuestionnaireManager; mgr = QuestionnaireManager(); print(mgr.list_flows())"

# Test LLM client
python -c "from llm_client import LLMClient; client = LLMClient(); print('LLM OK')"
```

## Troubleshooting

### vLLM Connection Issues
- Verify vLLM server is running: `curl http://164.8.66.93:8001/health`
- Check network connectivity
- Update `base_url` in `llm_client.py`
- Help chat will show error messages if LLM is unavailable

### Session Issues
- Clear session directory: `rm -rf .sessions/*`
- Check file permissions on `.sessions/` directory
- Verify FileLock is installed: `pip install filelock`

### Database Issues
- Delete and recreate: `rm questionnaire.db` (data will be lost)
- Check SQLite version: `sqlite3 --version`
- Verify write permissions in project directory

### Port Already in Use
- Change port in `app.py` and `run_gunicorn.sh`
- Kill existing process: `lsof -ti:8005 | xargs kill`

## Security Considerations

- Sessions are stored server-side (not in cookies)
- No authentication required (designed for anonymous assessments)
- Add authentication middleware if needed for sensitive deployments
- Use HTTPS in production
- Configure CORS origins appropriately

## Production Deployment

1. Use Gunicorn with multiple workers
2. Set up nginx as reverse proxy
3. Configure SSL certificates
4. Set up log rotation
5. Monitor with systemd or supervisord
6. Regular database backups

Example nginx configuration:
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:8005;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    location /static {
        alias /home/ai4hope/shield/questionnaire/static;
    }
}
```

## License

[Your License Here]

## Contact

For questions or issues, contact the AI4Hope team.
