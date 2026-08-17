// App Configuration
const REVIEW_ID = "demo-review-123"; // In a real app, this would be parsed from URL
const WS_URL = `ws://localhost:8000/ws/${REVIEW_ID}`;

// DOM Elements
const terminalLog = document.getElementById('terminalLog');
const pipelineStepsContainer = document.getElementById('pipelineSteps');
const approvalSection = document.getElementById('approvalSection');
const approvalMessage = document.getElementById('approvalMessage');

// Pipeline Stage Definition
const stages = [
    { id: 'sync', label: 'Sync Repo', icon: 'git-branch' },
    { id: 'embed', label: 'Embeddings', icon: 'database' },
    { id: 'plan', label: 'Planning', icon: 'git-commit' },
    { id: 'review', label: 'AI Review', icon: 'bot' },
    { id: 'fix', label: 'Gen Fix', icon: 'wrench' },
    { id: 'test', label: 'Sandbox', icon: 'shield-check' },
    { id: 'pr', label: 'Create PR', icon: 'git-pull-request' }
];

let currentCheckpoint = null;

// Initialize Pipeline UI
function initPipeline() {
    pipelineStepsContainer.innerHTML = '';
    stages.forEach((stage, index) => {
        const step = document.createElement('div');
        step.className = `step`;
        step.id = `step-${stage.id}`;
        
        step.innerHTML = `
            <div class="step-icon"><i data-lucide="${stage.icon}"></i></div>
            <span class="step-label">${stage.label}</span>
        `;
        pipelineStepsContainer.appendChild(step);
    });
    // Re-render icons for dynamically added elements
    if(window.lucide) { lucide.createIcons(); }
}

// Update Pipeline Step Status
function updateStep(stageId, status) {
    const step = document.getElementById(`step-${stageId}`);
    if (step) {
        step.className = `step ${status}`;
    }
}

// Append Log to Terminal
function appendLog(message, type = 'info') {
    const time = new Date().toLocaleTimeString();
    const entry = document.createElement('div');
    entry.className = 'log-entry';
    
    let colorClass = 'log-info';
    if (type === 'success') colorClass = 'log-success';
    if (type === 'warn') colorClass = 'log-warn';
    if (type === 'error') colorClass = 'log-error';

    entry.innerHTML = `<span class="log-time">[${time}]</span> <span class="${colorClass}">${message}</span>`;
    terminalLog.appendChild(entry);
    terminalLog.scrollTop = terminalLog.scrollHeight;
}

// Map Backend Events to UI Updates
function handleWebSocketMessage(data) {
    const { type, message, data: payload } = data;
    
    appendLog(message);

    switch(type) {
        case 'repository_synced':
            updateStep('sync', 'completed');
            updateStep('embed', 'active');
            break;
        case 'embeddings_complete':
            updateStep('embed', 'completed');
            updateStep('plan', 'active');
            break;
        case 'planner_complete':
            updateStep('plan', 'completed');
            updateStep('review', 'active');
            break;
        case 'review_complete':
            updateStep('review', 'completed');
            break;
        case 'fix_generated':
            updateStep('fix', 'completed');
            break;
        case 'tests_passed':
            updateStep('test', 'completed');
            break;
        case 'pull_request_created':
            updateStep('pr', 'completed');
            break;
            
        case 'waiting_for_approval':
            showApproval(message, payload);
            break;
        case 'approval_received':
            hideApproval();
            if(payload?.next_action === 'generate_fix') updateStep('fix', 'active');
            if(payload?.next_action === 'run_tests') updateStep('test', 'active');
            if(payload?.next_action === 'create_pr') updateStep('pr', 'active');
            break;
    }
}

// Show Approval Modal/Section
function showApproval(msg, payload) {
    approvalMessage.textContent = msg;
    approvalSection.style.display = 'block';
    
    // Determine which checkpoint we are at based on UI state (Simplified logic)
    if (!document.getElementById('step-fix').classList.contains('completed')) {
        currentCheckpoint = 'approval_1_generate_fix';
    } else if (!document.getElementById('step-test').classList.contains('completed')) {
        currentCheckpoint = 'approval_2_run_tests';
    } else {
        currentCheckpoint = 'approval_3_create_pr';
    }
}

function hideApproval() {
    approvalSection.style.display = 'none';
}

// Submit Approval Decision to REST API
async function submitApproval(decision) {
    try {
        const response = await fetch('http://localhost:8000/approval', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                review_id: REVIEW_ID,
                checkpoint: currentCheckpoint,
                decision: decision,
                approved_by: "Admin User",
                comment: `Manual ${decision} via Dashboard`
            })
        });
        
        if (response.ok) {
            appendLog(`Approval submitted: ${decision}`, 'success');
            hideApproval();
        } else {
            appendLog(`Approval submission failed`, 'error');
        }
    } catch (err) {
        appendLog(`Network error submitting approval`, 'error');
    }
}

// Initialize WebSocket Connection
function connectWebSocket() {
    appendLog('Connecting to review pipeline...', 'warn');
    
    const ws = new WebSocket(WS_URL);
    
    ws.onopen = () => {
        appendLog('Connected to pipeline stream.', 'success');
        updateStep('sync', 'active'); // Assuming pipeline starts immediately for demo
    };
    
    ws.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            handleWebSocketMessage(data);
        } catch(e) {
            console.error("Failed to parse WS message", e);
        }
    };
    
    ws.onclose = () => {
        appendLog('Disconnected from stream. Reconnecting in 5s...', 'warn');
        setTimeout(connectWebSocket, 5000);
    };
}

// Run on load
document.addEventListener('DOMContentLoaded', () => {
    initPipeline();
    // Simulate connection for demo purposes if backend isn't up
    // connectWebSocket(); 
});
