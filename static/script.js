/**
 * FAQ Chatbot Frontend Logic
 * Handles user interactions, API calls, and dynamic UI updates
 */

// DOM Elements
const chatForm = document.getElementById('chatForm');
const userInput = document.getElementById('userInput');
const sendButton = document.getElementById('sendButton');
const chatContainer = document.getElementById('chatContainer');
const typingIndicator = document.getElementById('typingIndicator');
const quickActionButtons = document.querySelectorAll('.quick-action-btn');

// Configuration
const API_ENDPOINT = '/get_response';
const TYPING_DELAY = 800; // Simulated typing delay in milliseconds

/**
 * Initialize the chatbot on page load
 */
document.addEventListener('DOMContentLoaded', () => {
    // Set welcome message timestamp
    setTimestamp('welcomeTimestamp');
    
    // Focus on input field
    userInput.focus();
    
    // Setup event listeners
    setupEventListeners();
});

/**
 * Setup all event listeners
 */
function setupEventListeners() {
    // Form submission
    chatForm.addEventListener('submit', handleFormSubmit);
    
    // Quick action buttons
    quickActionButtons.forEach(button => {
        button.addEventListener('click', handleQuickAction);
    });
    
    // Enter key in input (already handled by form submit)
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            chatForm.dispatchEvent(new Event('submit'));
        }
    });
}

/**
 * Handle form submission
 * @param {Event} e - Form submit event
 */
async function handleFormSubmit(e) {
    e.preventDefault();
    
    const message = userInput.value.trim();
    
    // Validate input
    if (!message) {
        return;
    }
    
    // Display user message
    displayMessage(message, 'user');
    
    // Clear input and disable form
    userInput.value = '';
    toggleFormState(false);
    
    // Show typing indicator
    showTypingIndicator();
    
    try {
        // Send message to backend
        const response = await sendMessage(message);
        
        // Simulate typing delay for better UX
        await delay(TYPING_DELAY);
        
        // Hide typing indicator
        hideTypingIndicator();
        
        // Display bot response
        displayMessage(response.response, 'bot', response.confidence);
        
    } catch (error) {
        hideTypingIndicator();
        displayMessage(
            "I'm having trouble connecting right now. Please try again in a moment.",
            'bot'
        );
        console.error('Error:', error);
    } finally {
        // Re-enable form
        toggleFormState(true);
        userInput.focus();
    }
}

/**
 * Handle quick action button clicks
 * @param {Event} e - Click event
 */
function handleQuickAction(e) {
    const question = e.target.getAttribute('data-question');
    if (question) {
        userInput.value = question;
        chatForm.dispatchEvent(new Event('submit'));
    }
}

/**
 * Send message to backend API
 * @param {string} message - User's message
 * @returns {Promise<Object>} - API response
 */
async function sendMessage(message) {
    const response = await fetch(API_ENDPOINT, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: message })
    });
    
    if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return await response.json();
}

/**
 * Display a message in the chat container
 * @param {string} text - Message text
 * @param {string} sender - 'user' or 'bot'
 * @param {number} confidence - Confidence score (optional, for bot messages)
 */
function displayMessage(text, sender, confidence = null) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;
    
    const messageContent = document.createElement('div');
    messageContent.className = 'message-content';
    
    // Handle multi-paragraph messages
    const paragraphs = text.split('\n').filter(p => p.trim());
    paragraphs.forEach((paragraph, index) => {
        const p = document.createElement('p');
        p.textContent = paragraph;
        messageContent.appendChild(p);
    });
    
    const timestamp = document.createElement('span');
    timestamp.className = 'timestamp';
    timestamp.textContent = getCurrentTime();
    
    messageDiv.appendChild(messageContent);
    messageDiv.appendChild(timestamp);
    
    // Add confidence indicator for bot messages (optional)
    if (sender === 'bot' && confidence !== null && confidence < 0.5) {
        const confidenceNote = document.createElement('span');
        confidenceNote.className = 'timestamp';
        confidenceNote.textContent = '(Low confidence match)';
        confidenceNote.style.color = '#dc3545';
        messageDiv.appendChild(confidenceNote);
    }
    
    chatContainer.appendChild(messageDiv);
    
    // Smooth scroll to bottom
    scrollToBottom();
}

/**
 * Show typing indicator
 */
function showTypingIndicator() {
    typingIndicator.classList.add('active');
    scrollToBottom();
}

/**
 * Hide typing indicator
 */
function hideTypingIndicator() {
    typingIndicator.classList.remove('active');
}

/**
 * Toggle form state (enabled/disabled)
 * @param {boolean} enabled - Whether to enable the form
 */
function toggleFormState(enabled) {
    userInput.disabled = !enabled;
    sendButton.disabled = !enabled;
}

/**
 * Scroll chat container to bottom smoothly
 */
function scrollToBottom() {
    chatContainer.scrollTo({
        top: chatContainer.scrollHeight,
        behavior: 'smooth'
    });
}

/**
 * Get current time formatted as HH:MM
 * @returns {string} - Formatted time
 */
function getCurrentTime() {
    const now = new Date();
    const hours = now.getHours().toString().padStart(2, '0');
    const minutes = now.getMinutes().toString().padStart(2, '0');
    return `${hours}:${minutes}`;
}

/**
 * Set timestamp for an element by ID
 * @param {string} elementId - ID of the element
 */
function setTimestamp(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.textContent = getCurrentTime();
    }
}

/**
 * Utility function to create a delay
 * @param {number} ms - Milliseconds to delay
 * @returns {Promise} - Promise that resolves after delay
 */
function delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * Handle connection errors gracefully
 */
window.addEventListener('online', () => {
    console.log('Connection restored');
});

window.addEventListener('offline', () => {
    console.log('Connection lost');
    displayMessage(
        'You appear to be offline. Please check your internet connection.',
        'bot'
    );
});