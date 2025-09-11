/**
 * Sidebar Component
 * Dynamic sidebar with contextual content
 */
class Sidebar {
    constructor(container) {
        this.container = container;
        this.isCollapsed = false;
        this.currentContext = null;
        
        this.init();
        this.setupEventListeners();
        this.subscribeToState();
    }
    
    init() {
        this.render();
        
        // Restore collapsed state from state manager
        const collapsed = window.stateManager.getState('sidebarCollapsed');
        if (collapsed) {
            this.collapse();
        }
    }
    
    render() {
        this.container.innerHTML = `
            <div class="sidebar" id="sidebar">
                <div class="sidebar-header">
                    <h3>Context</h3>
                    <button class="sidebar-toggle" id="sidebarToggle" title="Toggle Sidebar">
                        <span class="toggle-icon">◀</span>
                    </button>
                </div>
                <div class="sidebar-content" id="sidebarContent">
                    ${this.renderDefaultContent()}
                </div>
            </div>
        `;
    }
    
    renderDefaultContent() {
        return `
            <div class="sidebar-section">
                <h3>Quick Stats</h3>
                <div id="quickStats" class="loading">Loading...</div>
            </div>
            
            <div class="sidebar-section">
                <h3>Recent Activity</h3>
                <div id="recentActivity" class="loading">Loading...</div>
            </div>
            
            <div class="sidebar-section">
                <h3>Filters</h3>
                <div id="sidebarFilters">
                    <div class="filter-group">
                        <label for="algorithmFilter">Algorithm:</label>
                        <select id="algorithmFilter">
                            <option value="hybrid">Hybrid</option>
                            <option value="similarity">Similarity</option>
                            <option value="temporal">Temporal</option>
                            <option value="keyword">Keyword</option>
                            <option value="entity">Entity</option>
                            <option value="all">All</option>
                        </select>
                    </div>

                    <div class="filter-group">
                        <label for="similarityRange">Confidence Threshold:</label>
                        <input type="range" id="similarityRange" min="0" max="1" step="0.05" value="0.3">
                        <span id="similarityValue">0.3</span>
                    </div>
                    
                    <div class="filter-group">
                        <label for="timeWindowInput">Time Window (days):</label>
                        <input type="number" id="timeWindowInput" min="1" max="90" step="1" value="7">
                    </div>

                    <div class="filter-group">
                        <label for="statusFilter">Status:</label>
                        <select id="statusFilter">
                            <option value="all">All</option>
                            <option value="suggested">Suggested</option>
                            <option value="accepted">Accepted</option>
                            <option value="rejected">Rejected</option>
                        </select>
                    </div>
                </div>
            </div>
        `;
    }
    
    renderConversationContext(conversation) {
        return `
            <div class="sidebar-section">
                <h3>Conversation Details</h3>
                <div class="context-item">
                    <strong>Title:</strong> ${conversation.title}
                </div>
                <div class="context-item">
                    <strong>Words:</strong> ${conversation.word_count}
                </div>
                <div class="context-item">
                    <strong>Created:</strong> ${conversation.created_date}
                </div>
                ${conversation.topics && conversation.topics.length > 0 ? `
                    <div class="context-item">
                        <strong>Topics:</strong>
                        <div class="topics-list">
                            ${conversation.topics.map(topic => `<span class="topic-tag">${topic}</span>`).join('')}
                        </div>
                    </div>
                ` : ''}
            </div>
            
            <div class="sidebar-section">
                <h3>Similar Conversations</h3>
                <div id="similarConversations" class="loading">Loading similar conversations...</div>
            </div>
            
            <div class="sidebar-section">
                <h3>Actions</h3>
                <div class="action-buttons">
                    <button class="btn btn-primary" onclick="app.openMessageModal('${conversation.id}')">
                        📄 View Messages
                    </button>
                    <button class="btn btn-secondary" onclick="app.findSimilarConversations('${conversation.id}')">
                        🔗 Find Similar
                    </button>
                </div>
            </div>
        `;
    }
    
    renderSuggestionContext(suggestion) {
        return `
            <div class="sidebar-section">
                <h3>Suggestion Details</h3>
                <div class="context-item">
                    <strong>Similarity:</strong> ${(suggestion.similarity * 100).toFixed(1)}%
                </div>
                <div class="context-item">
                    <strong>Reason:</strong> ${suggestion.reason}
                </div>
                ${suggestion.common_topics && suggestion.common_topics.length > 0 ? `
                    <div class="context-item">
                        <strong>Common Topics:</strong>
                        <div class="topics-list">
                            ${suggestion.common_topics.map(topic => `<span class="topic-tag">${topic}</span>`).join('')}
                        </div>
                    </div>
                ` : ''}
            </div>
            
            <div class="sidebar-section">
                <h3>Conversations</h3>
                <div class="suggestion-conversations">
                    <div class="conversation-preview">
                        <strong>From:</strong> ${suggestion.from_title}
                        <button class="btn btn-sm" onclick="app.openMessageModal('${suggestion.from_id}')">View</button>
                    </div>
                    <div class="conversation-preview">
                        <strong>To:</strong> ${suggestion.to_title}
                        <button class="btn btn-sm" onclick="app.openMessageModal('${suggestion.to_id}')">View</button>
                    </div>
                </div>
            </div>
            
            <div class="sidebar-section">
                <h3>Quick Actions</h3>
                <div class="action-buttons">
                    <button class="btn btn-accept" onclick="app.submitFeedback('${suggestion.from_id}', '${suggestion.to_id}', 'accept')">
                        ✅ Accept
                    </button>
                    <button class="btn btn-reject" onclick="app.submitFeedback('${suggestion.from_id}', '${suggestion.to_id}', 'reject')">
                        ❌ Reject
                    </button>
                </div>
            </div>
        `;
    }
    
    setupEventListeners() {
        // Toggle sidebar
        document.addEventListener('click', (e) => {
            if (e.target.id === 'sidebarToggle' || e.target.closest('#sidebarToggle')) {
                this.toggle();
            }
        });
        
        // Filter controls
        document.addEventListener('input', (e) => {
            if (e.target.id === 'similarityRange') {
                this.handleSimilarityFilter(e.target.value);
            }
            if (e.target.id === 'timeWindowInput') {
                this.handleTimeWindowChange(e.target.value);
            }
        });
        
        document.addEventListener('change', (e) => {
            if (e.target.id === 'statusFilter') {
                this.handleStatusFilter(e.target.value);
            }
            if (e.target.id === 'algorithmFilter') {
                this.handleAlgorithmFilter(e.target.value);
            }
        });
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key === 'b') {
                e.preventDefault();
                this.toggle();
            }
        });
    }
    
    subscribeToState() {
        // Subscribe to state changes
        window.stateManager.subscribe('currentConversation', (conversation) => {
            if (conversation) {
                this.setContext('conversation', conversation);
            } else {
                this.clearContext();
            }
        });
        
        window.stateManager.subscribe('sidebarCollapsed', (collapsed) => {
            if (collapsed !== this.isCollapsed) {
                if (collapsed) {
                    this.collapse();
                } else {
                    this.expand();
                }
            }
        });
        
        window.stateManager.subscribe('analytics', (analytics) => {
            this.updateQuickStats(analytics);
        });
    }
    
    toggle() {
        if (this.isCollapsed) {
            this.expand();
        } else {
            this.collapse();
        }
    }
    
    collapse() {
        const sidebar = document.getElementById('sidebar');
        const toggleIcon = document.querySelector('.toggle-icon');
        
        if (sidebar) {
            sidebar.classList.add('collapsed');
            if (toggleIcon) {
                toggleIcon.textContent = '▶';
            }
        }
        
        this.isCollapsed = true;
        window.stateManager.setState({ sidebarCollapsed: true });
    }
    
    expand() {
        const sidebar = document.getElementById('sidebar');
        const toggleIcon = document.querySelector('.toggle-icon');
        
        if (sidebar) {
            sidebar.classList.remove('collapsed');
            if (toggleIcon) {
                toggleIcon.textContent = '◀';
            }
        }
        
        this.isCollapsed = false;
        window.stateManager.setState({ sidebarCollapsed: false });
    }
    
    setContext(type, data) {
        this.currentContext = { type, data };
        
        const content = document.getElementById('sidebarContent');
        if (!content) return;
        
        switch (type) {
            case 'conversation':
                content.innerHTML = this.renderConversationContext(data);
                this.loadSimilarConversations(data.id);
                break;
            case 'suggestion':
                content.innerHTML = this.renderSuggestionContext(data);
                break;
            default:
                content.innerHTML = this.renderDefaultContent();
        }
        
        this.setupFilterControls();
    }
    
    clearContext() {
        this.currentContext = null;
        const content = document.getElementById('sidebarContent');
        if (content) {
            content.innerHTML = this.renderDefaultContent();
            this.setupFilterControls();
        }
    }
    
    async loadSimilarConversations(conversationId) {
        const container = document.getElementById('similarConversations');
        if (!container) return;
        
        try {
            const response = await fetch(`/api/similar/${conversationId}`);
            const similar = await response.json();
            
            if (similar.length === 0) {
                container.innerHTML = '<p class="no-data">No similar conversations found.</p>';
                return;
            }
            
            container.innerHTML = similar.slice(0, 5).map(item => `
                <div class="similar-item" onclick="app.setCurrentConversation('${item.conversation.id}')">
                    <div class="similar-title">${item.conversation.title}</div>
                    <div class="similar-score">${(item.similarity * 100).toFixed(1)}%</div>
                </div>
            `).join('');
            
        } catch (error) {
            container.innerHTML = '<div class="error">Error loading similar conversations</div>';
        }
    }
    
    updateQuickStats(analytics) {
        const container = document.getElementById('quickStats');
        if (!container || !analytics) return;
        
        container.innerHTML = `
            <div class="quick-stat">
                <span class="stat-label">Conversations:</span>
                <span class="stat-value">${analytics.total_conversations || 0}</span>
            </div>
            <div class="quick-stat">
                <span class="stat-label">Suggestions:</span>
                <span class="stat-value">${window.stateManager.getState('suggestions').length}</span>
            </div>
            <div class="quick-stat">
                <span class="stat-label">Links:</span>
                <span class="stat-value">${analytics.graph_statistics?.similarity_relationships || 0}</span>
            </div>
        `;
    }
    
    setupFilterControls() {
        const similarityRange = document.getElementById('similarityRange');
        const similarityValue = document.getElementById('similarityValue');
        const statusFilter = document.getElementById('statusFilter');
        const algorithmFilter = document.getElementById('algorithmFilter');
        const timeWindowInput = document.getElementById('timeWindowInput');
        
        if (similarityRange && similarityValue) {
            const currentFilters = window.stateManager.getState('filters');
            similarityRange.value = currentFilters.similarity.min;
            similarityValue.textContent = currentFilters.similarity.min;
            
            similarityRange.addEventListener('input', (e) => {
                similarityValue.textContent = e.target.value;
            });
        }
        
        if (statusFilter) {
            const currentFilters = window.stateManager.getState('filters');
            statusFilter.value = currentFilters.status;
        }

        if (algorithmFilter) {
            const currentFilters = window.stateManager.getState('filters');
            algorithmFilter.value = currentFilters.algorithm || 'hybrid';
        }

        if (timeWindowInput) {
            const currentFilters = window.stateManager.getState('filters');
            timeWindowInput.value = currentFilters.timeWindowDays || 7;
        }
    }
    
    handleSimilarityFilter(value) {
        window.stateManager.updateFilters({
            similarity: { min: parseFloat(value), max: 1 }
        });
        
        // Update display
        const similarityValue = document.getElementById('similarityValue');
        if (similarityValue) {
            similarityValue.textContent = value;
        }
        
        // Trigger filter update in main app
        if (window.app && window.app.applyFilters) {
            window.app.applyFilters();
        }
    }
    
    handleStatusFilter(value) {
        window.stateManager.updateFilters({ status: value });
        
        // Trigger filter update in main app
        if (window.app && window.app.applyFilters) {
            window.app.applyFilters();
        }
    }

    handleAlgorithmFilter(value) {
        window.stateManager.updateFilters({ algorithm: value });
        if (window.app && window.app.applyFilters) {
            window.app.applyFilters();
        }
    }

    handleTimeWindowChange(value) {
        const days = Math.max(1, parseInt(value || '7', 10));
        window.stateManager.updateFilters({ timeWindowDays: days });
        if (window.app && window.app.applyFilters) {
            window.app.applyFilters();
        }
    }
    
    showRecentActivity() {
        const container = document.getElementById('recentActivity');
        if (!container) return;
        
        // This would be populated with actual recent activity data
        container.innerHTML = `
            <div class="activity-item">
                <span class="activity-time">2 min ago</span>
                <span class="activity-text">Suggestion accepted</span>
            </div>
            <div class="activity-item">
                <span class="activity-time">5 min ago</span>
                <span class="activity-text">New conversation analyzed</span>
            </div>
            <div class="activity-item">
                <span class="activity-time">10 min ago</span>
                <span class="activity-text">Similar conversations found</span>
            </div>
        `;
    }
}
