# SHIELD Questionnaire

Web-based questionnaire application for pancreatic cancer risk assessment.
The project uses FastAPI, YAML-defined state-machine flows, and optional LLM-powered contextual help.

## Features

- YAML-driven questionnaire flow with conditional branching
- Multiple state types: info, question, number, multiselect, end
- Session persistence across workers using file-based storage
- SQLite persistence for questionnaire responses
- Optional LLM help chat with topic guardrails
- Responsive UI with server-rendered templates

## Tech Stack

- Python 3.8+
- FastAPI + Uvicorn/Gunicorn
- Jinja2 templates + static assets
- SQLite

## Quick Start

1. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run in development mode:

```bash
uvicorn app:app --host 0.0.0.0 --port 8005 --reload
```

4. Open the app in your browser:

```text
http://localhost:8005
```

## Production Run

```bash
./run_gunicorn.sh
```

Stop:

```bash
./stop_gunicorn.sh
```

## Project Layout

```text
.
├── app.py
├── db.py
├── llm_client.py
├── logging_config.py
├── session_store.py
├── state_machine.py
├── requirements.txt
├── run_gunicorn.sh
├── stop_gunicorn.sh
├── flows/
├── templates/
└── static/
```

## Configuration Notes

- LLM help is configured in `llm_client.py` (`base_url`, `model`, timeout).
- Questionnaire definitions live under `flows/<language>/<flow_id>/domain.yml`.
- Runtime directories/files (such as logs, session files, and SQLite DB file) are generated locally and should not be committed.

## API Endpoints

- `GET /` - home page
- `GET /start/{flow_id}` - start questionnaire
- `GET /start/{language}/{flow_id}` - start questionnaire with language
- `GET /api/current_state` - current state
- `POST /api/submit_response` - submit response
- `POST /api/help` - contextual help chat
- `POST /api/go_back` - previous question
- `GET /api/health` - health check

## Development Tips

- Add or modify questions in flow YAML files under `flows/`.
- Keep commits limited to source/config/docs; exclude runtime outputs.
- Verify app behavior locally before pushing.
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
        alias questionnaire/static;
    }
}
```

## License

[Your License Here]

## Contact

For questions or issues.

rigon.sallauka@um.si
izidor.mlakar@um.si