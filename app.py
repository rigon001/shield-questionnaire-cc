"""
Main Application - SHIELD Questionnaire System with Llama 3.1 Integration
Provides a FastAPI web interface for completing questionnaires with NLU and help chat support
"""
from fastapi import FastAPI, Request, HTTPException, Cookie
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import os
import uuid
from pathlib import Path
from contextlib import asynccontextmanager
import time

from state_machine import StateMachine, QuestionnaireManager
from llm_client import LLMClient
from logging_config import get_logger, RequestLogger
from session_store import SessionStore
from db import QuestionnaireDatabase

# Setup logging
logger = get_logger("shield_questionnaire")
request_logger = RequestLogger(logger)

# Initialize paths
BASE_DIR = Path(__file__).parent
FLOWS_DIR = BASE_DIR / 'flows'
TEMPLATES_DIR = BASE_DIR / 'templates'
STATIC_DIR = BASE_DIR / 'static'

# Shared stores
session_store = SessionStore(storage_dir=str(BASE_DIR / '.sessions'))
db = QuestionnaireDatabase(str(BASE_DIR / 'shield_responses.db'))

# Initialize managers
questionnaire_manager = QuestionnaireManager(str(FLOWS_DIR))
llm_client = LLMClient()


# Pydantic models
class SubmitResponseRequest(BaseModel):
    value: Any = Field(..., description="Response value")


class HelpRequest(BaseModel):
    question: str = Field(..., description="User's help question")


class StateResponse(BaseModel):
    state: Dict[str, Any]
    progress: Dict[str, Any]


class SubmitResponseResponse(BaseModel):
    success: bool
    next_state: Optional[str] = None
    state: Optional[Dict[str, Any]] = None
    progress: Optional[Dict[str, Any]] = None


class HelpResponse(BaseModel):
    success: bool
    message: str


class GoBackResponse(BaseModel):
    success: bool
    state: Optional[Dict[str, Any]] = None
    progress: Optional[Dict[str, Any]] = None
    message: Optional[str] = None


class ResultsResponse(BaseModel):
    flow_info: Dict[str, str]
    responses: Dict[str, Any]
    responses_json: str
    responses_json_values: str


class HealthResponse(BaseModel):
    status: str
    llama_available: bool
    available_flows: int
    database_stats: Dict[str, Any]


# Lifespan context manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("Starting SHIELD Questionnaire Application")
    
    # Create directories
    os.makedirs('logs', exist_ok=True)
    os.makedirs('.sessions', exist_ok=True)
    
    # Log LLM info
    logger.info("LLM help chat configured")
    
    # Log available flows
    flows = questionnaire_manager.list_flows()
    logger.info(f"Loaded {len(flows)} questionnaire flow(s)")
    
    yield
    
    # Shutdown
    logger.info("Shutting down SHIELD Questionnaire Application")
    db.close()


# Initialize FastAPI app
app = FastAPI(
    title="SHIELD Questionnaire System",
    description="Pancreatic Cancer Risk Assessment with Llama 3.1 NLU and Help Chat",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup templates
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Mount static files at /static (proxy will strip /cancer-risk-assessment)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# Middleware for request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests and responses"""
    start_time = time.time()
    
    client_host = request.client.host if request.client else "unknown"
    request_logger.log_request(request.method, str(request.url.path), client_host)
    
    try:
        response = await call_next(request)
        duration = time.time() - start_time
        request_logger.log_response(request.method, str(request.url.path), response.status_code, duration)
        return response
    except Exception as e:
        request_logger.log_error(request.method, str(request.url.path), e)
        raise


# Helper functions
def get_or_create_session_id(request: Request) -> str:
    """Get or create a session ID from cookies"""
    session_id = request.cookies.get('session_id')
    if not session_id:
        session_id = str(uuid.uuid4())
    return session_id


def get_state_machine(session_id: str) -> Optional[StateMachine]:
    """Get the state machine for a session"""
    return session_store.get(session_id)


async def _start_questionnaire(request: Request, flow_id: str, language: Optional[str] = None) -> HTMLResponse:
    """Start a questionnaire"""
    try:
        sm = questionnaire_manager.create_state_machine(flow_id, language=language)
        session_id = get_or_create_session_id(request)
        session_store.set(session_id, sm)
        
        logger.info(f"Started questionnaire {flow_id} for session {session_id}")
        
        response = templates.TemplateResponse(
            "questionnaire.html",
            {"request": request, "flow_info": sm.get_flow_info(), "flow_id": flow_id}
        )
        response.set_cookie(key="session_id", value=session_id, httponly=True)
        return response
        
    except ValueError as e:
        logger.error(f"Error starting questionnaire: {e}")
        return templates.TemplateResponse(
            "error.html",
            {"request": request, "error": str(e)},
            status_code=404
        )


# Routes
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Home page"""
    flows = questionnaire_manager.list_flows()
    return templates.TemplateResponse("index.html", {"request": request, "flows": flows})


@app.get("/start/{flow_id}", response_class=HTMLResponse)
async def start_questionnaire(request: Request, flow_id: str, language: Optional[str] = None):
    """Start a questionnaire"""
    return await _start_questionnaire(request, flow_id, language)


@app.get("/start/{language}/{flow_id}", response_class=HTMLResponse)
async def start_questionnaire_with_language(request: Request, language: str, flow_id: str):
    """Start a questionnaire with language in path"""
    return await _start_questionnaire(request, flow_id, language)


@app.get("/api/current_state", response_model=StateResponse)
async def get_current_state_api(request: Request, session_id: Optional[str] = Cookie(None)):
    """Get current state"""
    if not session_id:
        session_id = get_or_create_session_id(request)
    
    sm = get_state_machine(session_id)
    if not sm:
        raise HTTPException(status_code=404, detail="No active questionnaire")
    
    try:
        state = sm.get_current_state()
        progress = sm.get_progress()
        return StateResponse(state=state, progress=progress)
    except Exception as e:
        logger.error(f"Error getting current state: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/submit_response", response_model=SubmitResponseResponse)
async def submit_response(request: Request, data: SubmitResponseRequest, session_id: Optional[str] = Cookie(None)):
    """Submit a response"""
    if not session_id:
        session_id = get_or_create_session_id(request)
    
    sm = get_state_machine(session_id)
    if not sm:
        raise HTTPException(status_code=404, detail="No active questionnaire")
    
    logger.info(f"[API] submit_response called with value: {data.value}")
    logger.info(f"[API] State machine current_state before record_response: {sm.current_state}")
    logger.info(f"[API] State machine history: {sm.history}")
    
    try:
        value = data.value
        next_state = sm.record_response(value)
        session_store.set(session_id, sm)
        
        # Save to database
        flow_info = sm.get_flow_info()
        db.save_response(
            session_id=session_id,
            flow_id=flow_info.get('name', 'unknown'),
            flow_name=flow_info.get('name', 'Unknown'),
            language=flow_info.get('language', 'en'),
            responses=sm.get_responses(),
            is_complete=sm.is_complete()
        )
        
        state = sm.get_current_state()
        progress = sm.get_progress()
        
        logger.info(f"Recorded response for session {session_id}, moved to state {next_state}")
        
        return SubmitResponseResponse(
            success=True,
            next_state=next_state,
            state=state,
            progress=progress
        )
        
    except ValueError as e:
        logger.error(f"Error submitting response: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/help", response_model=HelpResponse)
async def get_help(request: Request, data: HelpRequest, session_id: Optional[str] = Cookie(None)):
    """Get help with current question"""
    if not session_id:
        session_id = get_or_create_session_id(request)
    
    sm = get_state_machine(session_id)
    if not sm:
        raise HTTPException(status_code=404, detail="No active questionnaire")
    
    try:
        current_state = sm.get_current_state()
        current_question = current_state.get('question') or current_state.get('message', '')
        
        response = llm_client.answer_question(
            user_question=data.question,
            current_question=current_question
        )
        
        return HelpResponse(success=True, message=response)
        
    except Exception as e:
        logger.error(f"Error getting help: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/go_back", response_model=GoBackResponse)
async def go_back(request: Request, session_id: Optional[str] = Cookie(None)):
    """Go back to previous question"""
    if not session_id:
        session_id = get_or_create_session_id(request)
    
    sm = get_state_machine(session_id)
    if not sm:
        raise HTTPException(status_code=404, detail="No active questionnaire")
    
    logger.info(f"[API] go_back called. State machine current_state before: {sm.current_state}")
    logger.info(f"[API] State machine history before: {sm.history}")
    
    try:
        prev_state = sm.go_back()
        
        logger.info(f"[API] After go_back. State machine current_state: {sm.current_state}")
        logger.info(f"[API] After go_back. State machine history: {sm.history}")
        
        # Save the updated state machine to session store
        session_store.set(session_id, sm)
        
        if prev_state is None:
            return GoBackResponse(success=False, message="Already at the beginning")
        
        state = sm.get_current_state()
        progress = sm.get_progress()
        
        return GoBackResponse(success=True, state=state, progress=progress)
        
    except Exception as e:
        logger.error(f"Error going back: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/get_results", response_model=ResultsResponse)
async def get_results(request: Request):
    """Get final results"""
    session_id = get_or_create_session_id(request)
    sm = get_state_machine(session_id)
    
    if not sm:
        raise HTTPException(status_code=404, detail="No active questionnaire")
    
    if not sm.is_complete():
        raise HTTPException(status_code=400, detail="Questionnaire not complete")
    
    responses = sm.get_responses()
    flow_info = sm.get_flow_info()
    
    return ResultsResponse(
        flow_info=flow_info,
        responses=responses,
        responses_json=sm.get_responses_json(),
        responses_json_values=sm.get_responses_values_json()
    )


@app.get("/results", response_class=HTMLResponse)
async def show_results(request: Request):
    """Show results page"""
    session_id = get_or_create_session_id(request)
    sm = get_state_machine(session_id)
    
    if not sm:
        return templates.TemplateResponse(
            "error.html",
            {"request": request, "error": "No active questionnaire"},
            status_code=404
        )
    
    if not sm.is_complete():
        return templates.TemplateResponse(
            "error.html",
            {"request": request, "error": "Questionnaire not complete"},
            status_code=400
        )
    
    responses = sm.get_responses()
    flow_info = sm.get_flow_info()
    
    return templates.TemplateResponse(
        "results.html",
        {
            "request": request,
            "flow_info": flow_info,
            "responses": responses,
            "responses_json": sm.get_responses_json(),
            "responses_json_values": sm.get_responses_values_json()
        }
    )


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        llama_available=True,
        available_flows=len(questionnaire_manager.list_flows()),
        database_stats=db.get_statistics()
    )


# Run with uvicorn
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        "app:app",
        host='0.0.0.0',
        port=8006,
        reload=True,
        log_config=None
    )
