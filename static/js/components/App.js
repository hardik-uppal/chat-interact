/**
 * Main Application Component
 * Orchestrates all other components and manages the overall application state
 */
class App {
    constructor() {
        this.sidebar = null;
        this.currentTab = 'conversations';
        this.refreshInterval = null;
        
        this.init();
    }
    
    async init() {
        console.log('Initializing Chat Interact App...');
        
        // Initialize components
        this.initializeSidebar();
        this.initializeTabs();
        this.setupEventListeners();
        this.subscribeToState();
        
        // Load initial data
        await this.loadInitialData();
        
        // Setup auto-refresh if enabled
        this.setupAutoRefresh();
        
        console.log('App initialized successfully');
    }
    
    initializeSidebar() {
        const sidebarContainer = document.getElementById('sidebarContainer');
        if (sidebarContainer) {
            this.sidebar = new Sidebar(sidebarContainer);
        }
    }
    
    initializeTabs() {
        const tabs = document.querySelectorAll('.tab');
        const tabContents = document.querySelectorAll('.tab-content');
        
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                const targetTab = tab.dataset.tab;
                this.switchTab(targetTab);
            });
        });
        
        // Set initial active tab from state
        const activeTab = window.stateManager.getState('activeTab');
        this.switchTab(activeTab);
    }
    
    switchTab(tabName) {
        const tabs = document.querySelectorAll('.tab');
        const tabContents = document.querySelectorAll('.tab-content');
        
        // Remove active class from all tabs and contents
        tabs.forEach(t => t.classList.remove('active'));
        tabContents.forEach(content => content.classList.remove('active'));
        
        // Add active class to selected tab and content
        const activeTab = document.querySelector(`[data-tab="${tabName}"]`);
        const activeContent = document.getElementById(tabName);
        
        if (activeTab) activeTab.classList.add('active');
        if (activeContent) activeContent.classList.add('active');
        
        this.currentTab = tabName;
        window.stateManager.setActiveTab(tabName);
        
        // Load tab-specific data if needed
        this.loadTabData(tabName);
    }
    
    async loadTabData(tabName) {
        switch (tabName) {
            case 'conversations':
                // Data already loaded, just refresh display
                this.displayConversations();
                break;
            case 'suggestions':
                this.displaySuggestions();
                break;
            case 'analytics':
                await this.loadAnalytics();
                break;
            case 'search':
                this.setupSearch();
                break;
        }
    }
    
    setupEventListeners() {
        // Global keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey) {
                switch (e.key) {
                    case '1':
                        e.preventDefault();
                        this.switchTab('conversations');
                        break;
                    case '2':
                        e.preventDefault();
                        this.switchTab('suggestions');
                        break;
                    case '3':
                        e.preventDefault();
                        this.switchTab('analytics');
                        break;
                    case '4':
                        e.preventDefault();
                        this.switchTab('search');
                        break;
                    case 'r':
                        e.preventDefault();
                        this.refreshCurrentTab();
                        break;
                }
            }
        });
        
        // Modal close events
        window.addEventListener('click', (event) => {
            const modal = document.getElementById('messageModal');
            if (event.target === modal) {
                this.closeMessageModal();
            }
        });
        
        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape') {
                this.closeMessageModal();
            }
        });
    }
    
    subscribeToState() {
        // Subscribe to state changes
        window.stateManager.subscribe('conversations', (conversations) => {
            this.displayConversations();
        });
        
        window.stateManager.subscribe('suggestions', (suggestions) => {
            this.displaySuggestions();
        });
        
        window.stateManager.subscribe('analytics', (analytics) => {
            this.displayAnalytics(analytics);
        });
        
        window.stateManager.subscribe('userPreferences', (preferences) => {
            this.updateAutoRefresh(preferences.autoRefresh, preferences.refreshInterval);
        });
    }
    
    async loadInitialData() {
        try {
            // Load conversations and suggestions first
            const [conversations, suggestions] = await Promise.all([
                this.fetchConversations(),
                this.fetchSuggestions()
            ]);

            // Optimistically set conversations and suggestions
            window.stateManager.setState({ conversations, suggestions });

            // Fetch analytics separately; don't block UI if it fails
            try {
                const analytics = await this.fetchAnalytics();
                window.stateManager.updateAnalytics(analytics);
            } catch (err) {
                console.warn('Analytics load failed, continuing without analytics:', err);
                window.stateManager.updateAnalytics({});
            }

        } catch (error) {
            console.error('Error loading initial data:', error);
            this.showError('Failed to load initial data. Please refresh the page.');
        }
    }
    
    async fetchConversations() {
        const response = await fetch('/api/conversations');
        if (!response.ok) throw new Error('Failed to fetch conversations');
        return await response.json();
    }
    
    async fetchSuggestions() {
        // Pull filters from state to request server-filtered intelligent suggestions
        const filters = window.stateManager.getState('filters');
        const params = new URLSearchParams();
        const algorithm = filters.algorithm || 'hybrid';
        const threshold = (filters.similarity?.min ?? 0.3);
        const timeWindow = (filters.timeWindowDays ?? 7);
        const limit = (filters.limit ?? 50);
        params.set('algorithm', algorithm);
        params.set('threshold', threshold);
        params.set('time_window', timeWindow);
        params.set('limit', limit);
        
        const response = await fetch(`/api/v2/suggestions/intelligent?${params.toString()}`);
        if (!response.ok) throw new Error('Failed to fetch suggestions');
        const data = await response.json();
        // Endpoint may return either a list or an object with suggestions
        return Array.isArray(data) ? data : (data.suggestions || []);
    }
    
    async fetchAnalytics() {
        const response = await fetch('/api/analytics');
        if (!response.ok) throw new Error('Failed to fetch analytics');
        return await response.json();
    }
    
    displayConversations() {
        const container = document.getElementById('conversations-list');
        if (!container) return;
        
        const conversations = window.stateManager.getState('conversations');
        
        if (conversations.length === 0) {
            container.innerHTML = '<p class="no-data">No conversations found.</p>';
            return;
        }
        
        container.innerHTML = conversations.map(conv => `
            <div class="conversation-item" onclick="app.setCurrentConversation('${conv.id}')">
                <div class="conversation-title">${this.escapeHtml(conv.title)}</div>
                <div class="conversation-meta">
                    <span>Words: ${conv.word_count}</span>
                    <span>${conv.created_date}</span>
                </div>
                <div class="conversation-actions">
                    <a href="#" class="conversation-link" onclick="app.openMessageModal('${conv.id}'); return false;">
                        📄 View Messages
                    </a>
                    <a href="#" class="conversation-link" onclick="app.findSimilarConversations('${conv.id}'); return false;">
                        🔗 View Similar
                    </a>
                </div>
                ${conv.topics && conv.topics.length > 0 ? `
                    <div class="topics-list">
                        ${conv.topics.map(topic => `<span class="topic-tag">${this.escapeHtml(topic)}</span>`).join('')}
                    </div>
                ` : ''}
            </div>
        `).join('');
    }
    
    displaySuggestions() {
        const container = document.getElementById('suggestions-list');
        const counter = document.getElementById('suggestions-counter');
        
        if (!container) return;
        
        const suggestions = window.stateManager.getFilteredSuggestions();
        
        // Update counter
        if (counter) {
            if (suggestions.length === 0) {
                counter.textContent = '🎉 All suggestions have been reviewed!';
                container.innerHTML = '<p class="no-data">No more link suggestions to review. Great job! 🎉</p>';
                return;
            } else {
                counter.textContent = `📋 ${suggestions.length} suggestion${suggestions.length === 1 ? '' : 's'} remaining to review`;
            }
        }
        
        container.innerHTML = suggestions.map((suggestion, index) => `
            <div class="suggestion-item" id="suggestion-${index}" onclick="app.setSuggestionContext(${index})">
                <div class="suggestion-header">
                    <span class="similarity-score">${((suggestion.confidence ?? suggestion.similarity) * 100).toFixed(1)}% confidence</span>
                    ${suggestion.algorithm ? `<span class="algorithm-badge">${this.escapeHtml(suggestion.algorithm)}</span>` : ''}
                    ${suggestion.auto_approved ? `<span class="auto-approved-badge" title="Auto-approved by threshold">✅ Auto</span>` : ''}
                </div>
                <div class="suggestion-content">
                    <strong>Link:</strong>
                    <div class="suggestion-link-display">
                        <div>
                            <strong>${this.escapeHtml(suggestion.from_title)}</strong>
                            <div class="conversation-actions">
                                <a href="#" class="conversation-link" onclick="app.openMessageModal('${suggestion.from_id}'); return false;">📄 View Messages</a>
                            </div>
                        </div>
                        <div class="suggestion-link-arrow">↔️</div>
                        <div>
                            <strong>${this.escapeHtml(suggestion.to_title)}</strong>
                            <div class="conversation-actions">
                                <a href="#" class="conversation-link" onclick="app.openMessageModal('${suggestion.to_id}'); return false;">📄 View Messages</a>
                            </div>
                        </div>
                    </div>
                    <strong>Reason:</strong> ${this.escapeHtml(suggestion.reason || '')}
                    ${suggestion.common_topics && suggestion.common_topics.length > 0 ? `
                        <div class="topics-list">
                            <strong>Common topics:</strong>
                            ${suggestion.common_topics.map(topic => `<span class="topic-tag">${this.escapeHtml(topic)}</span>`).join('')}
                        </div>
                    ` : ''}
                    ${suggestion.common_entities && suggestion.common_entities.length > 0 ? `
                        <div class="topics-list">
                            <strong>Common entities:</strong>
                            ${suggestion.common_entities.map(ent => `<span class="topic-tag">${this.escapeHtml(ent)}</span>`).join('')}
                        </div>
                    ` : ''}
                </div>
                <div class="feedback-buttons">
                    <button class="btn btn-accept" onclick="app.submitFeedback('${suggestion.from_id}', '${suggestion.to_id}', 'accept', ${index})">
                        ✅ Accept Link
                    </button>
                    <button class="btn btn-reject" onclick="app.submitFeedback('${suggestion.from_id}', '${suggestion.to_id}', 'reject', ${index})">
                        ❌ Reject Link
                    </button>
                </div>
            </div>
        `).join('');
    }
    
    displayAnalytics(analytics) {
        const container = document.getElementById('analytics-content');
        if (!container || !analytics) return;
        
        const gs = analytics.graph_statistics || {};
        const simCount = (gs.similarity_relationships ?? gs.similarity_edges ?? 0);
        const accepted = (gs.feedback_stats?.accepted ?? 0);
        const rejected = (gs.feedback_stats?.rejected ?? 0);
        const pending = (gs.feedback_stats?.pending ?? Math.max(simCount - accepted - rejected, 0));

        container.innerHTML = `
            <div class="analytics-grid">
                <div class="stat-card">
                    <div class="stat-number">${analytics.total_conversations || 0}</div>
                    <div class="stat-label">Total Conversations</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">${analytics.total_words?.toLocaleString() || 'N/A'}</div>
                    <div class="stat-label">Total Words</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">${analytics.average_words_per_conversation || 'N/A'}</div>
                    <div class="stat-label">Avg Words/Conv</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">${analytics.conversations_with_content || 'N/A'}</div>
                    <div class="stat-label">With Substantial Content</div>
                </div>
            </div>
            
                    ${analytics.graph_statistics ? `
                        <div class="card">
                            <h3>📊 Graph Statistics</h3>
                            <div class="analytics-grid">
                                <div class="stat-card">
                                    <div class="stat-number">${gs.conversation_count ?? 0}</div>
                                    <div class="stat-label">Graph Nodes</div>
                                </div>
                                <div class="stat-card">
                                    <div class="stat-number">${simCount}</div>
                                    <div class="stat-label">Similarity Links</div>
                                </div>
                                <div class="stat-card">
                                    <div class="stat-number">${gs.topic_count ?? 0}</div>
                                    <div class="stat-label">Topics</div>
                                </div>
                                <div class="stat-card">
                                    <div class="stat-number">${gs.entity_count ?? 0}</div>
                                    <div class="stat-label">Entities</div>
                                </div>
                            </div>
                            
                            ${gs.feedback_stats ? `
                                <div class="feedback-stats">
                                    <span class="feedback-stat accepted">✅ Accepted: ${accepted}</span>
                                    <span class="feedback-stat rejected">❌ Rejected: ${rejected}</span>
                                    <span class="feedback-stat suggested">💡 Pending: ${pending}</span>
                                </div>
                            ` : ''}
                        </div>
                    ` : ''}
        `;
    }
    
    setCurrentConversation(conversationId) {
        window.stateManager.setCurrentConversation(conversationId);
    }
    
    setSuggestionContext(suggestionIndex) {
        const suggestions = window.stateManager.getFilteredSuggestions();
        const suggestion = suggestions[suggestionIndex];
        if (suggestion && this.sidebar) {
            this.sidebar.setContext('suggestion', suggestion);
        }
    }
    
    async openMessageModal(conversationId) {
        const modal = document.getElementById('messageModal');
        const modalTitle = document.getElementById('modalTitle');
        const modalBody = document.getElementById('modalBody');
        
        if (!modal || !modalTitle || !modalBody) return;
        
        // Find conversation title
        const conversations = window.stateManager.getState('conversations');
        const conversation = conversations.find(c => c.id === conversationId);
        modalTitle.textContent = conversation ? conversation.title : 'Conversation Messages';
        
        // Show modal
        modal.classList.add('show');
        modalBody.innerHTML = '<div class="loading">Loading messages...</div>';
        
        // Load messages
        await this.loadConversationMessages(conversationId);
    }
    
    closeMessageModal() {
        const modal = document.getElementById('messageModal');
        if (modal) {
            modal.classList.remove('show');
        }
    }
    
    async loadConversationMessages(conversationId) {
        const modalBody = document.getElementById('modalBody');
        if (!modalBody) return;
        
        try {
            const response = await fetch(`/api/conversation/${conversationId}/messages`);
            const data = await response.json();
            
            if (data.error) {
                modalBody.innerHTML = `<div class="error">Error: ${data.error}</div>`;
                return;
            }
            
            if (!data.messages || data.messages.length === 0) {
                modalBody.innerHTML = '<div class="loading">No messages found in this conversation.</div>';
                return;
            }
            
            // Display messages
            modalBody.innerHTML = data.messages.map(message => {
                const timeStr = message.create_time ? 
                    new Date(message.create_time * 1000).toLocaleString() : 
                    'Unknown time';
                
                return `
                    <div class="message ${message.role}">
                        <div class="message-role">${message.role}</div>
                        <div class="message-content">${this.escapeHtml(message.content)}</div>
                        <div class="message-time">${timeStr}</div>
                    </div>
                `;
            }).join('');
            
        } catch (error) {
            modalBody.innerHTML = `<div class="error">Error loading messages: ${error.message}</div>`;
        }
    }
    
    async findSimilarConversations(conversationId) {
        const container = document.getElementById('similar-conversations');
        if (!container) return;
        
        container.innerHTML = '<div class="loading">Finding similar conversations...</div>';
        
        try {
            const response = await fetch(`/api/similar/${conversationId}`);
            const similar = await response.json();
            
            if (similar.length === 0) {
                container.innerHTML = '<p class="no-data">No similar conversations found.</p>';
                return;
            }
            
            const conversations = window.stateManager.getState('conversations');
            const sourceConv = conversations.find(c => c.id === conversationId);
            
            container.innerHTML = `
                <h4>Similar to: ${sourceConv?.title || 'Unknown'}</h4>
                ${similar.map(item => `
                    <div class="conversation-item" onclick="app.setCurrentConversation('${item.conversation.id}')">
                        <div class="conversation-title">${this.escapeHtml(item.conversation.title)}</div>
                        <div class="conversation-meta">
                            <span>Similarity: ${(item.similarity * 100).toFixed(1)}%</span>
                            <span>${item.conversation.created_date}</span>
                        </div>
                        <div class="conversation-actions">
                            <a href="#" class="conversation-link" onclick="app.openMessageModal('${item.conversation.id}'); return false;">📄 View Messages</a>
                        </div>
                    </div>
                `).join('')}
            `;
        } catch (error) {
            container.innerHTML = '<div class="error">Error loading similar conversations: ' + error.message + '</div>';
        }
    }
    
    async submitFeedback(fromId, toId, feedback, suggestionIndex = null) {
        try {
            const response = await fetch('/api/feedback', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    from_id: fromId,
                    to_id: toId,
                    feedback: feedback
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                // Remove suggestion from state
                window.stateManager.removeSuggestion(fromId, toId);
                
                // Show success message
                this.showSuccessMessage(feedback === 'accept' ? 
                    'Link accepted and removed from suggestions' : 
                    'Link rejected and removed from suggestions');
                
                // Refresh analytics
                const analytics = await this.fetchAnalytics();
                window.stateManager.updateAnalytics(analytics);
                
            } else {
                this.showError('Error submitting feedback: ' + result.error);
            }
        } catch (error) {
            this.showError('Error submitting feedback: ' + error.message);
        }
    }
    
    setupSearch() {
        const searchInput = document.getElementById('search-input');
        if (!searchInput) return;
        
        let searchTimeout;
        
        searchInput.addEventListener('input', (e) => {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                this.performSearch(e.target.value);
            }, 300);
        });
    }
    
    async performSearch(query) {
        const container = document.getElementById('search-results');
        if (!container) return;
        
        if (!query.trim()) {
            container.innerHTML = '';
            return;
        }
        
        container.innerHTML = '<div class="loading">Searching...</div>';
        
        try {
            const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
            const results = await response.json();
            
            if (results.length === 0) {
                container.innerHTML = '<p class="no-data">No conversations found matching your search.</p>';
                return;
            }
            
            container.innerHTML = results.map(conv => `
                <div class="conversation-item" onclick="app.setCurrentConversation('${conv.id}')">
                    <div class="conversation-title">${this.escapeHtml(conv.title)}</div>
                    <div class="conversation-meta">
                        <span>Words: ${conv.word_count}</span>
                        <span>${conv.created_date}</span>
                    </div>
                    <div class="conversation-preview">
                        ${this.escapeHtml(conv.content.substring(0, 200))}${conv.content.length > 200 ? '...' : ''}
                    </div>
                    <div class="conversation-actions">
                        <a href="#" class="conversation-link" onclick="app.openMessageModal('${conv.id}'); return false;">📄 View Messages</a>
                        <a href="#" class="conversation-link" onclick="app.findSimilarConversations('${conv.id}'); return false;">🔗 View Similar</a>
                    </div>
                    ${conv.topics && conv.topics.length > 0 ? `
                        <div class="topics-list">
                            ${conv.topics.map(topic => `<span class="topic-tag">${this.escapeHtml(topic)}</span>`).join('')}
                        </div>
                    ` : ''}
                </div>
            `).join('');
        } catch (error) {
            container.innerHTML = '<div class="error">Search error: ' + error.message + '</div>';
        }
    }
    
    async applyFilters() {
        // Re-fetch server-filtered suggestions, then display
        try {
            const suggestions = await this.fetchSuggestions();
            window.stateManager.updateSuggestions(suggestions);
            this.displaySuggestions();
        } catch (e) {
            console.error('Error applying filters:', e);
        }
    }
    
    async refreshCurrentTab() {
        switch (this.currentTab) {
            case 'conversations':
                const conversations = await this.fetchConversations();
                window.stateManager.updateConversations(conversations);
                break;
            case 'suggestions':
                const suggestions = await this.fetchSuggestions();
                window.stateManager.updateSuggestions(suggestions);
                break;
            case 'analytics':
                await this.loadAnalytics();
                break;
        }
        
        this.showSuccessMessage('Data refreshed successfully');
    }
    
    async loadAnalytics() {
        try {
            const analytics = await this.fetchAnalytics();
            window.stateManager.updateAnalytics(analytics);
        } catch (error) {
            console.error('Error loading analytics:', error);
        }
    }
    
    setupAutoRefresh() {
        const preferences = window.stateManager.getState('userPreferences');
        this.updateAutoRefresh(preferences.autoRefresh, preferences.refreshInterval);
    }
    
    updateAutoRefresh(enabled, interval) {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
        
        if (enabled && interval > 0) {
            this.refreshInterval = setInterval(() => {
                this.refreshCurrentTab();
            }, interval);
        }
    }
    
    showSuccessMessage(message) {
        // Create or update success message element
        let successEl = document.getElementById('success-message');
        if (!successEl) {
            successEl = document.createElement('div');
            successEl.id = 'success-message';
            successEl.className = 'success-message';
            document.body.appendChild(successEl);
        }
        
        successEl.textContent = message;
        successEl.style.transform = 'translateX(0)';
        
        // Auto-hide after 3 seconds
        setTimeout(() => {
            successEl.style.transform = 'translateX(100%)';
            setTimeout(() => {
                if (successEl.parentNode) {
                    successEl.parentNode.removeChild(successEl);
                }
            }, 300);
        }, 3000);
    }
    
    showError(message) {
        console.error(message);
        // You could implement a more sophisticated error display here
        alert(message);
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.app = new App();
});
