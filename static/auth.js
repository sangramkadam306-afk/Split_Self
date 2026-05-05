// static/auth.js - For login/register pages

// Real-time clock for auth pages
function initializeAuthClock() {
    updateAuthClock();
    setInterval(updateAuthClock, 1000);
}

function updateAuthClock() {
    const now = new Date();
    const time = now.toLocaleTimeString('en-US', { 
        hour12: true, 
        hour: '2-digit', 
        minute: '2-digit' 
    });
    const date = now.toLocaleDateString('en-US', { 
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
    
    const clockElement = document.getElementById('auth-live-clock');
    const dateElement = document.getElementById('auth-live-date');
    
    if (clockElement) clockElement.textContent = `🕐 ${time}`;
    if (dateElement) dateElement.textContent = date;
}

// Form validation and enhancements
function initializeAuthForms() {
    // Password toggle functionality
    const toggleButtons = document.querySelectorAll('.toggle-password');
    toggleButtons.forEach(button => {
        button.addEventListener('click', function() {
            const passwordInput = this.previousElementSibling;
            const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';
            passwordInput.setAttribute('type', type);
            this.textContent = type === 'password' ? '👁️' : '👁️‍🗨️';
        });
    });

    // Form submission enhancements
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const submitButton = this.querySelector('button[type="submit"]');
            if (submitButton) {
                submitButton.innerHTML = '⏳ Processing...';
                submitButton.disabled = true;
            }
        });
    });
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', function() {
    initializeAuthClock();
    initializeAuthForms();
    console.log('🔐 Auth pages initialized');
});