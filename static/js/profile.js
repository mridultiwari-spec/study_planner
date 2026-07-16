
document.addEventListener('DOMContentLoaded', function() {
    initializeMessageSystem();
    initializeProfileAnimations();
    initializeImagePreview();
    initializeFormProtection();
    initializeDateValidation();
    initializeConsoleMessage();
    adjustLayoutForViewport();
    
    window.addEventListener('resize', debounce(adjustLayoutForViewport, 250));
});

function adjustLayoutForViewport() {
    const mainContent = document.querySelector('.main-content');
    const header = document.querySelector('.main-header');
    const messages = document.querySelector('.messages-container');
    const profileLayout = document.querySelector('.profile-layout');
    
    if (!mainContent || !header || !profileLayout) return;
    
    const viewportHeight = window.innerHeight;
    const headerHeight = header.offsetHeight;
    const messagesHeight = messages && messages.children.length > 0 ? messages.offsetHeight : 0;
    const mainPadding = 40;
    
    const root = document.documentElement;
    root.style.setProperty('--header-height', `${headerHeight}px`);
    root.style.setProperty('--messages-height', `${messagesHeight}px`);
    
    const availableHeight = viewportHeight - headerHeight - messagesHeight - mainPadding;
    if (profileLayout) {
        profileLayout.style.maxHeight = `${availableHeight}px`;
    }
}
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function initializeMessageSystem() {
    const alerts = document.querySelectorAll('.alert');
    
    alerts.forEach(alert => {
        const dismissTimer = setTimeout(() => {
            dismissAlert(alert);
        }, 5000);
        
        alert.dataset.timer = dismissTimer;
        
        const closeBtn = alert.querySelector('.alert-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => {
                clearTimeout(alert.dataset.timer);
                dismissAlert(alert);
            });
        }
    });
}

function dismissAlert(alert) {
    alert.style.opacity = '0';
    alert.style.transform = 'translateY(-10px)';
    alert.style.transition = 'all 0.3s ease';
    
    setTimeout(() => {
        if (alert.parentElement) {
            alert.remove();
            adjustLayoutForViewport();
        }
    }, 300);
}

function initializeProfileAnimations() {
    const cards = document.querySelectorAll('.detail-card');
    
    cards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(10px)';
        card.style.transition = `all 0.4s cubic-bezier(0.4, 0, 0.2, 1) ${index * 0.08}s`;
        
        setTimeout(() => {
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, 100);
    });
    
    const headerCard = document.querySelector('.profile-header-card');
    if (headerCard) {
        headerCard.style.opacity = '0';
        headerCard.style.transform = 'translateY(10px)';
        headerCard.style.transition = 'all 0.5s cubic-bezier(0.4, 0, 0.2, 1)';
        
        setTimeout(() => {
            headerCard.style.opacity = '1';
            headerCard.style.transform = 'translateY(0)';
        }, 50);
    }
}

function initializeImagePreview() {
    const imageInput = document.getElementById('profile-image-input');
    const previewContainer = document.getElementById('imagePreview');
    
    if (!imageInput || !previewContainer) return;
    
    imageInput.addEventListener('change', function(event) {
        const file = event.target.files[0];
        
        if (!file) return;
        
        const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
        if (!validTypes.includes(file.type)) {
            showNotification('Please upload a valid image file (JPG, PNG, GIF, WEBP).', 'error');
            this.value = '';
            return;
        }
        
        const maxSize = 5 * 1024 * 1024;
        if (file.size > maxSize) {
            showNotification('Image size should be less than 5MB.', 'error');
            this.value = '';
            return;
        }
        
        const reader = new FileReader();
        reader.onload = function(e) {
            previewContainer.innerHTML = `
                <img src="${e.target.result}" alt="Profile Image" class="preview-image">
                <button type="button" class="clear-image-btn" title="Remove image">
                    <i class="fas fa-times-circle"></i>
                </button>
            `;
            
            const previewImage = previewContainer.querySelector('.preview-image');
            if (previewImage) {
                previewImage.style.animation = 'fadeInScale 0.3s ease-out';
            }
            
            const clearBtn = previewContainer.querySelector('.clear-image-btn');
            if (clearBtn) {
                clearBtn.addEventListener('click', () => clearImagePreview(imageInput, previewContainer));
            }
        };
        reader.readAsDataURL(file);
    });
}

function clearImagePreview(imageInput, previewContainer) {
    imageInput.value = '';
    
    previewContainer.innerHTML = `
        <div class="image-placeholder">
            <i class="fas fa-user-circle"></i>
            <span>No Image</span>
        </div>
    `;
    
    let removeField = document.getElementById('image-clear');
    if (!removeField) {
        removeField = document.createElement('input');
        removeField.type = 'hidden';
        removeField.name = 'image-clear';
        removeField.id = 'image-clear';
        removeField.value = 'true';
        
        const form = document.querySelector('.profile-form');
        if (form) {
            form.appendChild(removeField);
        }
    } else {
        removeField.value = 'true';
    }
}

function initializeFormProtection() {
    const form = document.querySelector('.profile-form');
    if (!form) return;
    
    let formChanged = false;
    
    const formElements = form.querySelectorAll('input, select, textarea');
    formElements.forEach(element => {
        element.addEventListener('change', () => {
            formChanged = true;
        });
        
        element.addEventListener('input', () => {
            formChanged = true;
        });
    });
    
    form.addEventListener('submit', () => {
        formChanged = false;
    });
    
    window.addEventListener('beforeunload', (e) => {
        if (formChanged) {
            e.preventDefault();
            e.returnValue = 'You have unsaved changes. Are you sure you want to leave?';
            return e.returnValue;
        }
    });
}

function initializeDateValidation() {
    const examDateInput = document.querySelector('input[name="expected_exam_date"]');
    if (!examDateInput) return;
    
    const today = new Date();
    const year = today.getFullYear();
    const month = String(today.getMonth() + 1).padStart(2, '0');
    const day = String(today.getDate()).padStart(2, '0');
    const todayStr = `${year}-${month}-${day}`;
    
    examDateInput.setAttribute('min', todayStr);
    
    examDateInput.addEventListener('change', function() {
        const selectedDate = new Date(this.value);
        const todayDate = new Date();
        todayDate.setHours(0, 0, 0, 0);
        
        if (selectedDate < todayDate) {
            showNotification('Please select a future date for your expected exam date.', 'error');
            this.value = '';
            this.focus();
        }
    });
}

function showNotification(message, type = 'info') {
    const messagesContainer = document.querySelector('.messages-container');
    if (!messagesContainer) return;
    
    const icons = {
        success: 'check-circle',
        error: 'exclamation-circle',
        info: 'info-circle'
    };
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${type}`;
    alert.innerHTML = `
        <i class="fas fa-${icons[type] || icons.info}"></i>
        <span>${message}</span>
        <button class="alert-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    messagesContainer.appendChild(alert);
    
    adjustLayoutForViewport();
    
    setTimeout(() => {
        if (alert.parentElement) {
            dismissAlert(alert);
        }
    }, 5000);
}

const styleSheet = document.createElement('style');
styleSheet.textContent = `
    @keyframes fadeInScale {
        from {
            opacity: 0;
            transform: scale(0.8);
        }
        to {
            opacity: 1;
            transform: scale(1);
        }
    }
    
    .preview-image {
        width: 85px;
        height: 85px;
        border-radius: 50%;
        object-fit: cover;
        border: 3px solid rgba(108, 99, 255, 0.3);
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.3);
    }
    
    .clear-image-btn {
        position: absolute;
        top: -5px;
        right: -5px;
        background: var(--error, #FF6B6B);
        color: white;
        border: none;
        border-radius: 50%;
        width: 22px;
        height: 22px;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        font-size: 0.8rem;
        transition: all 0.2s ease;
    }
    
    .clear-image-btn:hover {
        transform: scale(1.1);
    }
    
    .image-placeholder {
        width: 85px;
        height: 85px;
        border-radius: 50%;
        background: linear-gradient(135deg, #6C63FF 0%, #FF6584 100%);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        color: white;
        font-size: 0.7rem;
        gap: 0.3rem;
    }
    
    .image-placeholder i {
        font-size: 1.8rem;
    }
    
    .status-dot {
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% {
            opacity: 1;
        }
        50% {
            opacity: 0.5;
        }
    }
`;
document.head.appendChild(styleSheet);

function initializeConsoleMessage() {
    console.log('%c📸 MyApp - Profile Page (Non-Scrollable)', 'font-size: 20px; font-weight: bold; color: #6C63FF;');
    console.log('%cProfile management interface loaded successfully', 'font-size: 14px; color: #6B6B8A;');
    console.log('%c✨ Optimized for single viewport display', 'font-size: 12px; color: #FF6584;');
}