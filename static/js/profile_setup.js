let currentStep = 1;
const totalSteps = 4;

document.addEventListener('DOMContentLoaded', function() {
    const imageInput = document.getElementById('profileImage');
    const previewContainer = document.getElementById('imagePreview');
    const clearBtn = document.getElementById('clearImageBtn');
    if (imageInput && previewContainer) {
        imageInput.addEventListener('change', function(event) {
            const file = event.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    previewContainer.innerHTML = `
                        <img src="${e.target.result}" alt="Profile Image">
                        <button type="button" class="clear-image-btn" id="clearImageBtn" title="Remove image">
                            <i class="fas fa-times"></i>
                        </button>
                    `;
                    bindClearButton();
                };
                reader.readAsDataURL(file);
            }
        });
    }
    function bindClearButton() {
        const clearBtn = document.getElementById('clearImageBtn');
        if (clearBtn) {
            clearBtn.addEventListener('click', function(e) {
                e.stopPropagation();
                const imageInput = document.getElementById('profileImage');
                if (imageInput) {
                    imageInput.value = '';
                }
                
                const previewContainer = document.getElementById('imagePreview');
                if (previewContainer) {
                    previewContainer.innerHTML = `
                        <div class="image-placeholder">
                            <i class="fas fa-user-circle"></i>
                            <span>Upload Photo</span>
                        </div>
                        <button type="button" class="clear-image-btn" id="clearImageBtn" style="display: none;" title="Remove image">
                            <i class="fas fa-times"></i>
                        </button>
                    `;
                }
                
                const removeField = document.getElementById('image-clear');
                if (removeField) {
                    removeField.remove();
                }
            });
        }
    }
    
    bindClearButton();
    
    const existingImage = document.querySelector('#imagePreview img');
    const clearBtnExisting = document.getElementById('clearImageBtn');
    if (existingImage && clearBtnExisting) {
        clearBtnExisting.style.display = 'flex';
    }
    
    showStep(currentStep);
    
    const academicStatus = document.getElementById('academicStatus');
    const yearsDroppedGroup = document.getElementById('yearsDroppedGroup');
    
    if (academicStatus) {
        academicStatus.addEventListener('change', function() {
            if (this.value === 'other') {
                yearsDroppedGroup.style.display = 'block';
            } else {
                yearsDroppedGroup.style.display = 'none';
            }
        });
        if (academicStatus.value === 'other') {
            yearsDroppedGroup.style.display = 'block';
        }
    }
    
    const coachingYes = document.getElementById('coachingYes');
    const coachingNo = document.getElementById('coachingNo');
    const coachingDetails = document.getElementById('coachingDetails');
    
    function toggleCoaching() {
        if (coachingYes && coachingYes.checked) {
            coachingDetails.style.display = 'block';
        } else if (coachingNo && coachingNo.checked) {
            coachingDetails.style.display = 'none';
        }
    }
    
    if (coachingYes) {
        coachingYes.addEventListener('change', toggleCoaching);
    }
    if (coachingNo) {
        coachingNo.addEventListener('change', toggleCoaching);
    }
    
    if (coachingYes && coachingYes.checked) {
        coachingDetails.style.display = 'block';
    }
    
    updateSummary();
});

function showStep(step) {
    document.querySelectorAll('.card').forEach(card => {
        card.classList.remove('active');
    });
    const currentCard = document.querySelector(`.card[data-card="${step}"]`);
    if (currentCard) {
        currentCard.classList.add('active');
    }
    
    updateProgress(step);
    
    if (step === 4) {
        updateSummary();
    }
    
    document.querySelector('.card-container').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function nextStep(current) {
    if (!validateStep(current)) {
        return;
    }
    
    const next = current + 1;
    if (next <= totalSteps) {
        currentStep = next;
        showStep(next);
    }
}

function prevStep(current) {
    const prev = current - 1;
    if (prev >= 1) {
        currentStep = prev;
        showStep(prev);
    }
}
function updateProgress(step) {
    const percentage = (step / totalSteps) * 100;
    document.getElementById('progressFill').style.width = percentage + '%';
    
    document.querySelectorAll('.step').forEach(stepEl => {
        const stepNum = parseInt(stepEl.dataset.step);
        stepEl.classList.remove('active', 'completed');
        
        if (stepNum === step) {
            stepEl.classList.add('active');
        } else if (stepNum < step) {
            stepEl.classList.add('completed');
        }
    });
}

function validateStep(step) {
    let isValid = true;
    let errorMessage = '';
    
    if (step === 1) {
        const firstName = document.getElementById('firstName').value.trim();
        const lastName = document.getElementById('lastName').value.trim();
        const contactNo = document.getElementById('contactNo').value.trim();
        
        if (!firstName) {
            isValid = false;
            errorMessage = 'Please enter your first name.';
            document.getElementById('firstName').focus();
        } else if (!lastName) {
            isValid = false;
            errorMessage = 'Please enter your last name.';
            document.getElementById('lastName').focus();
        } else if (!contactNo) {
            isValid = false;
            errorMessage = 'Please enter your contact number.';
            document.getElementById('contactNo').focus();
        } else if (contactNo.length !== 10 || !/^\d+$/.test(contactNo)) {
            isValid = false;
            errorMessage = 'Please enter a valid 10-digit contact number.';
            document.getElementById('contactNo').focus();
        }
    } else if (step === 2) {
        const academicStatus = document.getElementById('academicStatus').value;
        const yearsDropped = document.getElementById('yearsDropped').value.trim();
        const targetExam = document.getElementById('targetExam').value;
        
        if (!academicStatus) {
            isValid = false;
            errorMessage = 'Please select your academic status.';
        } else if (academicStatus === 'other' && !yearsDropped) {
            isValid = false;
            errorMessage = 'Please enter the number of years dropped.';
            document.getElementById('yearsDropped').focus();
        } else if (!targetExam) {
            isValid = false;
            errorMessage = 'Please select your target examination.';
        }
    } else if (step === 3) {
    }
    
    if (!isValid && errorMessage) {
        showError(errorMessage);
    }
    
    return isValid;
}

function showError(message) {
    const existingError = document.querySelector('.error-message');
    if (existingError) {
        existingError.remove();
    }
    
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.innerHTML = `<i class="fas fa-exclamation-circle"></i> ${message}`;
    errorDiv.style.cssText = `
        background: rgba(255, 107, 107, 0.1);
        border: 1px solid rgba(255, 107, 107, 0.2);
        color: #FF6B6B;
        padding: 0.75rem 1rem;
        border-radius: 8px;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
        animation: fadeIn 0.3s ease;
    `;
    
    const cardBody = document.querySelector(`.card[data-card="${currentStep}"] .card-body`);
    if (cardBody) {
        cardBody.prepend(errorDiv);
    }
}

function updateSummary() {
    const summaryContainer = document.getElementById('profileSummary');
    if (!summaryContainer) return;
    
    const firstName = document.getElementById('firstName').value.trim() || 'Not provided';
    const lastName = document.getElementById('lastName').value.trim() || 'Not provided';
    const email = document.getElementById('email').value || 'Not provided';
    const contactNo = document.getElementById('contactNo').value.trim() || 'Not provided';
    const academicStatus = document.getElementById('academicStatus').value || 'Not selected';
    const yearsDropped = document.getElementById('yearsDropped').value.trim() || 'N/A';
    const targetExam = document.getElementById('targetExam').value || 'Not selected';
    const examDate = document.getElementById('examDate').value || 'Not selected';
    
    const coachingYes = document.getElementById('coachingYes');
    const coachingNo = document.getElementById('coachingNo');
    const hasCoaching = coachingYes && coachingYes.checked ? 'Yes' : 'No';
    const coachingName = document.getElementById('coachingName').value || 'N/A';
    const coachingBatch = document.getElementById('coachingBatch').value || 'N/A';
    
    const statusLabels = {
        '11th': '11th',
        '12th': '12th',
        '1st_year_dropper': '1st Year Dropper',
        '2nd_year_dropper': '2nd Year Dropper',
        'other': 'Other'
    };
    
    const examLabels = {
        'jee_2027': 'JEE 2027',
        'jee_2028': 'JEE 2028',
        'neet_2027': 'NEET 2027',
        'neet_2029': 'NEET 2029',
        'other': 'Other'
    };
    
    const coachingLabels = {
        'physicswallah': 'PhysicsWallah',
        'resonance': 'Resonance',
        'allen': 'Allen',
        'akash': 'Akash',
        'unacademy': 'Unacademy'
    };
    
    const batchLabels = {
        'morning': 'Morning Batch',
        'evening': 'Evening Batch'
    };
    
    summaryContainer.innerHTML = `
        <div class="summary-item">
            <span class="summary-label">Full Name</span>
            <span class="summary-value">${firstName} ${lastName}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Email</span>
            <span class="summary-value">${email}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Contact Number</span>
            <span class="summary-value">${contactNo}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Academic Status</span>
            <span class="summary-value">${statusLabels[academicStatus] || academicStatus}${academicStatus === 'other' ? ` (${yearsDropped} years dropped)` : ''}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Target Examination</span>
            <span class="summary-value">${examLabels[targetExam] || targetExam}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Expected Exam Date</span>
            <span class="summary-value">${examDate ? new Date(examDate).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }) : 'Not set'}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Coaching</span>
            <span class="summary-value">${hasCoaching === 'Yes' ? `${coachingLabels[coachingName] || coachingName} (${batchLabels[coachingBatch] || coachingBatch})` : 'No coaching'}</span>
        </div>
    `;
}
function completeProfile() {
    // Validate all steps
    if (!validateStep(1) || !validateStep(2)) {
        return;
    }
    
    // Get CSRF token
    const csrfToken = document.getElementById('csrfToken')?.value || getCookie('csrftoken');
    
    // Create FormData for file upload
    const formData = new FormData();
    
    // Add all text fields
    formData.append('first_name', document.getElementById('firstName').value.trim());
    formData.append('last_name', document.getElementById('lastName').value.trim());
    formData.append('contact_no', document.getElementById('contactNo').value.trim());
    formData.append('academic_status', document.getElementById('academicStatus').value);
    formData.append('years_dropped', document.getElementById('yearsDropped').value.trim());
    formData.append('target_examination', document.getElementById('targetExam').value);
    formData.append('expected_exam_date', document.getElementById('examDate').value);
    formData.append('has_coaching', document.getElementById('coachingYes').checked ? 'yes' : 'no');
    formData.append('coaching_name', document.getElementById('coachingName').value);
    formData.append('coaching_batch', document.getElementById('coachingBatch').value);
    
    // Add image file if selected
    const imageInput = document.getElementById('profileImage');
    if (imageInput && imageInput.files.length > 0) {
        formData.append('image', imageInput.files[0]);
    }
    
    // Send to server using FormData (not JSON)
    fetch('/profile/setup/complete/', {
        method: 'POST',
        headers: {
            'X-CSRFToken': csrfToken
        },
        body: formData  // FormData automatically sets Content-Type: multipart/form-data
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.href = data.redirect_url || '/dashboard/';
        } else {
            showError(data.message || 'An error occurred. Please try again.');
        }
    })
    .catch(error => {
        showError('Network error. Please try again.');
    });
}
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
console.log('%c🚀 MyApp - Profile Setup', 'font-size: 20px; font-weight: bold; color: #6C63FF;');
console.log('%cComplete your profile to get started!', 'font-size: 14px; color: #6B6B8A;');