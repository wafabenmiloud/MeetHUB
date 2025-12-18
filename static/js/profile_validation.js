/**
 * Client-side validation and image preview for profile forms
 */
document.addEventListener('DOMContentLoaded', function() {
    // Initialize password strength meter if it exists
    const passwordInput = document.querySelector('input[type="password"]');
    if (passwordInput) {
        initPasswordStrengthMeter(passwordInput);
    }

    // Initialize image preview if it exists
    const imageInput = document.getElementById('profile-picture-upload');
    const imagePreview = document.getElementById('profile-picture-preview');
    
    if (imageInput && imagePreview) {
        initImagePreview(imageInput, imagePreview);
    }
});

/**
 * Initialize password strength meter
 */
function initPasswordStrengthMeter(input) {
    const strengthMeter = document.createElement('div');
    strengthMeter.className = 'password-strength mt-2';
    strengthMeter.innerHTML = `
        <div class="progress" style="height: 5px;">
            <div class="progress-bar" role="progressbar" style="width: 0%;" 
                 aria-valuenow="0" aria-valuemin="0" aria-valuemax="100">
            </div>
        </div>
        <small class="form-text text-muted">Password strength: <span class="strength-text">Weak</span></small>
    `;
    
    input.insertAdjacentElement('afterend', strengthMeter);
    
    input.addEventListener('input', function() {
        const password = this.value;
        const result = checkPasswordStrength(password);
        
        const meter = strengthMeter.querySelector('.progress-bar');
        const text = strengthMeter.querySelector('.strength-text');
        
        meter.style.width = result.score * 25 + '%';
        
        if (result.score < 2) {
            meter.className = 'progress-bar bg-danger';
            text.textContent = 'Weak';
        } else if (result.score < 4) {
            meter.className = 'progress-bar bg-warning';
            text.textContent = 'Moderate';
        } else {
            meter.className = 'progress-bar bg-success';
            text.textContent = 'Strong';
        }
    });
}

/**
 * Check password strength
 * Returns an object with score and feedback
 */
function checkPasswordStrength(password) {
    let score = 0;
    const feedback = [];
    
    // Check length
    if (password.length >= 8) score++;
    if (password.length >= 12) score++;
    
    // Check for numbers
    if (/\d/.test(password)) score++;
    
    // Check for special characters
    if (/[^A-Za-z0-9]/.test(password)) score++;
    
    // Check for both uppercase and lowercase
    if (/[a-z]/.test(password) && /[A-Z]/.test(password)) score++;
    
    // Provide feedback
    if (password.length < 8) {
        feedback.push('Password should be at least 8 characters long');
    }
    
    if (!/\d/.test(password)) {
        feedback.push('Add numbers to make it stronger');
    }
    
    if (!/[^A-Za-z0-9]/.test(password)) {
        feedback.push('Add special characters');
    }
    
    return {
        score: Math.min(score, 4), // Cap at 4 for the progress bar
        feedback: feedback
    };
}

/**
 * Initialize image preview
 */
function initImagePreview(input, previewElement) {
    input.addEventListener('change', function(e) {
        const file = e.target.files[0];
        
        if (!file) {
            return;
        }
        
        // Validate file type
        const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
        if (!validTypes.includes(file.type)) {
            alert('Please upload a valid image file (JPEG, PNG, GIF, or WebP)');
            input.value = '';
            return;
        }
        
        // Validate file size (2MB)
        if (file.size > 2 * 1024 * 1024) {
            alert('Image file is too large. Maximum size is 2MB.');
            input.value = '';
            return;
        }
        
        // Create preview
        const reader = new FileReader();
        
        reader.onload = function(e) {
            previewElement.src = e.target.result;
            
            // Optional: Check image dimensions
            const img = new Image();
            img.onload = function() {
                // You can add dimension validation here if needed
                console.log('Image dimensions:', img.width, 'x', img.height);
            };
            img.src = e.target.result;
        };
        
        reader.readAsDataURL(file);
    });
}

// Make functions available globally for inline handlers
window.previewImage = function(input) {
    const preview = document.getElementById('profile-picture-preview');
    if (preview) {
        if (input.files && input.files[0]) {
            const reader = new FileReader();
            reader.onload = function(e) {
                preview.src = e.target.result;
            };
            reader.readAsDataURL(input.files[0]);
        }
    }
};
