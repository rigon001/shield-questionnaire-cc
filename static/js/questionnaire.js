// Questionnaire JavaScript with Help Chat Support

const BASE = '/cancer-risk-assessment';

let currentState = null;
let currentProgress = null;
let selectedMultiselect = [];

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    loadCurrentState();
});

// Load current state from API
async function loadCurrentState() {
    try {
        const response = await fetch(BASE + '/api/current_state');
        const data = await response.json();
        
        currentState = data.state;
        currentProgress = data.progress;
        
        updateProgress();
        renderQuestion();
    } catch (error) {
        console.error('Error loading state:', error);
        showMessage('Error loading questionnaire. Please refresh the page.', 'danger');
    }
}

// Update progress bar and text
function updateProgress() {
    if (!currentProgress) return;
    
    document.getElementById('progress-text').textContent = currentProgress.percentage + '%';
    document.getElementById('progress-fill').style.width = currentProgress.percentage + '%';
    document.getElementById('question-number').textContent = currentProgress.answered + 1;
    
    // Enable/disable back button
    document.getElementById('back-btn').disabled = !currentProgress.can_go_back;
}

// Render current question
function renderQuestion() {
    const container = document.getElementById('question-container');
    container.innerHTML = '';
    
    if (!currentState) return;
    
    const stateType = currentState.type;
    
    if (stateType === 'info') {
        renderInfoState();
    } else if (stateType === 'question') {
        renderQuestionState();
    } else if (stateType === 'number') {
        renderNumberState();
    } else if (stateType === 'multiselect') {
        renderMultiselectState();
    } else if (stateType === 'end') {
        renderEndState();
    }
}

// Render info state
function renderInfoState() {
    const container = document.getElementById('question-container');
    container.innerHTML = `
        <div class="info-message">
            ${currentState.message}
        </div>
        <button class="btn btn-primary" onclick="submitResponse(null)" style="margin-top: 20px;">Continue</button>
    `;
}

// Render question state
function renderQuestionState() {
    const container = document.getElementById('question-container');
    
    let html = `<div class="question-text">${currentState.question}</div>`;
    
    if (currentState.help) {
        html += `<div class="question-help">💡 ${currentState.help}</div>`;
    }
    
    // Check if this is a free text question (no options) or a multiple choice question
    if (!currentState.options || currentState.options.length === 0) {
        // Free text question
        html += `
            <div class="number-input-container">
                <input type="text" 
                       class="number-input" 
                       id="text-input"
                       placeholder="Enter your answer"
                       onkeypress="handleTextKeyPress(event)">
            </div>
            <button class="btn btn-primary" onclick="submitTextInput()">Submit</button>
        `;
    } else {
        // Multiple choice question
        html += '<div class="options-container">';
        
        currentState.options.forEach((option, index) => {
            html += `
                <button class="option-btn" onclick="submitResponse(${JSON.stringify(option.value).replace(/"/g, '&quot;')})">
                    ${option.text}
                </button>
            `;
        });
        
        html += '</div>';
    }
    
    container.innerHTML = html;
    
    // Focus the input if it's a free text question
    if (!currentState.options || currentState.options.length === 0) {
        setTimeout(() => {
            document.getElementById('text-input').focus();
        }, 100);
    }
}

// Render number input state
function renderNumberState() {
    const container = document.getElementById('question-container');
    
    let html = `<div class="question-text">${currentState.question}</div>`;
    
    if (currentState.help) {
        html += `<div class="question-help">💡 ${currentState.help}</div>`;
    }
    
    const min = currentState.min !== undefined ? currentState.min : 0;
    const max = currentState.max !== undefined ? currentState.max : 9999;
    
    html += `
        <div class="number-input-container">
            <input type="number" 
                   class="number-input" 
                   id="number-input"
                   min="${min}" 
                   max="${max}" 
                   placeholder="Enter a number"
                   onkeypress="handleNumberKeyPress(event)">
        </div>
        <button class="btn btn-primary" onclick="submitNumberInput()">Submit</button>
    `;
    
    container.innerHTML = html;
    
    // Focus the input
    setTimeout(() => {
        document.getElementById('number-input').focus();
    }, 100);
}

// Render multiselect state
function renderMultiselectState() {
    const container = document.getElementById('question-container');
    selectedMultiselect = [];
    
    let html = `<div class="question-text">${currentState.question}</div>`;
    
    if (currentState.help) {
        html += `<div class="question-help">💡 ${currentState.help}</div>`;
    }
    
    html += '<div class="multiselect-container">';
    
    currentState.options.forEach((option, index) => {
        const id = `multi-${index}`;
        html += `
            <label class="multiselect-option" for="${id}">
                <input type="checkbox" 
                       id="${id}" 
                       value="${option.value}"
                       onchange="toggleMultiselect(this, ${JSON.stringify(option.value).replace(/"/g, '&quot;')})">
                <span>${option.text}</span>
            </label>
        `;
    });
    
    html += '</div>';
    html += '<button class="btn btn-primary" onclick="submitMultiselect()">Continue</button>';
    
    container.innerHTML = html;
}

// Render end state
function renderEndState() {
    const container = document.getElementById('question-container');
    container.innerHTML = `
        <div class="end-message">
            ${currentState.message}
        </div>
        <div style="margin-top: 30px; display: flex; gap: 15px; justify-content: center;">
            <a href="${BASE}/results" class="btn btn-primary">View Results</a>
            <a href="${BASE}/" class="btn btn-secondary">Return Home</a>
        </div>
    `;
    
    // Hide controls
    document.querySelector('.controls').style.display = 'none';
}

// Submit response
async function submitResponse(value) {
    try {
        showLoading();
        
        const response = await fetch(BASE + '/api/submit_response', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ value: value })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to submit response');
        }
        
        const data = await response.json();
        
        if (data.success) {
            currentState = data.state;
            currentProgress = data.progress;
            
            updateProgress();
            renderQuestion();
            clearMessage();
            
        }
        
        hideLoading();
        
    } catch (error) {
        hideLoading();
        console.error('Error submitting response:', error);
        showMessage(error.message, 'danger');
    }
}

// Submit number input
function submitNumberInput() {
    const input = document.getElementById('number-input');
    const value = parseFloat(input.value);
    
    if (isNaN(value)) {
        showMessage('Please enter a valid number', 'warning');
        return;
    }
    
    const min = currentState.min !== undefined ? currentState.min : -Infinity;
    const max = currentState.max !== undefined ? currentState.max : Infinity;
    
    if (value < min || value > max) {
        showMessage(`Please enter a number between ${min} and ${max}`, 'warning');
        return;
    }
    
    submitResponse(value);
}

// Handle enter key in number input
function handleNumberKeyPress(event) {
    if (event.key === 'Enter') {
        submitNumberInput();
    }
}
// Handle Enter key for text input
function handleTextKeyPress(event) {
    if (event.key === 'Enter') {
        submitTextInput();
    }
}

// Submit text input
async function submitTextInput() {
    const input = document.getElementById('text-input');
    const value = input.value.trim();
    
    if (!value) {
        showMessage('Please enter an answer', 'warning');
        return;
    }
    
    await submitResponse(value);
}
// Toggle multiselect option
function toggleMultiselect(checkbox, value) {
    const label = checkbox.closest('.multiselect-option');
    
    if (checkbox.checked) {
        selectedMultiselect.push(value);
        label.classList.add('selected');
    } else {
        const index = selectedMultiselect.indexOf(value);
        if (index > -1) {
            selectedMultiselect.splice(index, 1);
        }
        label.classList.remove('selected');
    }
}

// Submit multiselect
function submitMultiselect() {
    if (selectedMultiselect.length === 0) {
        showMessage('Please select at least one option', 'warning');
        return;
    }
    
    submitResponse(selectedMultiselect);
}

// Go back to previous question
async function goBack() {
    try {
        showLoading();
        
        const response = await fetch(BASE + '/api/go_back', {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (data.success) {
            currentState = data.state;
            currentProgress = data.progress;
            
            updateProgress();
            renderQuestion();
            clearMessage();
        } else {
            showMessage(data.message || 'Cannot go back', 'info');
        }
        
        hideLoading();
        
    } catch (error) {
        hideLoading();
        console.error('Error going back:', error);
        showMessage('Error going back. Please try again.', 'danger');
    }
}

// Help chat functions
function toggleHelpChat() {
    const panel = document.getElementById('help-chat-panel');
    const isVisible = panel.style.display !== 'none';
    panel.style.display = isVisible ? 'none' : 'block';
}

async function sendHelpMessage() {
    const input = document.getElementById('help-chat-input');
    const question = input.value.trim();
    
    if (!question) return;
    
    // Add user message to chat
    addHelpMessage(question, 'user');
    input.value = '';
    
    try {
        const response = await fetch(BASE + '/api/help', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ question: question })
        });
        
        const data = await response.json();
        
        if (data.success) {
            addHelpMessage(data.message, 'system');
        } else {
            addHelpMessage('Sorry, I could not generate a response. Please try again.', 'system');
        }
        
    } catch (error) {
        console.error('Error getting help:', error);
        addHelpMessage('Sorry, there was an error. Please try again.', 'system');
    }
}

function askQuickHelp(question) {
    document.getElementById('help-chat-input').value = question;
    sendHelpMessage();
}

function addHelpMessage(text, type) {
    const messagesContainer = document.getElementById('help-chat-messages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `help-message help-${type}`;
    messageDiv.innerHTML = `<p>${text}</p>`;
    messagesContainer.appendChild(messageDiv);
    
    // Scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Handle enter key in help chat
document.addEventListener('DOMContentLoaded', function() {
    const helpInput = document.getElementById('help-chat-input');
    if (helpInput) {
        helpInput.addEventListener('keypress', function(event) {
            if (event.key === 'Enter') {
                sendHelpMessage();
            }
        });
    }
});

// Utility functions
function showMessage(text, type = 'info') {
    const messageDiv = document.getElementById('message');
    messageDiv.innerHTML = `<div class="alert alert-${type}">${text}</div>`;
    setTimeout(() => {
        clearMessage();
    }, 5000);
}

function clearMessage() {
    document.getElementById('message').innerHTML = '';
}

function showLoading() {
    const container = document.getElementById('question-container');
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'loading active';
    loadingDiv.innerHTML = '<div class="spinner"></div><p style="margin-top: 15px;">Loading...</p>';
    loadingDiv.id = 'loading-overlay';
    container.appendChild(loadingDiv);
}

function hideLoading() {
    const loading = document.getElementById('loading-overlay');
    if (loading) {
        loading.remove();
    }
}
