// ============================================================
// PROFILE IMAGE PREVIEW
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    const imageInput = document.getElementById('profile-image-input');
    const previewContainer = document.getElementById('imagePreview');
    
    if (imageInput && previewContainer) {
        imageInput.addEventListener('change', function(event) {
            const file = event.target.files[0];
            
            if (file) {
                // Validate file type
                const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
                if (!validTypes.includes(file.type)) {
                    alert('Please upload a valid image file (JPG, PNG, GIF, WEBP).');
                    this.value = '';
                    return;
                }
                
                // Validate file size (max 5MB)
                const maxSize = 5 * 1024 * 1024; // 5MB in bytes
                if (file.size > maxSize) {
                    alert('Image size should be less than 5MB.');
                    this.value = '';
                    return;
                }
                
                // Preview the image
                const reader = new FileReader();
                reader.onload = function(e) {
                    previewContainer.innerHTML = `
                        <img src="${e.target.result}" alt="Profile Image">
                        <button type="button" class="clear-image-btn" title="Remove image">
                            <i class="fas fa-times-circle"></i>
                        </button>
                    `;
                    
                    // Add clear button functionality
                    const clearBtn = previewContainer.querySelector('.clear-image-btn');
                    if (clearBtn) {
                        clearBtn.addEventListener('click', function() {
                            // Clear the file input
                            imageInput.value = '';
                            
                            // Reset preview to placeholder
                            const currentImage = previewContainer.querySelector('img');
                            if (currentImage) {
                                previewContainer.innerHTML = `
                                    <div class="image-placeholder">
                                        <i class="fas fa-user-circle"></i>
                                        <span>No Image</span>
                                    </div>
                                `;
                            }
                            
                            // If there was a previously uploaded image, we need to handle it
                            // Add a hidden input to indicate image should be removed
                            let removeField = document.getElementById('image-clear');
                            if (!removeField) {
                                removeField = document.createElement('input');
                                removeField.type = 'hidden';
                                removeField.name = 'image-clear';
                                removeField.id = 'image-clear';
                                removeField.value = 'true';
                                document.querySelector('.profile-form').appendChild(removeField);
                            } else {
                                removeField.value = 'true';
                            }
                        });
                    }
                };
                reader.readAsDataURL(file);
            }
        });
    }
});
// ============================================================
// AUTO-DISMISS MESSAGES
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.alert').forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            alert.style.transition = 'all 0.3s ease';
            setTimeout(() => {
                alert.remove();
            }, 300);
        }, 5000);
    });
});

// ============================================================
// CONFIRM BEFORE LEAVING UNSAVED CHANGES
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    const form = document.querySelector('.profile-form');
    let formChanged = false;
    
    if (form) {
        // Track form changes
        form.querySelectorAll('input, select, textarea').forEach(element => {
            element.addEventListener('change', function() {
                formChanged = true;
            });
        });
        
        // Reset flag on form submit
        form.addEventListener('submit', function() {
            formChanged = false;
        });
        
        // Warn before leaving with unsaved changes
        window.addEventListener('beforeunload', function(e) {
            if (formChanged) {
                e.preventDefault();
                e.returnValue = 'You have unsaved changes. Are you sure you want to leave?';
                return e.returnValue;
            }
        });
    }
});
document.addEventListener('DOMContentLoaded', function() {
    const examDateInput = document.querySelector('input[name="expected_exam_date"]');
    
    if (examDateInput) {
        // Set min date to today
        const today = new Date();
        const year = today.getFullYear();
        const month = String(today.getMonth() + 1).padStart(2, '0');
        const day = String(today.getDate()).padStart(2, '0');
        const todayStr = `${year}-${month}-${day}`;
        
        examDateInput.setAttribute('min', todayStr);
        
        // Add validation on change
        examDateInput.addEventListener('change', function() {
            const selectedDate = new Date(this.value);
            const todayDate = new Date();
            todayDate.setHours(0, 0, 0, 0);
            
            if (selectedDate < todayDate) {
                alert('Please select a future date for your expected exam date.');
                this.value = '';
                this.focus();
            }
        });
    }
});
// ============================================================
// CONSOLE MESSAGE
// ============================================================
console.log('%c📸 MyApp - Profile', 'font-size: 20px; font-weight: bold; color: #6C63FF;');
console.log('%cManage your profile information', 'font-size: 14px; color: #6B6B8A;');