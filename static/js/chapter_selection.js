let currentStep = 1;
const totalSteps = 5;
let subjectData = [];

document.addEventListener('DOMContentLoaded', function() {
    const dataElement = document.getElementById('subjectData');
    if (dataElement && dataElement.value) {
        try {
            subjectData = JSON.parse(dataElement.value);
            console.log('✅ Subject data loaded:', subjectData.length, 'subjects');
        } catch (e) {
            console.error('Error parsing subject data:', e);
            subjectData = [];
        }
    }
    
    showStep(currentStep);
    renderChapters();
    updateSubjectNames();
    addInstructions();
});

function addInstructions() {
    const welcomeBody = document.querySelector('.welcome-body');
    if (!welcomeBody) return;
    if (welcomeBody.querySelector('.welcome-instructions')) return;
    
    const instructionsDiv = document.createElement('div');
    instructionsDiv.className = 'welcome-instructions';
    instructionsDiv.innerHTML = `
        <div class="instructions-header">
            <i class="fas fa-info-circle"></i>
            <span>How It Works</span>
        </div>
        <div class="instructions-grid">
            <div class="instruction-item">
                <div class="instruction-icon-wrapper">
                    <span class="instruction-icon"></span>
                    <span class="instruction-badge">1x</span>
                </div>
                <div>
                    <h4>Single Click</h4>
                    <p>Mark chapter as <span class="highlight-partial">Partially Completed</span></p>
                </div>
            </div>
            <div class="instruction-item">
                <div class="instruction-icon-wrapper">
                    <span class="instruction-icon"></span>
                    <span class="instruction-badge">2x</span>
                </div>
                <div>
                    <h4>Double Click</h4>
                    <p>Mark chapter as <span class="highlight-completed">Completed</span></p>
                </div>
            </div>
            <div class="instruction-item">
                <div class="instruction-icon-wrapper">
                    <span class="instruction-icon"></span>
                    <span class="instruction-badge">3x</span>
                </div>
                <div>
                    <h4>Triple Click</h4>
                    <p>Reset chapter to <span class="highlight-not-started">Not Started</span></p>
                </div>
            </div>
            <div class="instruction-item">
                <div class="instruction-icon-wrapper">
                    <span class="instruction-icon"></span>
                    <span class="instruction-badge">Skip</span>
                </div>
                <div>
                    <h4>Skip Subject</h4>
                    <p>Mark all chapters as <span class="highlight-not-started">Not Started</span></p>
                </div>
            </div>
        </div>
    `;
    welcomeBody.appendChild(instructionsDiv);
}

function renderChapters() {
    if (!subjectData || subjectData.length === 0) {
        console.warn('No subject data to render');
        return;
    }
    
    subjectData.forEach((subject, index) => {
        const cardNumber = index + 2;
        const container = document.getElementById(`subject-${cardNumber}-chapters`);
        if (!container) return;
        
        container.innerHTML = '';
        subject.chapters.forEach(chapter => {
            const div = document.createElement('div');
            div.className = 'chapter-item';
            div.dataset.chapterId = chapter.id;
            div.dataset.subjectId = subject.id;
            div.dataset.status = chapter.status || 'Not_Started';
            
            let clickTimer = null;
            let clickCount = 0;
            
            div.addEventListener('click', function(e) {
                clickCount++;
                
                if (clickTimer) {
                    clearTimeout(clickTimer);
                    clickTimer = null;
                }
                if (clickCount === 1) {
                    clickTimer = setTimeout(() => {
                        if (this.dataset.status !== 'Partial') {
                            toggleChapterStatus(this, 'Partial');
                        } else {
                            toggleChapterStatus(this, 'Completed');
                        }
                        clickCount = 0;
                    }, 350);
                    
                } else if (clickCount === 2) {
                    clickTimer = setTimeout(() => {
                        if (this.dataset.status !== 'Completed') {
                            toggleChapterStatus(this, 'Completed');
                        } else {
                            toggleChapterStatus(this, 'Not_Started');
                        }
                        clickCount = 0;
                    }, 350);
                    
                } else if (clickCount >= 3) {
                    clearTimeout(clickTimer);
                    clickTimer = null;
                    toggleChapterStatus(this, 'Not_Started');
                    clickCount = 0;
                }
            });
            
            let statusClass = 'status-Not_Started';
            let statusText = 'Not Started';
            let iconClass = 'fa-circle';
            
            if (chapter.status === 'Partial') {
                statusClass = 'status-Partial';
                statusText = 'In Progress';
                iconClass = 'fa-circle-half-stroke';
            } else if (chapter.status === 'Completed') {
                statusClass = 'status-Completed';
                statusText = 'Completed';
                iconClass = 'fa-check-circle';
            }
            
            div.innerHTML = `
                <span class="chapter-name">${chapter.name}</span>
                <span class="chapter-difficulty difficulty-${chapter.difficulty}">${chapter.difficulty}</span>
                <span class="chapter-status ${statusClass}" data-status="${chapter.status || 'Not_Started'}">
                    <i class="fas ${iconClass}"></i>
                    <span class="status-text">${statusText}</span>
                </span>
            `;
            container.appendChild(div);
        });
        
        updateSubjectProgress(cardNumber);
        updateStatusCounter(cardNumber);
    });
}

function updateStatusCounter(cardNumber) {
    const subjectIndex = cardNumber - 2;
    if (subjectIndex < 0 || subjectIndex >= subjectData.length) return;
    
    const subject = subjectData[subjectIndex];
    const total = subject.chapters.length;
    const completed = subject.chapters.filter(c => c.status === 'Completed').length;
    const partial = subject.chapters.filter(c => c.status === 'Partial').length;
    const notStarted = total - completed - partial;
    
    let counterContainer = document.getElementById(`subject-${cardNumber}-counter`);
    
    if (!counterContainer) {
        const header = document.querySelector(`.card[data-card="${cardNumber}"] .subject-header`);
        if (header) {
            let actionsContainer = header.querySelector('.subject-actions');
            if (!actionsContainer) {
                actionsContainer = document.createElement('div');
                actionsContainer.className = 'subject-actions';
                header.appendChild(actionsContainer);
            }
            const skipBtn = header.querySelector('.btn-skip');
            if (skipBtn && !actionsContainer.contains(skipBtn)) {
                actionsContainer.appendChild(skipBtn);
            }
            
            counterContainer = document.createElement('div');
            counterContainer.className = 'status-counter';
            counterContainer.id = `subject-${cardNumber}-counter`;
            actionsContainer.prepend(counterContainer);
        }
    }
    
    if (counterContainer) {
        counterContainer.innerHTML = `
            <span class="counter-completed"><span class="counter-dot">●</span> ${completed}</span>
            <span class="counter-partial"><span class="counter-dot">●</span> ${partial}</span>
            <span class="counter-notstarted"><span class="counter-dot">●</span> ${notStarted}</span>
        `;
    }
}

function toggleChapterStatus(element, newStatus) {
    const chapterId = element.dataset.chapterId;
    const statusSpan = element.querySelector('.chapter-status');
    const statusText = statusSpan.querySelector('.status-text');
    const icon = statusSpan.querySelector('i');
    
    if (newStatus === 'Partial') {
        statusSpan.className = 'chapter-status status-Partial';
        statusSpan.dataset.status = 'Partial';
        icon.className = 'fas fa-circle-half-stroke';
        statusText.textContent = 'In Progress';
        element.dataset.status = 'Partial';
        showToast('📖 Marked as In Progress! Keep going!');
    } else if (newStatus === 'Completed') {
        statusSpan.className = 'chapter-status status-Completed';
        statusSpan.dataset.status = 'Completed';
        icon.className = 'fas fa-check-circle';
        statusText.textContent = 'Completed';
        element.dataset.status = 'Completed';
        showToast('✅ Great job! Chapter completed!');
    } else {
        statusSpan.className = 'chapter-status status-Not_Started';
        statusSpan.dataset.status = 'Not_Started';
        icon.className = 'fas fa-circle';
        statusText.textContent = 'Not Started';
        element.dataset.status = 'Not_Started';
        showToast('🔄 Chapter reset to Not Started');
    }
    
    for (let s of subjectData) {
        for (let c of s.chapters) {
            if (c.id == chapterId) {
                c.status = newStatus;
                break;
            }
        }
    }
    
    const cardNumber = findCardNumberForSubject(chapterId);
    if (cardNumber) {
        updateSubjectProgress(cardNumber);
        updateStatusCounter(cardNumber);
    }
}

function findCardNumberForSubject(chapterId) {
    for (let i = 0; i < subjectData.length; i++) {
        for (let c of subjectData[i].chapters) {
            if (c.id == chapterId) {
                return i + 2;
            }
        }
    }
    return null;
}

function updateSubjectProgress(cardNumber) {
    const subjectIndex = cardNumber - 2;
    if (subjectIndex < 0 || subjectIndex >= subjectData.length) return;
    
    const subject = subjectData[subjectIndex];
    const total = subject.chapters.length;
    const completed = subject.chapters.filter(c => c.status === 'Completed').length;
    const progress = total > 0 ? Math.round((completed / total) * 100) : 0;
    
    const progressBar = document.getElementById(`subject-${cardNumber}-progress`);
    const progressText = document.getElementById(`subject-${cardNumber}-progress-text`);
    
    if (progressBar) {
        progressBar.style.width = `${progress}%`;
        progressBar.style.transition = 'width 0.5s ease';
    }
    if (progressText) {
        progressText.textContent = `${progress}%`;
    }
}

function updateSubjectNames() {
    if (subjectData.length < 3) return;
    
    const subject4 = subjectData[2];
    const nameEl = document.getElementById('subject-4-name');
    const iconEl = document.getElementById('subject-4-icon');
    const subtitleEl = document.getElementById('subject-4-subtitle');
    
    if (nameEl) nameEl.textContent = subject4.name;
    if (iconEl) iconEl.textContent = subject4.icon;
    if (subtitleEl) subtitleEl.textContent = `How much ${subject4.name} have you covered?`;
}

function skipSubject(cardNumber) {
    const subjectIndex = cardNumber - 2;
    if (subjectIndex < 0 || subjectIndex >= subjectData.length) return;
    
    const subject = subjectData[subjectIndex];
    showConfirmModal(
        `Skip ${subject.name}?`,
        `All chapters will be marked as "Not Started". You can always update them later.`,
        function() {
            subject.chapters.forEach(chapter => {
                chapter.status = 'Not_Started';
            });
            
            const container = document.getElementById(`subject-${cardNumber}-chapters`);
            if (container) {
                const chapterItems = container.querySelectorAll('.chapter-item');
                chapterItems.forEach(item => {
                    const statusSpan = item.querySelector('.chapter-status');
                    const icon = statusSpan.querySelector('i');
                    const statusText = statusSpan.querySelector('.status-text');
                    statusSpan.className = 'chapter-status status-Not_Started';
                    statusSpan.dataset.status = 'Not_Started';
                    icon.className = 'fas fa-circle';
                    statusText.textContent = 'Not Started';
                    item.dataset.status = 'Not_Started';
                });
            }
            
            updateSubjectProgress(cardNumber);
            updateStatusCounter(cardNumber);
            showToast(`✨ All ${subject.name} chapters marked as Not Started`);
            nextStep(cardNumber);
        },
        function() {
            console.log('Skip cancelled');
        }
    );
}

function showConfirmModal(title, message, onConfirm, onCancel) {
    const existingModal = document.querySelector('.modal-overlay');
    if (existingModal) existingModal.remove();
    
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.innerHTML = `
        <div class="modal-box">
            <div class="modal-icon">⚠️</div>
            <div class="modal-title">${title}</div>
            <div class="modal-message">${message}</div>
            <div class="modal-actions">
                <button class="btn btn-secondary" id="modalCancel">Cancel</button>
                <button class="btn btn-danger" id="modalConfirm">Skip</button>
            </div>
        </div>
    `;
    
    document.body.appendChild(overlay);
    
    document.getElementById('modalCancel').addEventListener('click', function() {
        overlay.remove();
        if (onCancel) onCancel();
    });
    
    document.getElementById('modalConfirm').addEventListener('click', function() {
        overlay.remove();
        if (onConfirm) onConfirm();
    });
    
    overlay.addEventListener('click', function(e) {
        if (e.target === overlay) {
            overlay.remove();
            if (onCancel) onCancel();
        }
    });
}

function showStep(step) {
    document.querySelectorAll('.card').forEach(card => {
        card.classList.remove('active');
    });
    
    const currentCard = document.querySelector(`.card[data-card="${step}"]`);
    if (currentCard) {
        currentCard.classList.add('active');
    }
    
    updateProgress(step);
    
    if (step === 5) {
        updateCompletionStats();
    }
    
    document.querySelector('.card-container').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function nextStep(current) {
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
    document.getElementById('progressFill').style.width = `${percentage}%`;
    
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

function updateCompletionStats() {
    let totalChapters = 0;
    let completedChapters = 0;
    let partialChapters = 0;
    
    subjectData.forEach(subject => {
        totalChapters += subject.chapters.length;
        completedChapters += subject.chapters.filter(c => c.status === 'Completed').length;
        partialChapters += subject.chapters.filter(c => c.status === 'Partial').length;
    });
    
    document.getElementById('total-chapters').textContent = totalChapters;
    document.getElementById('completed-chapters').textContent = completedChapters;
    document.getElementById('partial-chapters').textContent = partialChapters;
}

function completeSetup() {
    const btn = document.querySelector('.btn-complete');
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';
    
    const progressData = [];
    subjectData.forEach(subject => {
        subject.chapters.forEach(chapter => {
            progressData.push({
                chapter_id: chapter.id,
                status: chapter.status
            });
        });
    });
    
    const csrfToken = document.getElementById('csrfToken').value;
    
    fetch('/chapter/save-all/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken
        },
        body: JSON.stringify({ progress: progressData })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.href = '/dashboard/';
        } else {
            showToast(data.message || 'Error saving progress. Please try again.', 'error');
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-rocket"></i> Go to Dashboard';
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showToast('Network error. Please try again.', 'error');
        btn.disabled = false;
        btn.innerHTML = '<i class="fas fa-rocket"></i> Go to Dashboard';
    });
}

function showToast(message, type = 'success') {
    const existingToast = document.querySelector('.toast-notification');
    if (existingToast) existingToast.remove();
    
    const toast = document.createElement('div');
    toast.className = `toast-notification toast-${type}`;
    
    let icon = 'fa-check-circle';
    if (type === 'error') icon = 'fa-exclamation-circle';
    else if (type === 'warning') icon = 'fa-exclamation-triangle';
    else if (type === 'info') icon = 'fa-info-circle';
    
    toast.innerHTML = `<i class="fas ${icon}"></i> ${message}`;
    toast.style.cssText = `
        position: fixed;
        bottom: 2rem;
        left: 50%;
        transform: translateX(-50%);
        background: ${type === 'error' ? 'rgba(255, 107, 107, 0.95)' : type === 'warning' ? 'rgba(255, 169, 77, 0.95)' : 'rgba(76, 175, 80, 0.95)'};
        color: white;
        padding: 0.75rem 1.5rem;
        border-radius: 8px;
        font-size: 0.9rem;
        font-weight: 500;
        display: flex;
        align-items: center;
        gap: 0.5rem;
        z-index: 9999;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
        animation: fadeIn 0.3s ease;
        max-width: 90%;
    `;
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(-50%) translateY(20px)';
        toast.style.transition = 'all 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

console.log('%c📚 MyApp - Track Your Progress', 'font-size: 20px; font-weight: bold; color: #6C63FF;');
console.log('%cComplete your chapter selection to get started!', 'font-size: 14px; color: #6B6B8A;');
console.log('%c👆 Single click = Partial | 👆👆 Double click = Completed | 👆👆👆 Triple click = Reset', 'font-size: 12px; color: #FFA94D;');