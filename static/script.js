// static/script.js - UPDATED & FIXED VERSION

// =============================================
// 🕐 REAL-TIME CLOCK & DATE FUNCTIONS
// =============================================

let clockInterval;

function initializeRealTimeClock() {
    updateLiveClock();
    // Update clock every second
    clockInterval = setInterval(updateLiveClock, 1000);
}

function updateLiveClock() {
    const now = new Date();
    
    // Format time (HH:MM:SS AM/PM)
    const time = now.toLocaleTimeString('en-US', { 
        hour12: true, 
        hour: '2-digit', 
        minute: '2-digit', 
        second: '2-digit' 
    });
    
    // Format date (Day, Month Date, Year)
    const date = now.toLocaleDateString('en-US', { 
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
    
    // Update DOM elements
    const liveClock = document.getElementById('live-clock');
    const liveDate = document.getElementById('live-date');
    const currentTimeDisplay = document.getElementById('current-time-display');
    
    if (liveClock) liveClock.textContent = `🕐 ${time}`;
    if (liveDate) liveDate.textContent = date;
    if (currentTimeDisplay) currentTimeDisplay.textContent = time;
}

// =============================================
// 📊 CHART INITIALIZATION & MANAGEMENT
// =============================================

let energyChart;

async function initializeCharts() {
    try {
        const response = await fetch('/api/insights');
        if (!response.ok) throw new Error('Failed to fetch insights');
        
        const data = await response.json();
        
        // Check if we have data for charts
        if (data.energy_stats && data.energy_stats.length > 0) {
            createEnergyDistributionChart(data.energy_stats);
        } else {
            // Show empty state for charts
            showEmptyChartState();
        }
        
        updateRealTimeStats(data.completion_stats);
        
    } catch (error) {
        console.log('No analytics data available for new user');
        // Don't show error - this is normal for new users
        showEmptyChartState();
    }
}

function createEnergyDistributionChart(energyStats) {
    const ctx = document.getElementById('energyChart');
    if (!ctx) return;

    // Destroy existing chart if it exists
    if (energyChart) {
        energyChart.destroy();
    }

    const labels = energyStats.map(item => `${item.emoji} ${item.energy_level}`);
    const data = energyStats.map(item => item.count);
    const backgroundColors = [
        'rgba(231, 76, 60, 0.8)',   // High energy - red
        'rgba(52, 152, 219, 0.8)',  // Medium energy - blue
        'rgba(46, 204, 113, 0.8)',  // Low energy - green
        'rgba(243, 156, 18, 0.8)',  // Quick tasks - orange
    ];

    energyChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: backgroundColors,
                borderWidth: 3,
                borderColor: 'white',
                hoverOffset: 15
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 20,
                        usePointStyle: true,
                        font: {
                            size: 12,
                            family: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif"
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.raw || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = Math.round((value / total) * 100);
                            return `${label}: ${value} tasks (${percentage}%)`;
                        }
                    }
                }
            },
            animation: {
                animateScale: true,
                animateRotate: true
            }
        }
    });
}

function showEmptyChartState() {
    const ctx = document.getElementById('energyChart');
    const emptyState = document.getElementById('chart-empty-state');
    
    if (!ctx) return;

    // Create a chart with zero data and a friendly message
    if (energyChart) {
        energyChart.destroy();
    }

    // Show empty state message
    if (emptyState) {
        emptyState.style.display = 'block';
    }

    // Create minimal chart
    energyChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['No tasks yet'],
            datasets: [{
                data: [1],
                backgroundColor: ['rgba(200, 200, 200, 0.3)'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    enabled: false
                }
            },
            animation: {
                animateScale: false,
                animateRotate: false
            },
            cutout: '60%'
        }
    });
}

function updateRealTimeStats(completionStats) {
    // Update any real-time stat displays if needed
    if (completionStats && completionStats.total > 0) {
        const completionRate = Math.round((completionStats.completed / completionStats.total) * 100);
        const completionElement = document.querySelector('.completion-rate');
        if (completionElement) {
            completionElement.textContent = `${completionRate}% Overall Completion`;
        }
    } else {
        const completionElement = document.querySelector('.completion-rate');
        if (completionElement) {
            completionElement.textContent = '0% Overall Completion';
        }
    }
}

// =============================================
// 🔔 DEADLINE ALERTS & NOTIFICATIONS
// =============================================

let alertCheckInterval;

function initializeDeadlineAlerts() {
    checkDeadlineAlerts();
    // Check for new alerts every 30 seconds
    alertCheckInterval = setInterval(checkDeadlineAlerts, 30000);
}

async function checkDeadlineAlerts() {
    try {
        const response = await fetch('/check_deadlines');
        if (!response.ok) throw new Error('Failed to fetch deadlines');
        
        const data = await response.json();
        updateAlertsDisplay(data.reminders);
        
        // Show browser notifications for urgent alerts
        if (data.reminders && data.reminders.length > 0) {
            showBrowserNotifications(data.reminders);
        }
        
    } catch (error) {
        console.error('Error checking deadlines:', error);
    }
}

function updateAlertsDisplay(reminders) {
    const alertsContainer = document.getElementById('alerts-container');
    if (!alertsContainer) return;

    if (reminders && reminders.length > 0) {
        alertsContainer.innerHTML = '';
        reminders.forEach(reminder => {
            const alertElement = createAlertElement(reminder);
            alertsContainer.appendChild(alertElement);
        });
        
        // Add pulsing animation to alert card
        const alertCard = document.getElementById('deadline-alerts');
        if (alertCard) {
            alertCard.classList.add('pulse-alert');
            setTimeout(() => alertCard.classList.remove('pulse-alert'), 2000);
        }
        
    } else {
        alertsContainer.innerHTML = `
            <div class="no-alerts">
                <span>🎉</span>
                <p>No urgent deadlines!</p>
                <small>You're all caught up</small>
            </div>
        `;
    }
}

function createAlertElement(reminder) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert-item ${reminder.urgency.toLowerCase()}`;
    
    const urgencyIcon = reminder.urgency === 'HIGH' ? '🚨' : '⚠️';
    const timeLeft = calculateTimeLeft(reminder.deadline);
    
    alertDiv.innerHTML = `
        <div class="alert-header">
            <span class="alert-urgency">${urgencyIcon} ${reminder.urgency}</span>
            <span class="alert-time">${timeLeft}</span>
        </div>
        <p class="alert-text">${reminder.task_text}</p>
        <div class="alert-footer">
            <small>Due: ${formatDateTime(reminder.deadline)}</small>
        </div>
    `;
    
    return alertDiv;
}

function calculateTimeLeft(deadlineString) {
    const deadline = new Date(deadlineString);
    const now = new Date();
    const diffMs = deadline - now;
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffMinutes = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60));
    
    if (diffHours > 0) {
        return `${diffHours}h ${diffMinutes}m left`;
    } else {
        return `${diffMinutes}m left`;
    }
}

function formatDateTime(dateTimeString) {
    const date = new Date(dateTimeString);
    return date.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function showBrowserNotifications(reminders) {
    if (!('Notification' in window)) return;
    
    if (Notification.permission === 'granted') {
        reminders.forEach(reminder => {
            if (reminder.urgency === 'HIGH') {
                new Notification('🔔 SelfSplit Deadline Alert', {
                    body: `"${reminder.task_text}" is due soon!`,
                    icon: '/static/favicon.ico',
                    tag: `deadline-${reminder.id}`
                });
            }
        });
    } else if (Notification.permission === 'default') {
        Notification.requestPermission().then(permission => {
            if (permission === 'granted') {
                showBrowserNotifications(reminders);
            }
        });
    }
}

// =============================================
// ⏱️ TIME TRACKING SYSTEM - FIXED
// =============================================

let currentTrackingTask = null;
let trackingStartTime = null;
let trackingInterval = null;

async function startTimeTracking(taskId) {
    try {
        const response = await fetch(`/start_timer/${taskId}`, { 
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        if (!response.ok) throw new Error('Failed to start timer');
        
        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        // Update UI
        updateTimerUI(taskId, 'start');
        trackingStartTime = new Date();
        currentTrackingTask = taskId;
        
        // Start updating timer display
        trackingInterval = setInterval(() => {
            updateActiveTimerDisplay(taskId);
        }, 1000);
        
        showToast(`Started tracking time for task`);
        
    } catch (error) {
        console.error('Error starting time tracking:', error);
        showError('Failed to start timer. Please try again.');
    }
}

async function stopTimeTracking(taskId) {
    try {
        const response = await fetch(`/stop_timer/${taskId}`, { 
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        if (!response.ok) throw new Error('Failed to stop timer');
        
        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        // Clear interval and reset tracking
        clearInterval(trackingInterval);
        updateTimerUI(taskId, 'stop');
        updateTimeSpentDisplay(taskId, data.time_spent);
        
        currentTrackingTask = null;
        trackingStartTime = null;
        
        showToast(`Tracked ${data.time_spent} minutes for task`);
        
    } catch (error) {
        console.error('Error stopping time tracking:', error);
        showError('Failed to stop timer. Please try again.');
    }
}

function updateTimerUI(taskId, action) {
    const startBtn = document.getElementById(`timer-start-${taskId}`);
    const stopBtn = document.getElementById(`timer-stop-${taskId}`);
    const timerDisplay = document.getElementById(`active-timer-${taskId}`);
    
    if (action === 'start') {
        if (startBtn) startBtn.disabled = true;
        if (stopBtn) stopBtn.disabled = false;
        if (timerDisplay) timerDisplay.style.display = 'block';
        
        // Disable other task timers
        disableOtherTimers(taskId);
        
    } else if (action === 'stop') {
        if (startBtn) startBtn.disabled = false;
        if (stopBtn) stopBtn.disabled = true;
        if (timerDisplay) timerDisplay.style.display = 'none';
        
        // Re-enable other task timers
        enableAllTimers();
    }
}

function disableOtherTimers(activeTaskId) {
    // Disable start buttons for all other tasks
    const allStartButtons = document.querySelectorAll('[id^="timer-start-"]');
    allStartButtons.forEach(btn => {
        const btnTaskId = btn.id.replace('timer-start-', '');
        if (btnTaskId !== activeTaskId.toString()) {
            btn.disabled = true;
        }
    });
}

function enableAllTimers() {
    const allStartButtons = document.querySelectorAll('[id^="timer-start-"]');
    allStartButtons.forEach(btn => {
        btn.disabled = false;
    });
}

function updateActiveTimerDisplay(taskId) {
    if (!trackingStartTime) return;
    
    const now = new Date();
    const diffMs = now - trackingStartTime;
    const totalTrackedTime = Math.floor(diffMs / 1000); // in seconds
    
    const hours = Math.floor(totalTrackedTime / 3600);
    const minutes = Math.floor((totalTrackedTime % 3600) / 60);
    const seconds = totalTrackedTime % 60;
    
    const display = document.getElementById(`timer-display-${taskId}`);
    if (display) {
        display.textContent = 
            `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
    }
}

function updateTimeSpentDisplay(taskId, timeSpent) {
    const taskElement = document.querySelector(`[data-task-id="${taskId}"]`);
    if (!taskElement) return;
    
    let timeSpentElement = taskElement.querySelector('.time-spent-display');
    
    if (!timeSpentElement) {
        timeSpentElement = document.createElement('small');
        timeSpentElement.className = 'time-spent-display';
        const taskMeta = taskElement.querySelector('.task-meta');
        if (taskMeta) {
            taskMeta.appendChild(timeSpentElement);
        }
    }
    
    timeSpentElement.innerHTML = ` • ⏱️ ${timeSpent}m spent`;
    timeSpentElement.style.color = '#3498db';
    timeSpentElement.style.fontWeight = '600';
}

// =============================================
// 🍅 POMODORO TIMER SYSTEM
// =============================================

let pomodoroInterval;
let pomodoroTime = 25 * 60; // 25 minutes in seconds
let isPomodoroRunning = false;
let isBreakTime = false;
let completedPomodoros = 0;

function initializePomodoroTimer() {
    updatePomodoroDisplay();
    document.getElementById('pomodoro-count').textContent = completedPomodoros;
}

function startPomodoro() {
    const taskId = document.getElementById('task-selector').value;
    if (!taskId) {
        showError('Please select a task to focus on!');
        return;
    }
    
    isPomodoroRunning = true;
    updatePomodoroUI('start');
    
    pomodoroInterval = setInterval(() => {
        pomodoroTime--;
        updatePomodoroDisplay();
        
        if (pomodoroTime <= 0) {
            completePomodoroSession();
        }
    }, 1000);
    
    showToast('Pomodoro session started! Focus for 25 minutes 🎯');
}

function pausePomodoro() {
    if (!isPomodoroRunning) {
        // Resume
        isPomodoroRunning = true;
        document.getElementById('pause-btn').textContent = 'Pause';
        document.getElementById('pomodoro-status').textContent = 'Focus Time! 🎯';
        
        pomodoroInterval = setInterval(() => {
            pomodoroTime--;
            updatePomodoroDisplay();
            
            if (pomodoroTime <= 0) {
                completePomodoroSession();
            }
        }, 1000);
        
        showToast('Pomodoro resumed');
    } else {
        // Pause
        isPomodoroRunning = false;
        clearInterval(pomodoroInterval);
        document.getElementById('pause-btn').textContent = 'Resume';
        document.getElementById('pomodoro-status').textContent = 'Paused ⏸️';
        showToast('Pomodoro paused');
    }
}

function completePomodoro() {
    if (isPomodoroRunning) {
        completePomodoroSession();
    }
}

function completePomodoroSession() {
    clearInterval(pomodoroInterval);
    isPomodoroRunning = false;
    
    if (!isBreakTime) {
        // Work session completed
        completedPomodoros++;
        document.getElementById('pomodoro-count').textContent = completedPomodoros;
        
        showToast('Pomodoro completed! Great work! 🎉');
        document.getElementById('pomodoro-status').textContent = 'Session Complete! 🎉';
        
        // Ask to start break
        setTimeout(() => {
            if (confirm('Great job! Take a 5-minute break?')) {
                startBreakSession();
            } else {
                resetPomodoroTimer();
            }
        }, 1000);
        
    } else {
        // Break session completed
        showToast('Break time over! Ready for next session?');
        resetPomodoroTimer();
    }
}

function startBreakSession() {
    isBreakTime = true;
    pomodoroTime = 5 * 60; // 5 minutes break
    isPomodoroRunning = true;
    
    document.getElementById('pomodoro-status').textContent = 'Break Time ☕';
    document.getElementById('start-btn').disabled = true;
    
    pomodoroInterval = setInterval(() => {
        pomodoroTime--;
        updatePomodoroDisplay();
        
        if (pomodoroTime <= 0) {
            completePomodoroSession();
        }
    }, 1000);
}

function resetPomodoroTimer() {
    isBreakTime = false;
    pomodoroTime = 25 * 60;
    updatePomodoroUI('reset');
    updatePomodoroDisplay();
}

function updatePomodoroDisplay() {
    const minutes = Math.floor(pomodoroTime / 60);
    const seconds = pomodoroTime % 60;
    document.getElementById('pomodoro-time').textContent = 
        `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
}

function updatePomodoroUI(action) {
    const startBtn = document.getElementById('start-btn');
    const pauseBtn = document.getElementById('pause-btn');
    const completeBtn = document.getElementById('complete-btn');
    
    if (action === 'start') {
        startBtn.disabled = true;
        pauseBtn.disabled = false;
        completeBtn.disabled = false;
        document.getElementById('pomodoro-status').textContent = 'Focus Time! 🎯';
    } else if (action === 'reset') {
        startBtn.disabled = false;
        pauseBtn.disabled = true;
        completeBtn.disabled = true;
        pauseBtn.textContent = 'Pause';
        document.getElementById('pomodoro-status').textContent = 'Ready to focus';
    }
}

// =============================================
// 🤖 AI COACH CHAT SYSTEM
// =============================================

async function askCoach() {
    const input = document.getElementById('coach-question');
    const question = input.value.trim();
    
    if (!question) {
        showError('Please enter a question for the coach');
        return;
    }
    
    // Add user message to chat
    addMessageToChat('user', question);
    input.value = '';
    
    // Show loading indicator
    const loadingId = addMessageToChat('coach', 'Thinking...', true);
    
    try {
        const response = await fetch('/api/advice', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: question
            })
        });

        if (!response.ok) throw new Error('Failed to get coach response');
        
        const data = await response.json();
        
        // Remove loading message and add actual response
        removeLoadingMessage(loadingId);
        addMessageToChat('coach', data.advice);

    } catch (error) {
        console.error('Error asking coach:', error);
        removeLoadingMessage(loadingId);
        addMessageToChat('coach', "I'm having trouble connecting right now. Please try again in a moment.");
    }
}

function addMessageToChat(sender, message, isTemp = false) {
    const messagesContainer = document.getElementById('coach-messages');
    if (!messagesContainer) return null;

    const messageDiv = document.createElement('div');
    messageDiv.className = `coach-message ${sender === 'user' ? 'user-message' : ''}`;
    
    if (isTemp) {
        messageDiv.id = 'temp-loading-message';
        messageDiv.innerHTML = `<strong>Coach:</strong> <em>${message}</em>`;
    } else {
        messageDiv.innerHTML = `<strong>${sender === 'user' ? 'You' : 'Coach'}:</strong> ${message}`;
    }

    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;

    return isTemp ? 'temp-loading-message' : null;
}

function removeLoadingMessage(messageId) {
    const tempMessage = document.getElementById(messageId);
    if (tempMessage) {
        tempMessage.remove();
    }
}

// =============================================
// 🚀 INITIALIZATION - MAIN ENTRY POINT
// =============================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 SelfSplit Dashboard Initialized');
    
    // Initialize all systems
    initializeRealTimeClock();
    initializeCharts();
    initializeDeadlineAlerts();
    initializePomodoroTimer();
    initializeAutoRefresh();
    initializeUIAnimations();
    
    // Set up event listeners
    setupEventListeners();
    
    // Show welcome message
    setTimeout(() => {
        showSuccess('Dashboard loaded successfully! 🎉');
    }, 1000);
});

function initializeAutoRefresh() {
    // Refresh alerts every 30 seconds
    setInterval(checkDeadlineAlerts, 30000);
    
    // Update page load time
    updatePageLoadTime();
}

function updatePageLoadTime() {
    const loadTimeElement = document.getElementById('page-load-time');
    if (loadTimeElement) {
        loadTimeElement.textContent = 
            `Page loaded at: ${new Date().toLocaleTimeString()}`;
    }
}

function refreshTasks() {
    showToast('Refreshing tasks...');
    setTimeout(() => {
        window.location.reload();
    }, 500);
}

function initializeUIAnimations() {
    // Add hover effects to cards
    const cards = document.querySelectorAll('.card');
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-5px)';
        });
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
}

function setupEventListeners() {
    // Coach chat enter key
    const coachInput = document.getElementById('coach-question');
    if (coachInput) {
        coachInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                askCoach();
            }
        });
    }
    
    // Quick task forms
    const quickTaskForms = document.querySelectorAll('.quick-task-form');
    quickTaskForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const button = this.querySelector('button');
            const originalText = button.innerHTML;
            button.innerHTML = '➕ Adding...';
            button.disabled = true;
            
            setTimeout(() => {
                button.innerHTML = originalText;
                button.disabled = false;
            }, 2000);
        });
    });
    
    // Before unload confirmation if timers are running
    window.addEventListener('beforeunload', function(e) {
        if (currentTrackingTask || isPomodoroRunning) {
            e.preventDefault();
            e.returnValue = 'You have active timers running. Are you sure you want to leave?';
        }
    });
}

// =============================================
// 📱 UTILITY FUNCTIONS
// =============================================

function showToast(message, type = 'info') {
    // Remove existing toasts
    const existingToasts = document.querySelectorAll('.toast');
    existingToasts.forEach(toast => toast.remove());
    
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <span class="toast-message">${message}</span>
        <button class="toast-close" onclick="this.parentElement.remove()">×</button>
    `;
    
    document.body.appendChild(toast);
    
    // Add show class after a delay
    setTimeout(() => {
        toast.classList.add('show');
    }, 100);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        if (toast.parentElement) {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }
    }, 3000);
}

function showError(message) {
    showToast(message, 'error');
}

function showSuccess(message) {
    showToast(message, 'success');
}

// Add CSS for toast notifications
const toastStyles = `
<style>
.toast {
    position: fixed;
    top: 20px;
    left: 50%;
    transform: translateX(-50%) translateY(-100px);
    background: white;
    padding: 12px 20px;
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    z-index: 10000;
    display: flex;
    align-items: center;
    gap: 10px;
    transition: transform 0.3s ease;
    border-left: 4px solid #3498db;
}

.toast.show {
    transform: translateX(-50%) translateY(0);
}

.toast-success {
    border-left-color: #27ae60;
}

.toast-error {
    border-left-color: #e74c3c;
}

.toast-close {
    background: none;
    border: none;
    font-size: 18px;
    cursor: pointer;
    padding: 0;
    width: auto;
    color: #666;
}

.toast-close:hover {
    color: #333;
    background: none;
    transform: none;
}

.pulse-alert {
    animation: pulse-alert 2s ease-in-out;
}

@keyframes pulse-alert {
    0%, 100% { box-shadow: 0 8px 32px rgba(0,0,0,0.1); }
    50% { box-shadow: 0 8px 32px rgba(231, 76, 60, 0.3); }
}
</style>
`;

// Inject toast styles
document.head.insertAdjacentHTML('beforeend', toastStyles);