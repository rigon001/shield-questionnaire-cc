# SHIELD Questionnaire - Recent Changes

## Date: February 26, 2026

## Summary of Changes

### 1. Simplified LLM Client (Renamed and Refactored)

**Old:** `llama_client.py` (282 lines, complex with NLU parsing)
**New:** `llm_client.py` (101 lines, simple help chat only)

**Changes:**
- ✅ Renamed from `llama_client.py` to `llm_client.py`
- ✅ Removed complex natural language parsing functionality
- ✅ Removed `parse_user_input()` method
- ✅ Removed `handle_clarification()` method
- ✅ Simplified to single method: `answer_question()`
- ✅ Added **guardrails** to LLM prompt to restrict answers to pancreatic cancer topics only

**New LLM Guardrails:**
The system prompt now includes:
- Only answer questions about pancreatic cancer risk assessment
- Only discuss risk factors, family history, genetics, and medical conditions
- Politely redirect off-topic questions
- Provide short answers (2-3 sentences max)
- Do not provide medical advice or diagnoses
- Answer in English only

### 2. Updated Backend (app.py)

**Removed:**
- ❌ `/api/parse_natural_input` endpoint (no longer needed)
- ❌ `ParseNaturalInputRequest` model
- ❌ `ParseNaturalInputResponse` model
- ❌ Complex LLM health check on startup

**Updated:**
- ✅ Import changed from `llama_client` to `llm_client`
- ✅ Variable renamed from `llama_client` to `llm_client`
- ✅ Simplified `/api/help` endpoint to use new `answer_question()` method
- ✅ Health check simplified (removed vLLM availability check)

### 3. Updated Frontend Templates

**File:** `templates/questionnaire.html`

**Removed:**
- ❌ Natural language input section (the text box where users typed answers)
- ❌ "Type Your Answer Naturally" feature

**Kept:**
- ✅ Help chat widget (floating button and panel)
- ✅ All button-based question answering
- ✅ Numeric input for number questions
- ✅ Multi-select checkboxes

### 4. Updated JavaScript (questionnaire.js)

**Removed:**
- ❌ `submitNaturalInput()` function
- ❌ Natural input display logic
- ❌ Enter key handler for natural input field

**Kept:**
- ✅ All help chat functionality (`sendHelpMessage()`, `toggleHelpChat()`, etc.)
- ✅ All button-based interaction code
- ✅ Progress tracking
- ✅ State management

### 5. Updated CSS (questionnaire.css)

**Removed:**
- ❌ `.natural-input-container` styles
- ❌ `.input-group` styles for natural input

**Kept:**
- ✅ All help chat widget styles
- ✅ All button and option styles
- ✅ Progress bar styles
- ✅ All responsive design

### 6. Updated Documentation (README.md)

**Updated sections:**
- ✅ Fixed file references (`llama_client.py` → `llm_client.py`)
- ✅ Removed natural language input from features
- ✅ Added section on LLM guardrails
- ✅ Updated API endpoint documentation
- ✅ Added "Removed Features" section
- ✅ Updated testing commands
- ✅ Updated troubleshooting section

---

## What Users Will Experience Now

### ✅ What Still Works:
1. **Help Chat** - Users can click "Need Help?" and ask questions about the questionnaire
   - LLM will ONLY answer questions about pancreatic cancer risk topics
   - Off-topic questions will be politely redirected
   - Short, concise answers (2-3 sentences)

2. **Button-Based Answers** - All questions are answered by clicking option buttons

3. **Numeric Input** - Number questions still use text input fields

4. **Multi-Select** - Checkbox-based multi-select questions work as before

5. **Progress Tracking** - Progress bar and question counter

6. **Go Back** - Navigate to previous questions

7. **Session Management** - Responses saved across page refreshes

8. **Results Export** - JSON export of responses

### ❌ What Was Removed:
1. **Natural Language Input** - Users can no longer type free-form answers like "yes, my mother had it"
   - Reason: Not needed for this questionnaire; buttons are clearer for risk assessment

2. **Complex NLU Parsing** - Backend no longer parses natural language to match options
   - Reason: Simplified; only help chat is needed

---

## Technical Impact

### Files Changed:
1. `llm_client.py` - **Created** (new simplified version)
2. `llama_client.py` - **Deleted**
3. `app.py` - **Modified** (imports, endpoints, variable names)
4. `templates/questionnaire.html` - **Modified** (removed natural input section)
5. `static/js/questionnaire.js` - **Modified** (removed natural input functions)
6. `static/css/questionnaire.css` - **Modified** (removed natural input styles)
7. `README.md` - **Modified** (updated documentation)

### Files Unchanged:
- ✅ `state_machine.py`
- ✅ `session_store.py`
- ✅ `db.py`
- ✅ `logging_config.py`
- ✅ `requirements.txt`
- ✅ All flow YAML files
- ✅ All other templates
- ✅ All other CSS files

---

## Testing Checklist

Before deployment, verify:

- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Start application: `uvicorn app:app --host 0.0.0.0 --port 8005`
- [ ] Access home page: `http://localhost:8005`
- [ ] Start questionnaire
- [ ] Answer questions using button clicks
- [ ] Test help chat with pancreatic cancer questions
- [ ] Test help chat with off-topic questions (should redirect)
- [ ] Test numeric input questions
- [ ] Test multi-select questions
- [ ] Test "Go Back" button
- [ ] Complete questionnaire and view results
- [ ] Export results as JSON

---

## Next Steps

1. **Install dependencies:**
   ```bash
   cd /home/ai4hope/shield/questionnaire
   pip install -r requirements.txt
   ```

2. **Test the application:**
   ```bash
   uvicorn app:app --host 0.0.0.0 --port 8005 --reload
   ```

3. **Verify vLLM is running:**
   ```bash
   curl http://164.8.66.93:8001/health
   ```

4. **Test help chat:**
   - Ask: "What is pancreatic cancer?" ✅ Should answer
   - Ask: "What's the weather today?" ❌ Should redirect

---

## Summary

The questionnaire is now **simpler and more focused**:
- ✅ Help chat with guardrails (pancreatic cancer topics only)
- ✅ Clear button-based interface
- ❌ No complex natural language parsing needed

This makes the application:
- **Easier to maintain** - Less complex LLM logic
- **More reliable** - Fewer points of failure
- **More focused** - LLM only does what it should (help with understanding questions)
- **Better user experience** - Clear options, no ambiguity in answering
