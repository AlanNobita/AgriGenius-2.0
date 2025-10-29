// Character Counter
function updateCharCounter(input) {
    const counter = document.getElementById('charCounter');
    const currentCount = input.value.length;
    const maxCount = 2000;
    
    counter.querySelector('.current').textContent = currentCount;
    counter.classList.toggle('near-limit', currentCount >= maxCount * 0.8);
    counter.classList.toggle('at-limit', currentCount >= maxCount);
    
    // Auto-resize textarea
    input.style.height = 'auto';
    input.style.height = Math.min(input.scrollHeight, 120) + 'px';
    
    // Enable/disable send button
    const sendBtn = document.getElementById('sendBtn');
    sendBtn.disabled = !input.value.trim();
}

// Chat Interface Class
class AgriChatGPT {
    constructor() {
        // Initialize DOM elements
        this.chatMessages = document.getElementById('chatMessages');
        this.chatInput = document.getElementById('chatInput');
        this.chatForm = document.getElementById('chatForm');
        this.sendBtn = document.getElementById('sendBtn');
        this.welcomeScreen = document.getElementById('welcomeScreen');
        this.conversationsList = document.getElementById('conversationsList');
        this.newChatBtn = document.getElementById('newChatBtn');
        this.sidebarToggle = document.getElementById('sidebarToggle');
        this.chatSidebar = document.getElementById('chatSidebar');

        this.currentConversationId = null;
        this.conversations = [];
        this.isTyping = false;

        this.initializeEventListeners();
        this.loadConversations();
        this.checkForExistingConversation();
    }

    initializeEventListeners() {
        // Send button click
        this.chatForm.addEventListener('submit', (e) => {
            e.preventDefault();
            if (!this.isTyping && this.chatInput.value.trim()) {
                this.sendMessage();
            }
        });

        // Auto-resize textarea and enable/disable send button
        this.chatInput.addEventListener('input', () => updateCharCounter(this.chatInput));

        // Suggestion cards
        document.querySelectorAll('.suggestion-card').forEach(card => {
            card.addEventListener('click', () => {
                const suggestion = card.dataset.suggestion;
                this.chatInput.value = suggestion;
                this.sendMessage();
            });
        });

        // New chat button
        this.newChatBtn.addEventListener('click', () => this.startNewChat());

        // Sidebar toggle for mobile
        this.sidebarToggle.addEventListener('click', () => {
            this.chatSidebar.classList.toggle('open');
        });

        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', (e) => {
            if (window.innerWidth <= 768 &&
                !this.chatSidebar.contains(e.target) &&
                !this.sidebarToggle.contains(e.target)) {
                this.chatSidebar.classList.remove('open');
            }
        });

        // File uploads
        document.getElementById('attachBtn').addEventListener('click', () => {
            document.getElementById('fileInput').click();
        });

        document.getElementById('uploadDocBtn').addEventListener('click', () => {
            document.getElementById('docInput').click();
        });

        // Handle document upload
        document.getElementById('docInput').addEventListener('change', async (e) => {
            const file = e.target.files[0];
            if (!file) return;
            
            const formData = new FormData();
            formData.append('pdf', file);
            
            try {
                const response = await fetch('/api/upload_pdf', {
                    method: 'POST',
                    body: formData
                });
                
                const data = await response.json();
                
                if (data.error) {
                    throw new Error(data.error);
                }
                
                this.addMessage(
                    `✅ Successfully uploaded and processed: ${file.name}\nThis knowledge is now available for our conversation.`,
                    'assistant'
                );
                
            } catch (error) {
                console.error('Upload error:', error);
                this.addMessage(
                    `❌ Sorry, I couldn't process that document. Please try again or use a different file.`,
                    'assistant'
                );
            }
            
            e.target.value = '';
        });
    }

    async loadConversations() {
        try {
            const response = await fetch('/api/conversations');
            const data = await response.json();

            if (data.conversations) {
                this.conversations = data.conversations;
                this.renderConversations();
            }
        } catch (error) {
            console.error('Error loading conversations:', error);
        }
    }

    renderConversations() {
        this.conversationsList.innerHTML = '';

        this.conversations.forEach(conv => {
            const convElement = document.createElement('div');
            convElement.className = `conversation-item ${conv.id === this.currentConversationId ? 'active' : ''}`;
            convElement.innerHTML = `
                <div class="conversation-title">${conv.title}</div>
                <div class="conversation-actions">
                    <button class="action-btn-small" onclick="agriChat.deleteConversation(${conv.id})" title="Delete">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            `;

            convElement.addEventListener('click', (e) => {
                if (!e.target.closest('.conversation-actions')) {
                    this.loadConversation(conv.id);
                }
            });

            this.conversationsList.appendChild(convElement);
        });
    }

    async loadConversation(conversationId) {
        try {
            const response = await fetch(`/api/conversations/${conversationId}/messages`);
            const data = await response.json();

            if (data.conversation) {
                this.currentConversationId = conversationId;
                this.clearMessages();

                // Update URL without page reload
                window.history.pushState({}, '', `/chat/${conversationId}`);

                // Render messages
                data.conversation.messages.forEach(msg => {
                    this.addMessage(msg.content, msg.role, new Date(msg.timestamp));
                });

                // Update active conversation in sidebar
                this.renderConversations();
            }
        } catch (error) {
            console.error('Error loading conversation:', error);
        }
    }

    checkForExistingConversation() {
        const pathParts = window.location.pathname.split('/');
        if (pathParts[1] === 'chat' && pathParts[2]) {
            this.currentConversationId = parseInt(pathParts[2]);
            this.loadConversation(this.currentConversationId);
        }
    }

    startNewChat() {
        this.currentConversationId = null;
        this.clearMessages();
        this.showWelcomeScreen();

        // Update URL
        window.history.pushState({}, '', '/chat');

        // Update sidebar
        this.renderConversations();

        // Focus input
        this.chatInput.focus();
    }

    clearMessages() {
        this.chatMessages.innerHTML = '';
    }

    showWelcomeScreen() {
        this.chatMessages.innerHTML = `
            <div class="welcome-screen">
                <i class="welcome-icon fas fa-robot"></i>
                <h2 class="welcome-title">Welcome to AgriGenius AI</h2>
                <p class="welcome-subtitle">Your intelligent farming companion powered by advanced AI</p>

                <div class="suggestions-grid">
                    <div class="suggestion-card" data-suggestion="What are the current sensor readings?">
                        <i class="suggestion-icon fas fa-chart-line"></i>
                        <div class="suggestion-title">Sensor Data</div>
                        <div class="suggestion-desc">Check current farm conditions</div>
                    </div>

                    <div class="suggestion-card" data-suggestion="How can I improve my crop yield?">
                        <i class="suggestion-icon fas fa-seedling"></i>
                        <div class="suggestion-title">Crop Optimization</div>
                        <div class="suggestion-desc">Get yield improvement tips</div>
                    </div>

                    <div class="suggestion-card" data-suggestion="What fertilizer should I use?">
                        <i class="suggestion-icon fas fa-flask"></i>
                        <div class="suggestion-title">Fertilizer Advice</div>
                        <div class="suggestion-desc">Nutrient recommendations</div>
                    </div>

                    <div class="suggestion-card" data-suggestion="When should I water my plants?">
                        <i class="suggestion-icon fas fa-tint"></i>
                        <div class="suggestion-title">Watering Schedule</div>
                        <div class="suggestion-desc">Optimize irrigation timing</div>
                    </div>
                </div>
            </div>
        `;

        // Re-attach suggestion card listeners
        document.querySelectorAll('.suggestion-card').forEach(card => {
            card.addEventListener('click', () => {
                const suggestion = card.dataset.suggestion;
                this.chatInput.value = suggestion;
                this.sendMessage();
            });
        });
    }

    async sendMessage() {
        const message = this.chatInput.value.trim();
        if (!message || this.isTyping) return;

        // Hide welcome screen if visible
        const welcomeScreen = document.querySelector('.welcome-screen');
        if (welcomeScreen) {
            welcomeScreen.remove();
        }

        // Add user message
        this.addMessage(message, 'user');
        this.chatInput.value = '';
        this.chatInput.style.height = 'auto';
        this.sendBtn.disabled = true;

        // Show typing indicator
        this.showTypingIndicator();

        try {
            // Send to backend
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    conversation_id: this.currentConversationId
                })
            });

            const data = await response.json();

            // Remove typing indicator
            this.hideTypingIndicator();

            if (data.error) {
                this.addMessage('Sorry, I encountered an error. Please try again.', 'assistant');
            } else {
                this.addMessage(data.response, 'assistant');

                // Update conversation ID if this was a new chat
                if (!this.currentConversationId && data.conversation_id) {
                    this.currentConversationId = data.conversation_id;
                    window.history.pushState({}, '', `/chat/${data.conversation_id}`);
                    this.loadConversations(); // Refresh sidebar
                }
            }
        } catch (error) {
            this.hideTypingIndicator();
            this.addMessage('Sorry, I\'m having trouble connecting. Please check your internet connection and try again.', 'assistant');
        }
    }

    addMessage(content, sender, timestamp = null) {
        const messageGroup = document.createElement('div');
        messageGroup.className = 'message-group';

        const message = document.createElement('div');
        message.className = `message ${sender}`;

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';

        if (sender === 'user') {
            avatar.textContent = window.currentUser ? window.currentUser.charAt(0).toUpperCase() : 'U';
        } else {
            avatar.innerHTML = '<i class="fas fa-robot"></i>';
        }

        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';

        const messageBubble = document.createElement('div');
        messageBubble.className = 'message-bubble';
        messageBubble.innerHTML = this.formatMessage(content);

        const messageTime = document.createElement('div');
        messageTime.className = 'message-time';
        const time = timestamp ? new Date(timestamp) : new Date();
        messageTime.textContent = time.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});

        messageContent.appendChild(messageBubble);
        messageContent.appendChild(messageTime);

        message.appendChild(avatar);
        message.appendChild(messageContent);
        messageGroup.appendChild(message);

        this.chatMessages.appendChild(messageGroup);
        this.scrollToBottom();
    }

    formatMessage(content) {
        return content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>')
            .replace(/• /g, '<br>• ');
    }

    showTypingIndicator() {
        this.isTyping = true;
        this.sendBtn.disabled = true;

        const typingGroup = document.createElement('div');
        typingGroup.className = 'message-group typing-group';

        const typingMessage = document.createElement('div');
        typingMessage.className = 'message assistant';

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.innerHTML = '<i class="fas fa-robot"></i>';

        const typingContent = document.createElement('div');
        typingContent.className = 'message-content';

        const typingIndicator = document.createElement('div');
        typingIndicator.className = 'typing-indicator';
        typingIndicator.innerHTML = `
            <span>AgriGenius is thinking</span>
            <div class="typing-dots">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        `;

        typingContent.appendChild(typingIndicator);
        typingMessage.appendChild(avatar);
        typingMessage.appendChild(typingContent);
        typingGroup.appendChild(typingMessage);

        this.chatMessages.appendChild(typingGroup);
        this.scrollToBottom();
    }

    hideTypingIndicator() {
        this.isTyping = false;
        const typingGroup = this.chatMessages.querySelector('.typing-group');
        if (typingGroup) {
            typingGroup.remove();
        }

        // Re-enable send button if there's text
        const hasText = this.chatInput.value.trim().length > 0;
        this.sendBtn.disabled = !hasText;
    }

    scrollToBottom() {
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }

    async deleteConversation(conversationId) {
        if (!confirm('Are you sure you want to delete this conversation?')) {
            return;
        }

        try {
            const response = await fetch(`/api/conversations/${conversationId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                // If we're currently viewing this conversation, start a new chat
                if (this.currentConversationId === conversationId) {
                    this.startNewChat();
                }

                // Reload conversations list
                this.loadConversations();
            }
        } catch (error) {
            console.error('Error deleting conversation:', error);
            alert('Failed to delete conversation. Please try again.');
        }
    }
}

// Initialize chat when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.agriChat = new AgriChatGPT();
});