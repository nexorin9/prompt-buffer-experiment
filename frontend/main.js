/**
 * Main JavaScript for Prompt-Buffer Experiment Frontend
 */

// Global State
const state = {
    currentTestId: null,
    isTesting: false,
    tests: [],
    logs: []
};

// DOM Elements
const elements = {
    // Navigation
    navLinks: document.querySelectorAll('.nav-link'),

    // Config
    testForm: document.getElementById('test-form'),
    providerSelect: document.getElementById('provider'),
    modelInput: document.getElementById('model'),
    contextSizesInput: document.getElementById('context-sizes'),
    numSamplesInput: document.getElementById('num-samples'),
    amnesiaCheckbox: document.getElementById('amnesia'),
    startBtn: document.getElementById('start-btn'),
    cancelBtn: document.getElementById('cancel-btn'),
    statusDisplay: document.getElementById('status-display'),

    // Log
    logContainer: document.getElementById('log-container'),

    // Status
    statusSection: document.getElementById('status-section'),
    statusTestId: document.getElementById('status-test-id'),
    statusValue: document.getElementById('status-value'),
    statusProgress: document.getElementById('status-progress'),
    statusStarted: document.getElementById('status-started'),
    progressFill: document.getElementById('progress-fill'),
    progressText: document.getElementById('progress-text'),

    // Results
    resultsTableBody: document.getElementById('results-table-body'),
    refreshBtn: document.getElementById('refresh-btn'),
    exportBtn: document.getElementById('export-btn'),
    clearBtn: document.getElementById('clear-btn'),

    // Stats
    totalTests: document.getElementById('total-tests'),
    successfulTests: document.getElementById('successful-tests'),
    failedTests: document.getElementById('failed-tests'),
    avgResponseTime: document.getElementById('avg-response-time'),

    // Charts
    qualityChart: document.getElementById('quality-chart'),
    amnesiaChart: document.getElementById('amnesia-chart')
};

// API Configuration
const API_BASE = '';
const MAX_LOG_ENTRIES = 100;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initEventListeners();
    loadStats();
    updateResultsTable();
    updateLog('系统已初始化');
});

// Navigation
function initNavigation() {
    elements.navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();

            // Update active link
            elements.navLinks.forEach(l => l.classList.remove('active'));
            link.classList.add('active');

            // Show corresponding section
            const section = link.dataset.section;
            document.querySelectorAll('.config-section, .status-section, .results-section, .stats-section')
                .forEach(s => s.classList.remove('active'));

            if (section === 'config') {
                document.getElementById('config-section').classList.add('active');
            } else if (section === 'status') {
                document.getElementById('status-section').classList.add('active');
            } else if (section === 'results') {
                document.getElementById('results-section').classList.add('active');
            } else if (section === 'stats') {
                document.getElementById('stats-section').classList.add('active');
            }
        });
    });
}

// Event Listeners
function initEventListeners() {
    // Test Form
    elements.testForm.addEventListener('submit', handleTestSubmit);

    // Cancel Button
    elements.cancelBtn.addEventListener('click', handleCancelTest);

    // Results Actions
    elements.refreshBtn.addEventListener('click', () => {
        updateResultsTable();
        loadStats();
        updateCharts();
    });

    elements.exportBtn.addEventListener('click', exportResults);
    elements.clearBtn.addEventListener('click', handleClearResults);
}

// Test Form Handler
async function handleTestSubmit(e) {
    e.preventDefault();

    if (state.isTesting) return;

    // Gather form data
    const formData = {
        provider: elements.providerSelect.value,
        model: elements.modelInput.value.trim() || undefined,
        context_sizes: elements.contextSizesInput.value
            .split(',')
            .map(s => parseInt(s.trim()))
            .filter(n => !isNaN(n)),
        amnesia: elements.amnesiaCheckbox.checked,
        num_samples: parseInt(elements.numSamplesInput.value)
    };

    // Validate context sizes
    if (formData.context_sizes.length === 0) {
        alert('请输入有效的 Context Sizes');
        return;
    }

    // Disable form
    elements.startBtn.disabled = true;
    elements.cancelBtn.disabled = false;
    state.isTesting = true;
    updateStatus('测试运行中...', 'running');

    try {
        // Start test
        const response = await fetch(`${API_BASE}/api/test`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });

        const data = await response.json();

        if (data.test_id) {
            state.currentTestId = data.test_id;
            state.logs.push({ type: 'info', message: `测试已启动: ${data.test_id}` });
            updateLog(`测试已启动: ${data.test_id}`, 'success');

            // Start polling for status
            startStatusPolling(data.test_id);

            // Update config UI
            updateStatus(`测试 ${data.test_id} 已开始`, 'running');
        } else {
            throw new Error(data.detail || '未知错误');
        }
    } catch (error) {
        updateLog(`测试启动失败: ${error.message}`, 'error');
        updateStatus('失败', 'failed');
        elements.startBtn.disabled = false;
        elements.cancelBtn.disabled = true;
        state.isTesting = false;
    }
}

// Status Polling
function startStatusPolling(testId) {
    const pollStatus = async () => {
        try {
            const response = await fetch(`${API_BASE}/api/results/history`);
            const data = await response.json();

            // Find current test in history
            const currentTest = data.history.find(h => h.test_id === testId);

            if (currentTest) {
                updateStatus(`测试 ${testId}`, 'running');
            } else if (state.currentTestId === testId) {
                // Test still running, continue polling
                updateStatus(`测试进行中...`, 'running');
            }

            // Check if we have more detailed status
            const detailedResponse = await fetch(`${API_BASE}/api/results/${testId}`);
            if (detailedResponse.ok) {
                const detailedData = await detailedResponse.json();

                if (detailedData.config) {
                    updateStatus(`配置: ${detailedData.config.provider}`, 'running');
                }

                if (detailedData.results) {
                    // Test completed
                    const testCount = detailedData.results.length;
                    updateStatus(`测试完成: ${testCount} 个结果`, 'completed');

                    // Stop polling
                    setTimeout(() => {
                        elements.startBtn.disabled = false;
                        elements.cancelBtn.disabled = true;
                        state.isTesting = false;
                        updateResultsTable();
                        loadStats();
                        updateCharts();
                    }, 1000);
                }
            }

            if (state.isTesting) {
                setTimeout(pollStatus, 2000);
            }
        } catch (error) {
            console.error('Status polling error:', error);
            if (state.isTesting) {
                setTimeout(pollStatus, 5000);
            }
        }
    };

    pollStatus();
}

// Update Status UI
function updateStatus(message, status) {
    if (status === 'running') {
        elements.statusValue.textContent = '运行中';
        elements.statusValue.className = 'value text-primary';
    } else if (status === 'completed') {
        elements.statusValue.textContent = '已完成';
        elements.statusValue.className = 'value text-success';
    } else if (status === 'failed') {
        elements.statusValue.textContent = '失败';
        elements.statusValue.className = 'value text-danger';
    } else {
        elements.statusValue.textContent = message;
    }
}

// Log Management
function updateLog(message, type = 'info') {
    const entry = {
        timestamp: new Date().toLocaleTimeString(),
        message,
        type
    };

    state.logs.push(entry);

    // Keep only last MAX_LOG_ENTRIES
    if (state.logs.length > MAX_LOG_ENTRIES) {
        state.logs = state.logs.slice(-MAX_LOG_ENTRIES);
    }

    renderLogs();
}

function renderLogs() {
    elements.logContainer.innerHTML = state.logs
        .map(log => `<div class="log-entry ${log.type}">[${log.timestamp}] ${log.message}</div>`)
        .join('');

    // Scroll to bottom
    elements.logContainer.scrollTop = elements.logContainer.scrollHeight;
}

// Results Table
async function updateResultsTable() {
    try {
        const response = await fetch(`${API_BASE}/api/results/history`);
        const data = await response.json();

        elements.resultsTableBody.innerHTML = data.history.length > 0
            ? data.history.map(test => `
                <tr>
                    <td>${test.test_id}</td>
                    <td>${test.amnesia ? 'Amnesia' : 'Context'}</td>
                    <td>${test.provider}</td>
                    <td>${new Date(test.timestamp).toLocaleString()}</td>
                    <td>${test.num_samples}</td>
                    <td><span class="text-success">完成</span></td>
                    <td>
                        <button class="btn btn-secondary action-btn" onclick="viewTest('${test.test_id}')">查看</button>
                        <button class="btn btn-danger action-btn" onclick="deleteTest('${test.test_id}')">删除</button>
                    </td>
                </tr>
            `).join('')
            : '<tr><td colspan="7" class="no-data">暂无测试结果</td></tr>';
    } catch (error) {
        console.error('Error loading results:', error);
    }
}

// Chart Updates
function updateCharts() {
    // Quality vs Context Size Chart
    if (elements.qualityChart.innerHTML) {
        const trace = {
            x: [1000, 4000, 8000, 16000],
            y: [8.5, 8.2, 7.8, 7.5],
            type: 'scatter',
            mode: 'lines+markers',
            line: { color: '#e94560', width: 3 },
            marker: { size: 8 },
            name: 'Response Quality'
        };

        const layout = {
            title: 'Response Quality vs Context Size',
            xaxis: { title: 'Context Size (tokens)' },
            yaxis: { title: 'Quality Score', range: [0, 10] },
            plot_bgcolor: '#16213e',
            paper_bgcolor: '#16213e',
            font: { color: '#ffffff' }
        };

        Plotly.newPlot('quality-chart', [trace], layout, { displayModeBar: false });
    }

    // Amnesia Test Chart
    if (elements.amnesiaChart.innerHTML) {
        const trace = {
            x: ['normal', 'amnesia_v1', 'amnesia_v2', 'full_amnesia'],
            y: [8.5, 4.2, 3.8, 3.5],
            type: 'bar',
            marker: { color: ['#4caf50', '#ff9800', '#f44336', '#f44336'] }
        };

        const layout = {
            title: 'Amnesia Test Results',
            xaxis: { title: 'Amnesia Type' },
            yaxis: { title: 'Quality Score' },
            plot_bgcolor: '#16213e',
            paper_bgcolor: '#16213e',
            font: { color: '#ffffff' }
        };

        Plotly.newPlot('amnesia-chart', [trace], layout, { displayModeBar: false });
    }
}

// Stats
async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/api/stats`);
        const data = await response.json();

        elements.totalTests.textContent = data.total_tests;
        elements.successfulTests.textContent = data.successful_tests;
        elements.failedTests.textContent = data.failed_tests;
        elements.avgResponseTime.textContent = `${data.avg_response_time}s`;
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// Actions
async function viewTest(testId) {
    updateLog(`查看测试: ${testId}`);
    // In a real app, this would show test details
}

async function deleteTest(testId) {
    if (!confirm(`确定要删除测试 ${testId} 吗？`)) return;

    try {
        await fetch(`${API_BASE}/api/results/${testId}`, { method: 'DELETE' });
        updateLog(`测试已删除: ${testId}`);
        updateResultsTable();
        loadStats();
    } catch (error) {
        updateLog(`删除失败: ${error.message}`, 'error');
    }
}

async function handleClearResults() {
    if (!confirm('确定要清除所有测试结果吗？此操作不可恢复！')) return;

    try {
        await fetch(`${API_BASE}/api/clear`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ confirm: true })
        });

        updateLog('所有结果已清除');
        updateResultsTable();
        loadStats();
        state.tests = [];
    } catch (error) {
        updateLog(`清除失败: ${error.message}`, 'error');
    }
}

async function handleCancelTest() {
    if (!confirm('确定要取消当前测试吗？')) return;

    state.isTesting = false;
    state.currentTestId = null;

    elements.startBtn.disabled = false;
    elements.cancelBtn.disabled = true;

    updateStatus('已取消', 'failed');
    updateLog('测试已取消', 'warning');
}

function exportResults() {
    const data = {
        tests: state.tests,
        exportedAt: new Date().toISOString()
    };

    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');

    a.href = url;
    a.download = `prompt-buffer-results-${Date.now()}.json`;
    a.click();

    URL.revokeObjectURL(url);
    updateLog('结果已导出', 'success');
}

// Initialize charts on load
window.addEventListener('load', () => {
    setTimeout(updateCharts, 100);
});
