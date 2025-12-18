class NotificationManager {
    constructor(userId) {
        this.userId = userId;
        this.socket = null;
        this.connect();
    }

    connect() {
        // Use wss:// for production, ws:// for development
        const protocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        const host = window.location.host;
        const path = `/ws/notifications/${this.userId}/`;
        
        this.socket = new WebSocket(`${protocol}${host}${path}`);
        
        this.socket.onopen = () => {
            console.log('WebSocket connection established');
        };
        
        this.socket.onmessage = (e) => {
            const data = JSON.parse(e.data);
            this.showNotification(data);
            this.updateNotificationBadge();
        };
        
        this.socket.onclose = (e) => {
            console.log('WebSocket connection closed. Reconnecting...');
            // Reconnect after 5 seconds
            setTimeout(() => this.connect(), 5000);
        };
        
        this.socket.onerror = (err) => {
            console.error('WebSocket error:', err);
        };
    }

    showNotification(data) {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `alert alert-${data.type} alert-dismissible fade show`;
        notification.role = 'alert';
        notification.innerHTML = `
            <strong>${data.title}</strong>
            <p class="mb-0">${data.message}</p>
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
        `;
        
        // Add to notification container
        const container = document.getElementById('notification-container');
        if (container) {
            container.prepend(notification);
        }
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }

    updateNotificationBadge() {
        const badge = document.getElementById('notification-badge');
        if (badge) {
            const count = parseInt(badge.textContent) || 0;
            badge.textContent = count + 1;
            badge.style.display = 'inline-block';
        }
    }
}

// Initialize when document is ready
document.addEventListener('DOMContentLoaded', function() {
    const userId = document.body.getAttribute('data-user-id');
    if (userId && userId !== 'None') {
        window.notificationManager = new NotificationManager(userId);
    }
});