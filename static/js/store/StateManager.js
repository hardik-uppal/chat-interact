/**
 * State Management System
 * Handles application state with localStorage persistence
 */
class StateManager {
    constructor() {
        this.state = {
            conversations: [],
            suggestions: [],
            analytics: {},
            currentConversation: null,
            sidebarCollapsed: false,
            activeTab: 'conversations',
            searchQuery: '',
            filters: {
                similarity: { min: 0.3, max: 1 },
                status: 'suggested',
                dateRange: { start: null, end: null },
                algorithm: 'hybrid',
                timeWindowDays: 7,
                limit: 50
            },
            userPreferences: {
                autoRefresh: true,
                refreshInterval: 30000,
                theme: 'light',
                compactView: false
            }
        };
        
        this.listeners = new Map();
        this.storageKey = 'chat-interact-state';
        
        // Load persisted state
        this.loadState();
        
        // Auto-save state changes
        this.setupAutoSave();
    }
    
    /**
     * Get current state or specific property
     */
    getState(property = null) {
        if (property) {
            return this.state[property];
        }
        return { ...this.state };
    }
    
    /**
     * Update state and notify listeners
     */
    setState(updates) {
        const previousState = { ...this.state };
        
        // Deep merge updates
        this.state = this.deepMerge(this.state, updates);
        
        // Notify listeners
        this.notifyListeners(previousState, this.state);
        
        // Persist to localStorage
        this.saveState();
    }
    
    /**
     * Subscribe to state changes
     */
    subscribe(property, callback) {
        if (!this.listeners.has(property)) {
            this.listeners.set(property, new Set());
        }
        this.listeners.get(property).add(callback);
        
        // Return unsubscribe function
        return () => {
            const callbacks = this.listeners.get(property);
            if (callbacks) {
                callbacks.delete(callback);
            }
        };
    }
    
    /**
     * Notify listeners of state changes
     */
    notifyListeners(previousState, newState) {
        for (const [property, callbacks] of this.listeners) {
            if (previousState[property] !== newState[property]) {
                callbacks.forEach(callback => {
                    try {
                        callback(newState[property], previousState[property]);
                    } catch (error) {
                        console.error(`Error in state listener for ${property}:`, error);
                    }
                });
            }
        }
    }
    
    /**
     * Load state from localStorage
     */
    loadState() {
        try {
            const saved = localStorage.getItem(this.storageKey);
            if (saved) {
                const parsedState = JSON.parse(saved);
                
                // Only restore certain properties (not data that should be fresh)
                const persistentProperties = [
                    'sidebarCollapsed',
                    'activeTab',
                    'filters',
                    'userPreferences'
                ];
                
                persistentProperties.forEach(prop => {
                    if (parsedState[prop] !== undefined) {
                        this.state[prop] = parsedState[prop];
                    }
                });
                
                console.log('State loaded from localStorage');
            }
        } catch (error) {
            console.error('Error loading state from localStorage:', error);
        }
    }
    
    /**
     * Save state to localStorage
     */
    saveState() {
        try {
            // Only save certain properties to localStorage
            const stateToSave = {
                sidebarCollapsed: this.state.sidebarCollapsed,
                activeTab: this.state.activeTab,
                filters: this.state.filters,
                userPreferences: this.state.userPreferences,
                timestamp: Date.now()
            };
            
            localStorage.setItem(this.storageKey, JSON.stringify(stateToSave));
        } catch (error) {
            console.error('Error saving state to localStorage:', error);
        }
    }
    
    /**
     * Setup auto-save for state changes
     */
    setupAutoSave() {
        // Debounced save function
        let saveTimeout;
        const debouncedSave = () => {
            clearTimeout(saveTimeout);
            saveTimeout = setTimeout(() => this.saveState(), 500);
        };
        
        // Save on page unload
        window.addEventListener('beforeunload', () => this.saveState());
        
        // Save periodically
        setInterval(() => this.saveState(), 60000); // Every minute
    }
    
    /**
     * Deep merge objects
     */
    deepMerge(target, source) {
        const result = { ...target };
        
        for (const key in source) {
            if (source[key] && typeof source[key] === 'object' && !Array.isArray(source[key])) {
                result[key] = this.deepMerge(target[key] || {}, source[key]);
            } else {
                result[key] = source[key];
            }
        }
        
        return result;
    }
    
    /**
     * Clear all state
     */
    clearState() {
        localStorage.removeItem(this.storageKey);
        this.state = {
            conversations: [],
            suggestions: [],
            analytics: {},
            currentConversation: null,
            sidebarCollapsed: false,
            activeTab: 'conversations',
            searchQuery: '',
            filters: {
                similarity: { min: 0, max: 1 },
                status: 'all',
                dateRange: { start: null, end: null }
            },
            userPreferences: {
                autoRefresh: true,
                refreshInterval: 30000,
                theme: 'light',
                compactView: false
            }
        };
        
        // Notify all listeners
        this.notifyListeners({}, this.state);
    }
    
    /**
     * Update conversations data
     */
    updateConversations(conversations) {
        this.setState({ conversations });
    }
    
    /**
     * Update suggestions data
     */
    updateSuggestions(suggestions) {
        this.setState({ suggestions });
    }
    
    /**
     * Update analytics data
     */
    updateAnalytics(analytics) {
        this.setState({ analytics });
    }
    
    /**
     * Set current conversation
     */
    setCurrentConversation(conversationId) {
        const conversation = this.state.conversations.find(c => c.id === conversationId);
        this.setState({ currentConversation: conversation });
    }
    
    /**
     * Toggle sidebar
     */
    toggleSidebar() {
        this.setState({ sidebarCollapsed: !this.state.sidebarCollapsed });
    }
    
    /**
     * Set active tab
     */
    setActiveTab(tab) {
        this.setState({ activeTab: tab });
    }
    
    /**
     * Update search query
     */
    setSearchQuery(query) {
        this.setState({ searchQuery: query });
    }
    
    /**
     * Update filters
     */
    updateFilters(filterUpdates) {
        this.setState({
            filters: this.deepMerge(this.state.filters, filterUpdates)
        });
    }
    
    /**
     * Update user preferences
     */
    updateUserPreferences(preferenceUpdates) {
        this.setState({
            userPreferences: this.deepMerge(this.state.userPreferences, preferenceUpdates)
        });
    }
    
    /**
     * Remove suggestion from state (after feedback)
     */
    removeSuggestion(fromId, toId) {
        const suggestions = this.state.suggestions.filter(
            s => !(s.from_id === fromId && s.to_id === toId)
        );
        this.setState({ suggestions });
    }
    
    /**
     * Get filtered suggestions based on current filters
     */
    getFilteredSuggestions() {
        const { suggestions, filters } = this.state;
        
        return suggestions.filter(suggestion => {
            // Similarity filter
            if (suggestion.similarity < filters.similarity.min || 
                suggestion.similarity > filters.similarity.max) {
                return false;
            }
            
            // Algorithm filter (if present)
            if (filters.algorithm && suggestion.algorithm && filters.algorithm !== 'all') {
                if (suggestion.algorithm !== filters.algorithm) return false;
            }

            // Status filter
            if (filters.status !== 'all' && suggestion.status !== filters.status) {
                return false;
            }
            
            // Date range filter (if implemented)
            // ... add date filtering logic if needed
            
            return true;
        });
    }
    
    /**
     * Export state for debugging
     */
    exportState() {
        return JSON.stringify(this.state, null, 2);
    }
    
    /**
     * Import state for debugging
     */
    importState(stateJson) {
        try {
            const importedState = JSON.parse(stateJson);
            this.setState(importedState);
            return true;
        } catch (error) {
            console.error('Error importing state:', error);
            return false;
        }
    }
}

// Create global state manager instance
window.stateManager = new StateManager();
