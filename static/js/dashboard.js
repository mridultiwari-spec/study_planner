/* ============================================================
   dashboard.js
   ============================================================ */

(function () {
    const CFG = window.DashboardConfig || {
        hasFullPlan: false,
        hasMood: false,
        totalTasks: 0,
        completedTasks: 0,
        userId: null,
        isAuthenticated: false,
        allDoneToday: false,
    };

    function getCsrfToken() {
        return document.querySelector('input[name="csrfmiddlewaretoken"]')?.value;
    }

    /* ============ LOGOUT MODAL ============ */
    function showLogoutModal() {
        const modal = document.getElementById('logoutModal');
        if (modal) modal.style.display = 'flex';
    }

    function closeLogoutModal() {
        const modal = document.getElementById('logoutModal');
        if (modal) modal.style.display = 'none';
    }

    function confirmLogout() {
        const csrfToken = getCsrfToken();
        const form = document.createElement('form');
        form.method = 'POST';
        form.action = '/logout/';
        const csrfInput = document.createElement('input');
        csrfInput.type = 'hidden';
        csrfInput.name = 'csrfmiddlewaretoken';
        csrfInput.value = csrfToken;
        form.appendChild(csrfInput);
        document.body.appendChild(form);
        form.submit();
    }

    /* ============ TOASTS ============ */
    function showToast(message, type = 'info') {
        const container = document.getElementById('toastContainer') || document.body;
        const toast = document.createElement('div');

        const colors = {
            success: '#4CAF50',
            error: '#FF6B6B',
            warning: '#FFA94D',
            info: '#6C63FF',
        };

        toast.style.cssText = `
            background: ${colors[type] || colors.info};
            color: white;
            padding: 0.75rem 1.5rem;
            border-radius: 8px;
            margin-top: 0.5rem;
            font-size: 0.9rem;
            font-weight: 500;
            box-shadow: 0 10px 40px rgba(0,0,0,0.3);
            animation: slideIn 0.3s ease;
            width: fit-content;
            max-width: 90%;
        `;

        toast.textContent = message;
        container.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(20px) scale(0.95)';
            toast.style.transition = 'all 0.3s ease';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    /* ============ LOADER OVERLAY ============ */
    let loaderInterval = null;

    function showLoader() {
        const overlay = document.getElementById('loaderOverlay');
        if (!overlay) return;
        overlay.style.display = 'flex';
        let progress = 0;
        loaderInterval = setInterval(() => {
            progress += Math.random() * 10;
            if (progress > 90) {
                clearInterval(loaderInterval);
                progress = 90;
            }
            const bar = document.getElementById('loaderProgress');
            if (bar) bar.style.width = progress + '%';
        }, 500);
    }

    function updateLoaderProgress(percent) {
        const progressBar = document.getElementById('loaderProgress');
        if (progressBar) progressBar.style.width = Math.min(percent, 95) + '%';
    }

    function hideLoader() {
        const overlay = document.getElementById('loaderOverlay');
        const progressBar = document.getElementById('loaderProgress');
        if (loaderInterval) {
            clearInterval(loaderInterval);
            loaderInterval = null;
        }
        if (progressBar) progressBar.style.width = '100%';
        setTimeout(() => {
            if (overlay) overlay.style.display = 'none';
            if (progressBar) progressBar.style.width = '0%';
        }, 500);
    }

    /* ============ CELEBRATION MODAL ============ */
    function closeCelebrationModal() {
        const modal = document.getElementById('celebrationModal');
        if (modal) modal.style.display = 'none';
        const container = document.getElementById('confettiContainer');
        if (container) container.innerHTML = '';
        const today = new Date().toDateString();
        if (CFG.userId != null) {
            sessionStorage.setItem('celebrationShown_' + CFG.userId, today);
        }
    }

    function createConfetti() {
        const container = document.getElementById('confettiContainer');
        if (!container) return;

        const colors = ['#FFD700', '#FF6B6B', '#4CAF50', '#6C63FF', '#FFA94D', '#FF6584', '#00D4FF'];
        const shapes = ['■', '●', '▲', '★', '♦', '♥'];

        for (let i = 0; i < 40; i++) {
            const confetti = document.createElement('div');
            confetti.className = 'confetti';
            confetti.textContent = shapes[Math.floor(Math.random() * shapes.length)];
            confetti.style.left = Math.random() * 100 + '%';
            confetti.style.color = colors[Math.floor(Math.random() * colors.length)];
            confetti.style.fontSize = (Math.random() * 12 + 8) + 'px';
            confetti.style.animationDuration = (Math.random() * 3 + 2) + 's';
            confetti.style.animationDelay = (Math.random() * 2) + 's';
            container.appendChild(confetti);
        }
    }

    /* ============ MOOD MODAL ============ */
    let selectedMoodData = {
        mood: null,
        baseHours: null,
        adjustedHours: null,
        originalAdjustedHours: null,
        hoursLeft: null,
        isCapped: false,
        capReason: '',
        moodDisplay: null,
        moodEmoji: null,
        choice: null,
    };

    function showMoodModal() {
        const modal = document.getElementById('moodModal');
        if (modal) {
            modal.style.display = 'flex';
            modal.classList.add('active');
        }
    }

    function closeMoodModal() {
        const modal = document.getElementById('moodModal');
        if (modal) {
            modal.style.display = 'none';
            modal.classList.remove('active');
        }
    }

    function selectMood(element) {
        document.querySelectorAll('.mood-option').forEach((el) => el.classList.remove('selected'));
        element.classList.add('selected');
        const value = element.dataset.value;
        const hidden = document.getElementById('selected_mood');
        if (hidden) hidden.value = value;
        const btn = document.getElementById('saveMoodBtn');
        if (btn) btn.disabled = false;
    }

    function submitMood(event) {
        event.preventDefault();
        const mood = document.getElementById('selected_mood')?.value;
        const csrfToken = getCsrfToken();

        if (!mood) {
            showToast('Please select your energy!', 'warning');
            return;
        }

        const btn = document.getElementById('saveMoodBtn');
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Calculating...';
        btn.disabled = true;

        fetch('/plans/calculate-hours/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify({ mood: mood, energy_level: 3 }),
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.status === 'success') {
                    if (mood === 'NEUTRAL') {
                        saveMoodAndGeneratePlan(
                            mood,
                            data.base_hours,
                            csrfToken,
                            btn,
                            originalText,
                            data.adjusted_hours,
                            data.is_capped,
                            data.cap_reason
                        );
                    } else {
                        selectedMoodData = {
                            mood: mood,
                            baseHours: data.base_hours,
                            adjustedHours: data.adjusted_hours,
                            originalAdjustedHours: data.original_adjusted_hours,
                            hoursLeft: data.hours_left,
                            isCapped: data.is_capped,
                            capReason: data.cap_reason,
                            moodDisplay: data.mood_display,
                            moodEmoji: data.mood_emoji,
                            choice: null,
                        };
                        closeMoodModal();
                        showMoodConfirmation();
                        btn.innerHTML = originalText;
                        btn.disabled = false;
                    }
                } else {
                    showToast('❌ ' + (data.message || 'Something went wrong'), 'error');
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                }
            })
            .catch((error) => {
                console.error('Fetch error:', error);
                showToast('❌ Network error. Please try again.', 'error');
                btn.innerHTML = originalText;
                btn.disabled = false;
            });
    }

    function saveMoodAndGeneratePlan(mood, baseHours, csrfToken, btn, originalText, adjustedHours, isCapped, capReason) {
        showLoader();

        fetch('/plans/save-mood/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify({
                mood: mood,
                energy_level: 3,
                choice: 'keep',
                adjusted_hours: adjustedHours || baseHours,
                base_hours: baseHours,
                is_capped: isCapped || false,
                cap_reason: capReason || '',
            }),
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.status === 'success') {
                    updateLoaderProgress(30);
                    closeMoodModal();
                    return fetch('/plans/generate/', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': csrfToken,
                        },
                        body: JSON.stringify({ use_saved_mood: true }),
                    });
                } else {
                    hideLoader();
                    showToast('❌ ' + data.message, 'error');
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                    throw new Error('Save failed');
                }
            })
            .then((response) => response.json())
            .then((data) => {
                updateLoaderProgress(80);
                if (data.generating) {
                    updateLoaderProgress(100);
                    setTimeout(() => {
                        hideLoader();
                        window.location.reload();
                    }, 800);
                } else if (data.status === 'success' || data.is_complete) {
                    updateLoaderProgress(100);
                    setTimeout(() => {
                        hideLoader();
                        window.location.reload();
                    }, 800);
                } else {
                    hideLoader();
                    showToast('❌ ' + (data.message || 'Something went wrong'), 'error');
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                }
            })
            .catch((error) => {
                console.error('Error:', error);
                hideLoader();
                if (error.message !== 'Save failed') {
                    showToast('❌ Something went wrong.', 'error');
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                }
            });
    }

    /* ============ MOOD CONFIRMATION MODAL ============ */
    function showMoodConfirmation() {
        const data = selectedMoodData;

        function setText(id, value) {
            const el = document.getElementById(id);
            if (el) el.textContent = value;
        }
        function setHTML(id, value) {
            const el = document.getElementById(id);
            if (el) el.innerHTML = value;
        }

        setText('confirmMoodEmoji', data.moodEmoji);
        setText('confirmMoodLabel', data.moodDisplay);
        setText('confirmBaseHours', data.baseHours.toFixed(1));
        setText('confirmAdjustedHours', data.adjustedHours.toFixed(1));
        setText('optionAdjustTitle', data.adjustedHours > data.baseHours ? 'Increase Study Hours 📈' : 'Reduce Study Hours 📉');
        setHTML('optionAdjustDesc', `Study <strong>${data.adjustedHours.toFixed(1)}</strong> hours today`);
        setText('optionAdjustHours', data.adjustedHours.toFixed(1));
        setText('optionKeepTitle', 'Keep Same Hours ⚖️');
        setHTML(
            'optionKeepDesc',
            `Study <strong>${data.baseHours.toFixed(1)}</strong> hours with ${data.adjustedHours > data.baseHours ? 'lighter' : 'normal'} sessions`
        );
        setText('optionKeepHours', data.baseHours.toFixed(1));

        let message = '';
        if (data.adjustedHours > data.baseHours) {
            message = `You're feeling <strong>${data.moodDisplay}</strong>! We recommend increasing your study time to make the most of your energy. 🚀`;
        } else if (data.adjustedHours < data.baseHours) {
            message = `You're feeling <strong>${data.moodDisplay}</strong>. You can reduce your study hours or keep the same time with lighter sessions. 💪`;
        } else {
            message = `You're feeling <strong>${data.moodDisplay}</strong>. Your study hours remain the same.`;
        }
        setHTML('confirmMoodMessage', message);

        document.querySelectorAll('.option-card').forEach((el) => el.classList.remove('selected'));
        const confirmBtn = document.getElementById('confirmChoiceBtn');
        if (confirmBtn) confirmBtn.disabled = true;

        const modal = document.getElementById('moodConfirmationModal');
        if (modal) modal.style.display = 'flex';
    }

    function closeMoodConfirmation() {
        const modal = document.getElementById('moodConfirmationModal');
        if (modal) modal.style.display = 'none';
        selectedMoodData.choice = null;
        document.querySelectorAll('.option-card').forEach((el) => el.classList.remove('selected'));
        const confirmBtn = document.getElementById('confirmChoiceBtn');
        if (confirmBtn) confirmBtn.disabled = true;
    }

    function confirmMoodChoice(choice) {
        document.querySelectorAll('.option-card').forEach((el) => el.classList.remove('selected'));
        const cards = document.querySelectorAll('.option-card');
        if (choice === 'adjust') {
            cards[0]?.classList.add('selected');
        } else {
            cards[1]?.classList.add('selected');
        }
        selectedMoodData.choice = choice;
        const confirmBtn = document.getElementById('confirmChoiceBtn');
        if (confirmBtn) confirmBtn.disabled = false;
    }

    function submitMoodChoice() {
        if (!selectedMoodData.choice) {
            showToast('Please select an option.', 'warning');
            return;
        }

        const csrfToken = getCsrfToken();
        const btn = document.getElementById('confirmChoiceBtn');
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';
        btn.disabled = true;

        showLoader();

        fetch('/plans/save-mood/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify({
                mood: selectedMoodData.mood,
                energy_level: 3,
                choice: selectedMoodData.choice,
                adjusted_hours: selectedMoodData.adjustedHours,
                base_hours: selectedMoodData.baseHours,
                is_capped: selectedMoodData.isCapped || false,
                cap_reason: selectedMoodData.capReason || '',
            }),
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.status === 'success') {
                    updateLoaderProgress(30);
                    closeMoodConfirmation();
                    return fetch('/plans/generate/', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': csrfToken,
                        },
                        body: JSON.stringify({ use_saved_mood: true }),
                    });
                } else {
                    hideLoader();
                    showToast('❌ ' + data.message, 'error');
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                    throw new Error('Save failed');
                }
            })
            .then((response) => response.json())
            .then((data) => {
                updateLoaderProgress(80);
                if (data.generating) {
                    updateLoaderProgress(100);
                    setTimeout(() => {
                        hideLoader();
                        window.location.reload();
                    }, 3000);
                } else if (data.status === 'success' || data.is_complete) {
                    updateLoaderProgress(100);
                    setTimeout(() => {
                        hideLoader();
                        window.location.reload();
                    }, 800);
                } else {
                    hideLoader();
                    showToast('❌ ' + (data.message || 'Something went wrong'), 'error');
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                }
            })
            .catch((error) => {
                console.error('Error:', error);
                hideLoader();
                if (error.message !== 'Save failed') {
                    showToast('❌ Something went wrong.', 'error');
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                }
            });
    }

    /* ============ GENERATE FULL PLAN ============ */
    function generateFullPlan() {
        const csrfToken = getCsrfToken();
        showLoader();

        fetch('/plans/generate/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify({ use_saved_mood: true }),
        })
            .then((response) => response.json())
            .then((data) => {
                updateLoaderProgress(80);
                if (data.generating) {
                    updateLoaderProgress(100);
                    setTimeout(() => {
                        hideLoader();
                        window.location.reload();
                    }, 800);
                } else if (data.status === 'success' || data.is_complete) {
                    updateLoaderProgress(100);
                    setTimeout(() => {
                        hideLoader();
                        window.location.reload();
                    }, 800);
                } else {
                    hideLoader();
                    showToast('❌ ' + (data.message || 'Something went wrong'), 'error');
                }
            })
            .catch((error) => {
                console.error('Error:', error);
                hideLoader();
                showToast('❌ Something went wrong. Please try again.', 'error');
            });
    }

    /* ============ REGENERATE PLAN MODAL ============ */
    let selectedRegenerateReasonType = 'GENERAL';
    let selectedRegenerateReasonNote = '';

    function regeneratePlan() {
        const modal = document.getElementById('regenerateModal');
        if (modal) {
            modal.style.display = 'flex';
            selectedRegenerateReasonType = 'GENERAL';
            selectedRegenerateReasonNote = '';
            document.querySelectorAll('input[name="regen_reason"]').forEach((el) => (el.checked = false));
            document.querySelectorAll('.reason-radio-option').forEach((el) => el.classList.remove('selected'));
        }
    }

    function closeRegenerateModal() {
        const modal = document.getElementById('regenerateModal');
        if (modal) modal.style.display = 'none';
    }

    function selectRegenerateReason(type, inputEl) {
        document.querySelectorAll('.reason-radio-option').forEach((el) => el.classList.remove('selected'));
        if (inputEl) {
            inputEl.closest('.reason-radio-option')?.classList.add('selected');
        }
        selectedRegenerateReasonType = type;
    }

    function confirmRegenerate() {
        if (selectedRegenerateReasonType === 'CHANGE_ENERGY') {
            closeRegenerateModal();
            showMoodModal();
            return;
        }

        showLoader();

        const csrfToken = getCsrfToken();
        const requestBody = {
            reason_type: selectedRegenerateReasonType,
            reason: selectedRegenerateReasonNote || '',
        };

        fetch('/plans/regenerate/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify(requestBody),
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.generating) {
                    closeRegenerateModal();
                    showToast('⏳ Plan regeneration started in background. You will be notified when ready!', 'info');
                    setTimeout(() => hideLoader(), 3000);
                } else if (data.status === 'success') {
                    hideLoader();
                    showToast('✅ Plan regenerated successfully!', 'success');
                    closeRegenerateModal();
                    setTimeout(() => window.location.reload(), 800);
                } else {
                    hideLoader();
                    showToast('❌ ' + (data.message || 'Something went wrong'), 'error');
                }
            })
            .catch((error) => {
                hideLoader();
                console.error('Error:', error);
                showToast('❌ Something went wrong. Please try again.', 'error');
            });
    }

    /* ============ PLAN GENERATION POLLING ============ */
    let toastShown = false;
    let pollInterval = null;
    let stopPolling = false;

    function pollPlanStatus() {
        if (stopPolling) {
            if (pollInterval) {
                clearInterval(pollInterval);
                pollInterval = null;
            }
            return;
        }

        fetch('/api/plan-generation-status/', { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
            .then((response) => response.json())
            .then((data) => {
                const notifiedKey = 'planNotified_' + data.plan_id;

                if (data.generation_status === 'IDLE') {
                    stopPolling = true;
                    if (pollInterval) {
                        clearInterval(pollInterval);
                        pollInterval = null;
                    }
                    return;
                }

                if (data.generation_status === 'GENERATING') {
                    return;
                }

                if (data.generation_status === 'COMPLETED') {
                    const alreadyNotified = sessionStorage.getItem(notifiedKey);
                    if (data.show_toast && data.message && !toastShown && !alreadyNotified) {
                        toastShown = true;
                        sessionStorage.setItem(notifiedKey, '1');
                        showToast(data.message, 'success');
                        setTimeout(() => window.location.reload(), 3000);
                    }
                    stopPolling = true;
                    if (pollInterval) {
                        clearInterval(pollInterval);
                        pollInterval = null;
                    }
                    return;
                }

                if (data.generation_status === 'FAILED') {
                    if (!toastShown) {
                        toastShown = true;
                        showToast('❌ Plan generation failed. Please try again.', 'error');
                    }
                    stopPolling = true;
                    if (pollInterval) {
                        clearInterval(pollInterval);
                        pollInterval = null;
                    }
                }
            })
            .catch((error) => console.error('Plan status poll error:', error));
    }

    /* ============================================================
       PRACTICE MODE FUNCTIONS
       ============================================================ */
    let practiceTimerInterval = null;
    let practiceCountdown = 10;
    let practiceTimerStarted = false;

    function showPracticeModeModal() {
        const modal = document.getElementById('practiceModeModal');
        if (!modal) return;
        
        practiceCountdown = 10;
        practiceTimerStarted = false;
        const countdownEl = document.getElementById('practiceCountdown');
        if (countdownEl) {
            countdownEl.textContent = '10';
            countdownEl.className = '';
        }
        
        modal.style.display = 'flex';
        
        setTimeout(() => {
            if (!practiceTimerStarted) {
                practiceTimerStarted = true;
                startPracticeTimer();
            }
        }, 1000);
    }

    function closePracticeModal() {
        const modal = document.getElementById('practiceModeModal');
        if (modal) {
            modal.style.display = 'none';
        }
        if (practiceTimerInterval) {
            clearInterval(practiceTimerInterval);
            practiceTimerInterval = null;
        }
        practiceTimerStarted = false;
    }

    function startPracticeMode() {
        closePracticeModal();
        
        const csrfToken = getCsrfToken();
        showLoader();
        
        fetch('/api/practice/start/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify({}),
        })
        .then((response) => response.json())
        .then((data) => {
            hideLoader();
            if (data.status === 'success') {
                showToast('🎯 Practice session started! Keep going!', 'success');
                setTimeout(() => window.location.reload(), 1500);
            } else {
                showToast('❌ ' + (data.message || 'Something went wrong'), 'error');
            }
        })
        .catch((error) => {
            console.error('Practice mode error:', error);
            hideLoader();
            showToast('❌ Something went wrong. Please try again.', 'error');
        });
    }

    function startPracticeTimer() {
        if (practiceTimerInterval) {
            clearInterval(practiceTimerInterval);
        }
        
        const countdownEl = document.getElementById('practiceCountdown');
        
        practiceTimerInterval = setInterval(() => {
            practiceCountdown -= 1;
            
            if (countdownEl) {
                countdownEl.textContent = practiceCountdown;
                if (practiceCountdown <= 3) {
                    countdownEl.className = 'danger';
                } else if (practiceCountdown <= 5) {
                    countdownEl.className = 'warning';
                }
            }
            
            if (practiceCountdown <= 0) {
                clearInterval(practiceTimerInterval);
                practiceTimerInterval = null;
                closePracticeModal();
                showToast('🧘 Take a break! You deserve it.', 'info');
            }
        }, 1000);
    }

    /* ============================================================
       EXTRA REVISION FUNCTIONS
       ============================================================ */
    function maybeOfferExtraRevision() {
        if (!CFG.allDoneToday) return;
        
        fetch('/api/revision/check-extra/', { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
            .then((response) => response.json())
            .then((data) => {
                if (data.status === 'success') {
                    if (data.show_practice) {
                        // All done - show practice mode
                        showPracticeModeModal();
                    } else if (data.available) {
                        // Extra revision available
                        handleExtraRevisionCheckResponse(data);
                    } else if (data.already_added) {
                        showToast('📚 You already added an extra revision today! Take a break!', 'info');
                        showPracticeModeModal();
                    } else if (data.no_fit) {
                        showToast(`🧘 Not enough time left for revision (${data.hours_left}h left). Take a break!`, 'info');
                        showPracticeModeModal();
                    } else if (data.no_upcoming) {
                        showToast('📚 No upcoming revisions available. Great work!', 'success');
                        showPracticeModeModal();
                    } else {
                        // Fallback - show practice mode
                        showPracticeModeModal();
                    }
                }
            })
            .catch((error) => console.error('Extra revision check error:', error));
    }

    function handleExtraRevisionCheckResponse(data) {
        if (!data || data.status !== 'success' || !data.available) return;

        const modal = document.getElementById('extraRevisionModal');
        if (!modal) return;

        const fitBlock = document.getElementById('extraRevisionFitMessage');
        const noFitBlock = document.getElementById('extraRevisionNoFitMessage');
        const actions = document.getElementById('extraRevisionActions');
        const noFitActions = document.getElementById('extraRevisionNoFitActions');

        if (data.fits) {
            document.getElementById('extraRevisionHoursLeft').textContent = data.hours_left;
            document.getElementById('extraRevisionChapterName').textContent = data.revision.chapter_name;
            document.getElementById('extraRevisionSubjectName').textContent = data.revision.subject_name;
            document.getElementById('extraRevisionNumber').textContent = data.revision.revision_number;
            document.getElementById('extraRevisionHoursNeeded').textContent = data.revision.estimated_hours;
            fitBlock.style.display = 'block';
            noFitBlock.style.display = 'none';
            actions.style.display = 'flex';
            noFitActions.style.display = 'none';
        } else {
            document.getElementById('extraRevisionChapterNameNoFit').textContent = data.revision.chapter_name;
            document.getElementById('extraRevisionHoursNeededNoFit').textContent = data.revision.estimated_hours;
            document.getElementById('extraRevisionHoursLeftNoFit').textContent = data.hours_left;
            fitBlock.style.display = 'none';
            noFitBlock.style.display = 'block';
            actions.style.display = 'none';
            noFitActions.style.display = 'flex';
        }
        modal.style.display = 'flex';
    }

    function closeExtraRevisionModal() {
        const modal = document.getElementById('extraRevisionModal');
        if (modal) modal.style.display = 'none';
    }

    function declineExtraRevision() {
        closeExtraRevisionModal();
        showToast('📚 Take a break! Revisions available for another day.', 'info');
    }

    function confirmAddExtraRevision() {
        const csrfToken = getCsrfToken();
        const btn = document.getElementById('confirmExtraRevisionBtn');
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Adding...';
        btn.disabled = true;
        showLoader();

        fetch('/api/revision/add-extra/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
            body: JSON.stringify({}),
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.status === 'success') {
                    showToast('✅ ' + data.message, 'success');
                    closeExtraRevisionModal();
                    setTimeout(() => window.location.reload(), 800);
                } else {
                    hideLoader();
                    showToast('❌ ' + (data.message || 'Something went wrong'), 'error');
                    btn.innerHTML = originalText;
                    btn.disabled = false;
                    closeExtraRevisionModal();
                }
            })
            .catch((error) => {
                console.error('Add extra revision error:', error);
                hideLoader();
                showToast('❌ Something went wrong.', 'error');
                btn.innerHTML = originalText;
                btn.disabled = false;
            });
    }

    /* ============ EXPOSE GLOBALS ============ */
    window.showLogoutModal = showLogoutModal;
    window.closeLogoutModal = closeLogoutModal;
    window.confirmLogout = confirmLogout;
    window.showToast = showToast;
    window.closeCelebrationModal = closeCelebrationModal;
    window.showMoodModal = showMoodModal;
    window.closeMoodModal = closeMoodModal;
    window.selectMood = selectMood;
    window.submitMood = submitMood;
    window.closeMoodConfirmation = closeMoodConfirmation;
    window.confirmMoodChoice = confirmMoodChoice;
    window.submitMoodChoice = submitMoodChoice;
    window.generateFullPlan = generateFullPlan;
    window.regeneratePlan = regeneratePlan;
    window.closeRegenerateModal = closeRegenerateModal;
    window.selectRegenerateReason = selectRegenerateReason;
    window.confirmRegenerate = confirmRegenerate;
    window.confirmAddExtraRevision = confirmAddExtraRevision;
    window.declineExtraRevision = declineExtraRevision;
    window.showPracticeModeModal = showPracticeModeModal;
    window.closePracticeModal = closePracticeModal;
    window.startPracticeMode = startPracticeMode;

    /* ============ WIRE UP EVENT LISTENERS ============ */
    document.addEventListener('DOMContentLoaded', function () {
        document.getElementById('logoutModal')?.addEventListener('click', function (e) {
            if (e.target === this) closeLogoutModal();
        });

        document.getElementById('celebrationModal')?.addEventListener('click', function (e) {
            if (e.target === this) closeCelebrationModal();
        });

        document.getElementById('extraRevisionModal')?.addEventListener('click', function (e) {
            if (e.target === this) closeExtraRevisionModal();
        });

        document.getElementById('practiceModeModal')?.addEventListener('click', function(e) {
            if (e.target === this) closePracticeModal();
        });

        document.getElementById('moodModal')?.addEventListener('click', function (e) {
            if (e.target === this) closeMoodModal();
        });

        document.getElementById('moodConfirmationModal')?.addEventListener('click', function (e) {
            if (e.target === this) closeMoodConfirmation();
        });

        document.getElementById('regenerateModal')?.addEventListener('click', function (e) {
            if (e.target === this) closeRegenerateModal();
        });

        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') {
                closeMoodModal();
                closeMoodConfirmation();
                closeRegenerateModal();
                closeLogoutModal();
                closeCelebrationModal();
                closeExtraRevisionModal();
                closePracticeModal();
            }
        });

        // Check for extra revision offer when all tasks are done
        if (CFG.allDoneToday) {
            setTimeout(maybeOfferExtraRevision, 1800);
        }

        // Celebration modal auto-show on full completion
        if (CFG.hasFullPlan && CFG.totalTasks > 0 && CFG.completedTasks === CFG.totalTasks) {
            const today = new Date().toDateString();
            const lastShown = CFG.userId != null ? sessionStorage.getItem('celebrationShown_' + CFG.userId) : null;

            if (lastShown !== today) {
                setTimeout(function () {
                    const modal = document.getElementById('celebrationModal');
                    if (modal) {
                        modal.style.display = 'flex';
                        createConfetti();
                    }
                }, 800);
            }
        }

        // Auto-open mood modal if no mood and no plan yet
        if (!CFG.hasMood && !CFG.hasFullPlan) {
            setTimeout(function () {
                showMoodModal();
            }, 500);
        }

        // Plan generation polling
        if (CFG.isAuthenticated) {
            pollInterval = setInterval(pollPlanStatus, 8000);
            setTimeout(pollPlanStatus, 1000);

            window.addEventListener('beforeunload', function () {
                if (pollInterval) {
                    clearInterval(pollInterval);
                    pollInterval = null;
                }
            });

            document.addEventListener('visibilitychange', function () {
                if (!document.hidden && !stopPolling) {
                    pollPlanStatus();
                }
            });
        }

        console.log('%c🚀 MyApp - Dashboard', 'font-size: 20px; font-weight: bold; color: #6C63FF;');
        console.log('%cWelcome to your dashboard!', 'font-size: 14px; color: #6B6B8A;');
    });
})();