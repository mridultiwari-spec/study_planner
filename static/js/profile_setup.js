let currentStep = 1;
const totalSteps = 4;

document.addEventListener("DOMContentLoaded", function () {
  const scheduleInput = document.getElementById("coachingScheduleImage");
  const schedulePreview = document.getElementById("schedulePreview");
  const clearScheduleBtn = document.getElementById("clearScheduleBtn");

  if (scheduleInput && schedulePreview) {
    scheduleInput.addEventListener("change", function (event) {
      const file = event.target.files[0];
      if (file) {
        const reader = new FileReader();
        reader.onload = function (e) {
          schedulePreview.innerHTML = `
                    <img src="${e.target.result}" alt="Coaching Schedule" id="schedulePreviewImage">
                `;
          if (clearScheduleBtn) {
            clearScheduleBtn.style.display = "flex";
          }
        };
        reader.readAsDataURL(file);
      }
    });
  }

  function bindClearScheduleButton() {
    if (clearScheduleBtn) {
      clearScheduleBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        if (scheduleInput) {
          scheduleInput.value = "";
        }
        if (schedulePreview) {
          schedulePreview.innerHTML = `
                    <div class="schedule-placeholder">
                        <i class="fas fa-calendar-alt"></i>
                        <span>Upload Schedule</span>
                    </div>
                `;
        }
        clearScheduleBtn.style.display = "none";
      });
    }
  }

  bindClearScheduleButton();

  if (document.querySelector("#schedulePreview img") && clearScheduleBtn) {
    clearScheduleBtn.style.display = "flex";
  }

  const imageInput = document.getElementById("profileImage");
  const previewContainer = document.getElementById("imagePreview");
  const clearBtn = document.getElementById("clearImageBtn");

  if (imageInput && previewContainer) {
    imageInput.addEventListener("change", function (event) {
      const file = event.target.files[0];
      if (file) {
        const reader = new FileReader();
        reader.onload = function (e) {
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
    const clearBtn = document.getElementById("clearImageBtn");
    if (clearBtn) {
      clearBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        const imageInput = document.getElementById("profileImage");
        if (imageInput) {
          imageInput.value = "";
        }

        const previewContainer = document.getElementById("imagePreview");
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

        const removeField = document.getElementById("image-clear");
        if (removeField) {
          removeField.remove();
        }
      });
    }
  }

  bindClearButton();

  const existingImage = document.querySelector("#imagePreview img");
  const clearBtnExisting = document.getElementById("clearImageBtn");
  if (existingImage && clearBtnExisting) {
    clearBtnExisting.style.display = "flex";
  }

  showStep(currentStep);

  const targetExamSelect = document.getElementById("targetExam");
  const examDateInput = document.getElementById("examDate");
  const dateHint = document.getElementById("dateHint");

  function updateExamDateConstraints() {
    const selectedExam = targetExamSelect.value;
    const today = new Date();
    const currentYear = today.getFullYear();

    let minDate = today.toISOString().split("T")[0];
    let maxDate = "";
    let hintText = "Select your exam date";
    let defaultDate = "";

    if (selectedExam === "jee_2027" || selectedExam === "neet_2027") {
      maxDate = "2027-12-31";
      hintText = "📅 Select your exam date in 2027";
      defaultDate = "2027-01-01";
    } else if (selectedExam === "jee_2028" || selectedExam === "neet_2028") {
      maxDate = "2028-12-31";
      hintText = "📅 Select your exam date in 2028";
      defaultDate = "2028-01-01";
    } else if (selectedExam === "other") {
      const futureYear = currentYear + 5;
      maxDate = `${futureYear}-12-31`;
      hintText = "📅 Select your exam date";
      defaultDate = `${currentYear + 1}-06-01`;
    }

    examDateInput.setAttribute("min", minDate);
    if (maxDate) {
      examDateInput.setAttribute("max", maxDate);
    } else {
      examDateInput.removeAttribute("max");
    }

    if (dateHint) {
      dateHint.textContent = hintText;
      dateHint.style.color = "#6B6B8A";
      dateHint.style.fontSize = "0.75rem";
      dateHint.style.marginTop = "0.25rem";
      dateHint.style.display = "block";
    }
    if (defaultDate) {
      const defaultDateObj = new Date(defaultDate);
      const minDateObj = new Date(minDate);
      const maxDateObj = maxDate ? new Date(maxDate) : null;

      if (
        defaultDateObj >= minDateObj &&
        (!maxDateObj || defaultDateObj <= maxDateObj)
      ) {
        examDateInput.value = defaultDate;
      }
    }
    const currentVal = examDateInput.value;
    if (currentVal) {
      const currentDate = new Date(currentVal);
      const minDateObj = new Date(minDate);
      const maxDateObj = maxDate ? new Date(maxDate) : null;

      if (
        currentDate < minDateObj ||
        (maxDateObj && currentDate > maxDateObj)
      ) {
        examDateInput.value = "";
      }
    }
  }

  if (targetExamSelect) {
    targetExamSelect.addEventListener("change", updateExamDateConstraints);
    updateExamDateConstraints();
  }
  const academicStatus = document.getElementById("academicStatus");
  const yearsDroppedGroup = document.getElementById("yearsDroppedGroup");

  if (academicStatus) {
    academicStatus.addEventListener("change", function () {
      if (this.value === "other") {
        yearsDroppedGroup.style.display = "block";
      } else {
        yearsDroppedGroup.style.display = "none";
      }
    });
    if (academicStatus.value === "other") {
      yearsDroppedGroup.style.display = "block";
    }
  }
  
  const coachingYes = document.getElementById("coachingYes");
  const coachingNo = document.getElementById("coachingNo");
  const coachingOnline = document.getElementById("coachingOnline");
  const coachingDetails = document.getElementById("coachingDetails");
  
  function updateCoachingActiveClass(selectedValue) {
    const coachingOptions = document.querySelectorAll('.coaching-option');
    coachingOptions.forEach(option => {
      const radio = option.querySelector('input[type="radio"]');
      if (radio && radio.value === selectedValue) {
        option.classList.add('active');
      } else {
        option.classList.remove('active');
      }
    });
  }

  function toggleCoaching() {
    if (coachingYes && coachingYes.checked) {
      coachingDetails.style.display = "block";
      updateCoachingActiveClass('yes');
    } else if (coachingOnline && coachingOnline.checked) {
      coachingDetails.style.display = "none";
      updateCoachingActiveClass('online');
      const coachingName = document.getElementById("coachingName");
      if (coachingName) coachingName.value = "";
    } else {
      coachingDetails.style.display = "none";
      updateCoachingActiveClass('no');
      const coachingName = document.getElementById("coachingName");
      if (coachingName) coachingName.value = "";
    }
  }
  
  if (coachingYes) {
    coachingYes.addEventListener("change", toggleCoaching);
  }
  if (coachingNo) {
    coachingNo.addEventListener("change", toggleCoaching);
  }
  if (coachingOnline) {
    coachingOnline.addEventListener("change", toggleCoaching);
  }

  if (coachingYes && coachingYes.checked) {
    coachingDetails.style.display = "block";
    updateCoachingActiveClass('yes');
  } else if (coachingOnline && coachingOnline.checked) {
    coachingDetails.style.display = "none";
    updateCoachingActiveClass('online');
  } else {
    coachingDetails.style.display = "none";
    updateCoachingActiveClass('no');
  }

  toggleSameTarget();
  detectStudyStyle();

  const timingCheckboxes = document.querySelectorAll('.timing-option input[type="checkbox"]');
  timingCheckboxes.forEach(checkbox => {
    checkbox.addEventListener('change', detectStudyStyle);
  });

  const weekdayInput = document.getElementById('weekdayStudyHours');
  const weekendInput = document.getElementById('weekendStudyHours');
  const sameTarget = document.getElementById('sameTargetEveryday');

  if (weekdayInput) {
    weekdayInput.addEventListener('input', function() {
      if (sameTarget && sameTarget.checked) {
        if (weekendInput) {
          weekendInput.value = this.value;
        }
      }
    });
  }

  if (weekendInput) {
    weekendInput.addEventListener('input', function() {
      let value = parseFloat(this.value) || 0;
      value = Math.max(0.5, Math.min(24, value));
      this.value = value;
    });
  }

  updateSummary();
});

function showStep(step) {
  document.querySelectorAll(".card").forEach((card) => {
    card.classList.remove("active");
  });
  const currentCard = document.querySelector(`.card[data-card="${step}"]`);
  if (currentCard) {
    currentCard.classList.add("active");
  }

  updateProgress(step);

  if (step === 4) {
    updateSummary();
  }

  document
    .querySelector(".card-container")
    .scrollIntoView({ behavior: "smooth", block: "start" });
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
  document.getElementById("progressFill").style.width = percentage + "%";

  document.querySelectorAll(".step").forEach((stepEl) => {
    const stepNum = parseInt(stepEl.dataset.step);
    stepEl.classList.remove("active", "completed");

    if (stepNum === step) {
      stepEl.classList.add("active");
    } else if (stepNum < step) {
      stepEl.classList.add("completed");
    }
  });
}

function validateStep(step) {
  let isValid = true;
  let errorMessage = "";

  if (step === 1) {
    const firstName = document.getElementById("firstName").value.trim();
    const lastName = document.getElementById("lastName").value.trim();
    const contactNo = document.getElementById("contactNo").value.trim();

    if (!firstName) {
      isValid = false;
      errorMessage = "Please enter your first name.";
      document.getElementById("firstName").focus();
    } else if (!lastName) {
      isValid = false;
      errorMessage = "Please enter your last name.";
      document.getElementById("lastName").focus();
    } else if (!contactNo) {
      isValid = false;
      errorMessage = "Please enter your contact number.";
      document.getElementById("contactNo").focus();
    } else if (contactNo.length !== 10 || !/^\d+$/.test(contactNo)) {
      isValid = false;
      errorMessage = "Please enter a valid 10-digit contact number.";
      document.getElementById("contactNo").focus();
    }
  } else if (step === 2) {
    const academicStatus = document.getElementById("academicStatus").value;
    const yearsDropped = document.getElementById("yearsDropped").value.trim();
    const targetExam = document.getElementById("targetExam").value;

    if (!academicStatus) {
      isValid = false;
      errorMessage = "Please select your academic status.";
    } else if (academicStatus === "other" && !yearsDropped) {
      isValid = false;
      errorMessage = "Please enter the number of years dropped.";
      document.getElementById("yearsDropped").focus();
    } else if (!targetExam) {
      isValid = false;
      errorMessage = "Please select your target examination.";
    }
  } else if (step === 3) {
    const weekdayHours = document.getElementById("weekdayStudyHours").value;
    const weekendHours = document.getElementById("weekendStudyHours").value;
    
    if (!weekdayHours || parseFloat(weekdayHours) < 0.5 || parseFloat(weekdayHours) > 24) {
      isValid = false;
      errorMessage = "Please enter valid weekday study hours (0.5 - 24).";
      document.getElementById("weekdayStudyHours").focus();
    } else if (!weekendHours || parseFloat(weekendHours) < 0.5 || parseFloat(weekendHours) > 24) {
      isValid = false;
      errorMessage = "Please enter valid weekend study hours (0.5 - 24).";
      document.getElementById("weekendStudyHours").focus();
    }
  }

  if (!isValid && errorMessage) {
    showError(errorMessage);
  }

  return isValid;
}

function showError(message) {
  const existingError = document.querySelector(".error-message");
  if (existingError) {
    existingError.remove();
  }

  const errorDiv = document.createElement("div");
  errorDiv.className = "error-message";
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

  const cardBody = document.querySelector(
    `.card[data-card="${currentStep}"] .card-body`,
  );
  if (cardBody) {
    cardBody.prepend(errorDiv);
  }
}

function updateSummary() {
  const summaryContainer = document.getElementById("profileSummary");
  if (!summaryContainer) return;

  const firstName = document.getElementById("firstName").value.trim() || "Not provided";
  const lastName = document.getElementById("lastName").value.trim() || "Not provided";
  const email = document.getElementById("email").value || "Not provided";
  const contactNo = document.getElementById("contactNo").value.trim() || "Not provided";
  const academicStatus = document.getElementById("academicStatus").value || "Not selected";
  const yearsDropped = document.getElementById("yearsDropped").value.trim() || "N/A";
  const targetExam = document.getElementById("targetExam").value || "Not selected";
  const examDate = document.getElementById("examDate").value || "Not selected";

  const coachingYes = document.getElementById("coachingYes");
  const coachingNo = document.getElementById("coachingNo");
  const coachingOnline = document.getElementById("coachingOnline");
  
  let coachingStatus = "No coaching";
  if (coachingYes && coachingYes.checked) {
    coachingStatus = "Yes, in coaching";
  } else if (coachingOnline && coachingOnline.checked) {
    coachingStatus = "Online courses + self-prep";
  }
  
  const coachingName = document.getElementById("coachingName").value || "N/A";
  const coachingBatch = document.getElementById("coachingBatch").value || "Not selected";
  
  const weekdayHours = document.getElementById("weekdayStudyHours").value || "4";
  const weekendHours = document.getElementById("weekendStudyHours").value || "8";
  const sameTarget = document.getElementById("sameTargetEveryday").checked ? "Yes" : "No";
  
  const morning = document.getElementById("preferredMorning").checked ? "✓" : "✗";
  const midday = document.getElementById("preferredMidday").checked ? "✓" : "✗";
  const evening = document.getElementById("preferredEvening").checked ? "✓" : "✗";
  const night = document.getElementById("preferredNight").checked ? "✓" : "✗";

  const statusLabels = {
    "11th": "11th",
    "12th": "12th",
    "1st_year_dropper": "1st Year Dropper",
    "2nd_year_dropper": "2nd Year Dropper",
    "3rd_year_dropper": "3rd Year Dropper",
    other: "Other",
  };

  const examLabels = {
    jee_2027: "JEE 2027",
    jee_2028: "JEE 2028",
    neet_2027: "NEET 2027",
    neet_2028: "NEET 2028",
    other: "Other",
  };

  const coachingLabels = {
    physicswallah: "PhysicsWallah",
    resonance: "Resonance",
    allen: "Allen",
    akash: "Akash",
    unacademy: "Unacademy",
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
            <span class="summary-value">${statusLabels[academicStatus] || academicStatus}${academicStatus === "other" ? ` (${yearsDropped} years dropped)` : ""}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Target Examination</span>
            <span class="summary-value">${examLabels[targetExam] || targetExam}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Expected Exam Date</span>
            <span class="summary-value">${examDate ? new Date(examDate).toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" }) : "Not set"}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Coaching</span>
            <span class="summary-value">${coachingStatus === "No coaching" ? coachingStatus : `${coachingStatus}${coachingStatus !== "Online courses + self-prep" ? ` (${coachingLabels[coachingName] || coachingName})` : ""}`}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Batch</span>
            <span class="summary-value">${coachingBatch}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Weekday Study Hours</span>
            <span class="summary-value">${weekdayHours} hours</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Weekend Study Hours</span>
            <span class="summary-value">${weekendHours} hours</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Same Target Every Day</span>
            <span class="summary-value">${sameTarget}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Study Timings</span>
            <span class="summary-value">🌅 ${morning} | ☀️ ${midday} | 🌆 ${evening} | 🌙 ${night}</span>
        </div>
    `;
}

function completeProfile() {
  if (!validateStep(1) || !validateStep(2) || !validateStep(3)) {
    return;
  }

  const csrfToken = document.getElementById("csrfToken")?.value || getCookie("csrftoken");

  const formData = new FormData();

  formData.append("first_name", document.getElementById("firstName").value.trim());
  formData.append("last_name", document.getElementById("lastName").value.trim());
  formData.append("contact_no", document.getElementById("contactNo").value.trim());

  formData.append("academic_status", document.getElementById("academicStatus").value);
  formData.append("years_dropped", document.getElementById("yearsDropped").value.trim());
  formData.append("target_examination", document.getElementById("targetExam").value);
  formData.append("expected_exam_date", document.getElementById("examDate").value);

  const coachingYes = document.getElementById("coachingYes");
  const coachingNo = document.getElementById("coachingNo");
  const coachingOnline = document.getElementById("coachingOnline");
  
  let hasCoaching = "no";
  if (coachingYes && coachingYes.checked) {
    hasCoaching = "yes";
  } else if (coachingOnline && coachingOnline.checked) {
    hasCoaching = "online";
  }
  
  formData.append("has_coaching", hasCoaching);
  formData.append("coaching_name", document.getElementById("coachingName").value);
  formData.append("coaching_batch", document.getElementById("coachingBatch").value);

  formData.append("weekday_study_hours", document.getElementById("weekdayStudyHours").value);
  formData.append("weekend_study_hours", document.getElementById("weekendStudyHours").value);
  formData.append("same_target_everyday", document.getElementById("sameTargetEveryday").checked ? "on" : "off");

  formData.append("preferred_morning", document.getElementById("preferredMorning").checked ? "on" : "off");
  formData.append("preferred_midday", document.getElementById("preferredMidday").checked ? "on" : "off");
  formData.append("preferred_evening", document.getElementById("preferredEvening").checked ? "on" : "off");
  formData.append("preferred_night", document.getElementById("preferredNight").checked ? "on" : "off");

  const imageInput = document.getElementById("profileImage");
  if (imageInput && imageInput.files.length > 0) {
    formData.append("image", imageInput.files[0]);
  }

  const scheduleInput = document.getElementById("coachingScheduleImage");
  if (scheduleInput && scheduleInput.files.length > 0) {
    formData.append("coaching_schedule_image", scheduleInput.files[0]);
  }

  const completeBtn = document.querySelector(".btn-complete");
  if (completeBtn) {
    completeBtn.disabled = true;
    completeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';
  }

  fetch("/profile/setup/complete/", {
    method: "POST",
    headers: {
      "X-CSRFToken": csrfToken,
    },
    body: formData,
  })
    .then((response) => response.json())
    .then((data) => {
      if (completeBtn) {
        completeBtn.disabled = false;
        completeBtn.innerHTML = '<i class="fas fa-check"></i> Complete Profile';
      }
      
      if (data.success) {
        window.location.href = data.redirect_url || "/dashboard/";
      } else {
        showError(data.message || "An error occurred. Please try again.");
      }
    })
    .catch((error) => {
      if (completeBtn) {
        completeBtn.disabled = false;
        completeBtn.innerHTML = '<i class="fas fa-check"></i> Complete Profile';
      }
      showError("Network error. Please try again.");
    });
}

function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== "") {
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === name + "=") {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

console.log(
  "%c🚀 MyApp - Profile Setup",
  "font-size: 20px; font-weight: bold; color: #6C63FF;",
);
console.log(
  "%cComplete your profile to get started!",
  "font-size: 14px; color: #6B6B8A;",
);

// ============================================================
// STUDY HOURS FUNCTIONS
// ============================================================
function adjustHours(type, delta) {
    const inputId = type === 'weekday' ? 'weekdayStudyHours' : 'weekendStudyHours';
    const input = document.getElementById(inputId);
    if (!input) return;
    
    let value = parseFloat(input.value) || 0;
    value = Math.round((value + delta) * 10) / 10;
    value = Math.max(0.5, Math.min(24, value));
    input.value = value;
    
    if (type === 'weekday') {
        const sameTarget = document.getElementById('sameTargetEveryday');
        if (sameTarget && sameTarget.checked) {
            const weekendInput = document.getElementById('weekendStudyHours');
            if (weekendInput) {
                weekendInput.value = value;
            }
        }
    }
}

function toggleSameTarget() {
    const checkbox = document.getElementById('sameTargetEveryday');
    const weekendInput = document.getElementById('weekendStudyHours');
    const weekdayInput = document.getElementById('weekdayStudyHours');
    const weekendGroup = document.getElementById('weekendHoursGroup');
    
    if (checkbox.checked) {
        if (weekendInput && weekdayInput) {
            weekendInput.value = weekdayInput.value;
        }
        if (weekendInput) {
            weekendInput.disabled = true;
            weekendInput.style.opacity = '0.5';
        }
        if (weekendGroup) {
            weekendGroup.style.opacity = '0.6';
        }
    } else {
        if (weekendInput) {
            weekendInput.disabled = false;
            weekendInput.style.opacity = '1';
        }
        if (weekendGroup) {
            weekendGroup.style.opacity = '1';
        }
    }
}

// ============================================================
// STUDY STYLE DETECTION
// ============================================================
function detectStudyStyle() {
    const morning = document.getElementById('preferredMorning');
    const midday = document.getElementById('preferredMidday');
    const evening = document.getElementById('preferredEvening');
    const night = document.getElementById('preferredNight');
    const styleDisplay = document.getElementById('studyStyleValue');
    
    if (!styleDisplay) return;
    
    const selected = [];
    if (morning && morning.checked) selected.push('morning');
    if (midday && midday.checked) selected.push('midday');
    if (evening && evening.checked) selected.push('evening');
    if (night && night.checked) selected.push('night');
    
    if (selected.length === 0) {
        styleDisplay.textContent = 'Not set yet';
        styleDisplay.style.color = 'var(--gray)';
        return;
    }
    
    let style = 'Balanced';
    let color = 'var(--primary-light)';
    
    if (selected.includes('morning') && !selected.includes('night')) {
        style = '🌅 Early Bird';
        color = '#FFA94D';
    } else if (selected.includes('night') && !selected.includes('morning')) {
        style = '🌙 Night Owl';
        color = '#9C88FF';
    } else if (selected.includes('morning') && selected.includes('night')) {
        style = '🦉 Flexible';
        color = '#4FD1C5';
    } else if (selected.includes('midday') && selected.includes('evening')) {
        style = '☀️ Day Person';
        color = '#FFD700';
    } else if (selected.length >= 3) {
        style = '🔄 All-Rounder';
        color = '#6C63FF';
    }
    
    styleDisplay.textContent = style;
    styleDisplay.style.color = color;
}

// ============================================================
// COACHING FIELDS TOGGLE
// ============================================================
function toggleCoachingFields(value) {
    const details = document.getElementById('coachingDetails');
    const coachingOptions = document.querySelectorAll('.coaching-option');
    
    if (!details) return;
    
    coachingOptions.forEach(option => {
        const radio = option.querySelector('input[type="radio"]');
        if (radio && radio.value === value) {
            option.classList.add('active');
        } else {
            option.classList.remove('active');
        }
    });
    
    if (value === 'yes') {
        details.style.display = 'block';
    } else {
        details.style.display = 'none';
        const coachingName = document.getElementById('coachingName');
        if (coachingName) coachingName.value = '';
    }
}