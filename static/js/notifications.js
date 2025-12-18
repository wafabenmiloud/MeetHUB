class NotificationManager {
    constructor(userId) {
        this.userId = userId;
        this.socket = null;
        this.unreadCount = 0;
        this.connect();
    }

    connect() {
        // Use wss:// for production, ws:// for development
        const protocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        const path = `/ws/notifications/${this.userId}/`;
        this.socket = new WebSocket(`${protocol}${window.location.host}${path}`);
        
        this.setupEventHandlers();
    }

    setupEventHandlers() {
        this.socket.onopen = () => {
            console.log('WebSocket connection established');
            this.updateUnreadCount(); // Initial count update
        };
        
        this.socket.onmessage = (e) => {
            const data = JSON.parse(e.data);
            if (data.type === 'notification') {
                this.handleNewNotification(data);
            } else if (data.type === 'unread_count') {
                this.updateBadge(data.count);
            }
        };
        
        this.socket.onclose = (e) => {
            console.log('WebSocket connection closed. Reconnecting...');
            setTimeout(() => this.connect(), 5000);
        };
        
        this.socket.onerror = (err) => {
            console.error('WebSocket error:', err);
        };
    }

    handleNewNotification(notification) {
        // Show toast notification
        this.showToast(notification);
        
        // Update dropdown
        this.addToDropdown(notification);
        
        // Update badge
        this.unreadCount = (notification.is_read ? this.unreadCount : this.unreadCount + 1);
        this.updateBadge(this.unreadCount);
    }

    showToast(notification) {
        if (!('Notification' in window)) return;

        if (Notification.permission === 'granted') {
            new Notification(notification.title, {
                body: notification.message,
                icon: '/static/images/notification-icon.png'
            });
        } else if (Notification.permission !== 'denied') {
            Notification.requestPermission().then(permission => {
                if (permission === 'granted') {
                    new Notification(notification.title, {
                        body: notification.message,
                        icon: '/static/images/notification-icon.png'
                    });
                }
            });
        }

        // Fallback to Bootstrap toast
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${notification.type || 'primary'} border-0`;
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');
        toast.setAttribute('aria-atomic', 'true');
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    <strong>${notification.title}</strong>
                    <p class="mb-0">${notification.message}</p>
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" 
                        data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
        `;
        
        const toastContainer = document.getElementById('toast-container') || (() => {
            const container = document.createElement('div');
            container.id = 'toast-container';
            container.style.position = 'fixed';
            container.style.top = '20px';
            container.style.right = '20px';
            container.style.zIndex = '1100';
            document.body.appendChild(container);
            return container;
        })();
        
        toastContainer.prepend(toast);
        const bsToast = new bootstrap.Toast(toast, { autohide: true, delay: 5000 });
        bsToast.show();
        
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }

    addToDropdown(notification) {
        const dropdown = document.querySelector('.notifications-dropdown .dropdown-menu');
        if (!dropdown) return;

        const newItem = this.createNotificationItem(notification);
        dropdown.insertBefore(newItem, dropdown.firstChild);
        
        // Keep only last 10 items
        while (dropdown.children.length > 10) {
            dropdown.removeChild(dropdown.lastChild);
        }
    }

    createNotificationItem(notification) {
        const item = document.createElement('a');
        item.href = notification.url || '#';
        item.className = `dropdown-item ${notification.is_read ? '' : 'fw-bold'}`;
        item.innerHTML = `
            <div class="d-flex w-100 justify-content-between">
                <span>${notification.title}</span>
                <small class="text-muted" data-time>${new Date(notification.created_at).toLocaleTimeString()}</small>
            </div>
            <small class="text-muted">${notification.message}</small>
        `;
        
        // Mark as read on click
        if (!notification.is_read) {
            item.addEventListener('click', (e) => {
                if (notification.url && notification.url !== '#') {
                    e.preventDefault();
                    this.markAsRead(notification.id, () => {
                        window.location.href = notification.url;
                    });
                }
            });
        }
        
        return item;
    }

    async updateUnreadCount() {
        try {
            const response = await fetch('/api/notifications/unread-count/');
            const data = await response.json();
            this.unreadCount = data.count;
            this.updateBadge(this.unreadCount);
        } catch (error) {
            console.error('Error fetching unread count:', error);
        }
    }

    async markAsRead(notificationId, callback) {
        try {
            const response = await fetch(`/api/notifications/${notificationId}/mark-read/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Content-Type': 'application/json',
                }
            });
            
            if (response.ok) {
                this.unreadCount = Math.max(0, this.unreadCount - 1);
                this.updateBadge(this.unreadCount);
                if (callback) callback();
            }
        } catch (error) {
            console.error('Error marking notification as read:', error);
            if (callback) callback();
        }
    }

    updateBadge(count) {
        const badge = document.getElementById('unread-count');
        if (!badge) return;

        badge.textContent = count;
        badge.style.display = count > 0 ? 'inline-block' : 'none';
    }

    getCSRFToken() {
        return document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
               document.cookie.match(/csrftoken=([^ ;]+)/)?.[1];
    }
}

// Initialize when document is ready
document.addEventListener('DOMContentLoaded', function() {
    const userId = document.body.getAttribute('data-user-id');
    if (userId && userId !== 'None' && 'WebSocket' in window) {
        window.notificationManager = new NotificationManager(userId);
    }
});