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

  function showLogoutModal() {
    const modal = document.getElementById("logoutModal");
    if (modal) modal.style.display = "flex";
  }

  function closeLogoutModal() {
    const modal = document.getElementById("logoutModal");
    if (modal) modal.style.display = "none";
  }

  function confirmLogout() {
    const csrfToken = getCsrfToken();
    const form = document.createElement("form");
    form.method = "POST";
    form.action = "/logout/";
    const csrfInput = document.createElement("input");
    csrfInput.type = "hidden";
    csrfInput.name = "csrfmiddlewaretoken";
    csrfInput.value = csrfToken;
    form.appendChild(csrfInput);
    document.body.appendChild(form);
    form.submit();
  }
  function showToast(message, type = "info") {
    const container =
      document.getElementById("toastContainer") || document.body;
    const toast = document.createElement("div");

    const colors = {
      success: "#4CAF50",
      error: "#FF6B6B",
      warning: "#FFA94D",
      info: "#6C63FF",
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
      toast.style.opacity = "0";
      toast.style.transform = "translateY(20px) scale(0.95)";
      toast.style.transition = "all 0.3s ease";
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  }
  let loaderInterval = null;

  function showLoader() {
    const overlay = document.getElementById("loaderOverlay");
    if (!overlay) return;
    overlay.style.display = "flex";
    let progress = 0;
    loaderInterval = setInterval(() => {
      progress += Math.random() * 10;
      if (progress > 90) {
        clearInterval(loaderInterval);
        progress = 90;
      }
      const bar = document.getElementById("loaderProgress");
      if (bar) bar.style.width = progress + "%";
    }, 500);
  }

  function updateLoaderProgress(percent) {
    const progressBar = document.getElementById("loaderProgress");
    if (progressBar) progressBar.style.width = Math.min(percent, 95) + "%";
  }

  function hideLoader() {
    const overlay = document.getElementById("loaderOverlay");
    const progressBar = document.getElementById("loaderProgress");
    if (loaderInterval) {
      clearInterval(loaderInterval);
      loaderInterval = null;
    }
    if (progressBar) progressBar.style.width = "100%";
    setTimeout(() => {
      if (overlay) overlay.style.display = "none";
      if (progressBar) progressBar.style.width = "0%";
    }, 500);
  }
  function closeCelebrationModal() {
    const modal = document.getElementById("celebrationModal");
    if (modal) modal.style.display = "none";
    const container = document.getElementById("confettiContainer");
    if (container) container.innerHTML = "";
    const today = new Date().toDateString();
    if (CFG.userId != null) {
      sessionStorage.setItem("celebrationShown_" + CFG.userId, today);
    }
  }

  function createConfetti() {
    const container = document.getElementById("confettiContainer");
    if (!container) return;

    const colors = [
      "#FFD700",
      "#FF6B6B",
      "#4CAF50",
      "#6C63FF",
      "#FFA94D",
      "#FF6584",
      "#00D4FF",
    ];
    const shapes = ["■", "●", "▲", "★", "♦", "♥"];

    for (let i = 0; i < 40; i++) {
      const confetti = document.createElement("div");
      confetti.className = "confetti";
      confetti.textContent = shapes[Math.floor(Math.random() * shapes.length)];
      confetti.style.left = Math.random() * 100 + "%";
      confetti.style.color = colors[Math.floor(Math.random() * colors.length)];
      confetti.style.fontSize = Math.random() * 12 + 8 + "px";
      confetti.style.animationDuration = Math.random() * 3 + 2 + "s";
      confetti.style.animationDelay = Math.random() * 2 + "s";
      container.appendChild(confetti);
    }
  }
  let selectedMoodData = {
    mood: null,
    baseHours: null,
    adjustedHours: null,
    originalAdjustedHours: null,
    hoursLeft: null,
    isCapped: false,
    capReason: "",
    moodDisplay: null,
    moodEmoji: null,
    choice: null,
  };

  function showMoodModal() {
    const modal = document.getElementById("moodModal");
    if (modal) {
      modal.style.display = "flex";
      modal.classList.add("active");
    }
  }

  function closeMoodModal() {
    const modal = document.getElementById("moodModal");
    if (modal) {
      modal.style.display = "none";
      modal.classList.remove("active");
    }
  }

  function selectMood(element) {
    document
      .querySelectorAll(".mood-option")
      .forEach((el) => el.classList.remove("selected"));
    element.classList.add("selected");
    const value = element.dataset.value;
    const hidden = document.getElementById("selected_mood");
    if (hidden) hidden.value = value;
    const btn = document.getElementById("saveMoodBtn");
    if (btn) btn.disabled = false;
  }

  function submitMood(event) {
    event.preventDefault();
    const mood = document.getElementById("selected_mood")?.value;
    const csrfToken = getCsrfToken();

    if (!mood) {
      showToast("Please select your energy!", "warning");
      return;
    }

    const btn = document.getElementById("saveMoodBtn");
    const originalText = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Calculating...';
    btn.disabled = true;

    fetch("/plans/calculate-hours/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify({ mood: mood, energy_level: 3 }),
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.status === "success") {
          if (mood === "NEUTRAL") {
            saveMoodAndGeneratePlan(
              mood,
              data.base_hours,
              csrfToken,
              btn,
              originalText,
              data.adjusted_hours,
              data.is_capped,
              data.cap_reason,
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
          showToast("❌ " + (data.message || "Something went wrong"), "error");
          btn.innerHTML = originalText;
          btn.disabled = false;
        }
      })
      .catch((error) => {
        console.error("Fetch error:", error);
        showToast("❌ Network error. Please try again.", "error");
        btn.innerHTML = originalText;
        btn.disabled = false;
      });
  }

  function skipMoodForToday() {
  const hidden = document.getElementById("selected_mood");

  if (!hidden) return;

  hidden.value = "NEUTRAL";

  submitMood({
    preventDefault: function () {}
  });
}

  function saveMoodAndGeneratePlan(
    mood,
    baseHours,
    csrfToken,
    btn,
    originalText,
    adjustedHours,
    isCapped,
    capReason,
  ) {
    showLoader();

    fetch("/plans/save-mood/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify({
        mood: mood,
        energy_level: 3,
        choice: "keep",
        adjusted_hours: adjustedHours || baseHours,
        base_hours: baseHours,
        is_capped: isCapped || false,
        cap_reason: capReason || "",
      }),
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.status === "success") {
          updateLoaderProgress(30);
          closeMoodModal();
          return fetch("/plans/generate/", {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-CSRFToken": csrfToken,
            },
            body: JSON.stringify({ use_saved_mood: true }),
          });
        } else {
          hideLoader();
          showToast("❌ " + data.message, "error");
          btn.innerHTML = originalText;
          btn.disabled = false;
          throw new Error("Save failed");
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
        } else if (data.status === "success" || data.is_complete) {
          updateLoaderProgress(100);
          setTimeout(() => {
            hideLoader();
            window.location.reload();
          }, 800);
        } else {
          hideLoader();
          showToast("❌ " + (data.message || "Something went wrong"), "error");
          btn.innerHTML = originalText;
          btn.disabled = false;
        }
      })
      .catch((error) => {
        console.error("Error:", error);
        hideLoader();
        if (error.message !== "Save failed") {
          showToast("❌ Something went wrong.", "error");
          btn.innerHTML = originalText;
          btn.disabled = false;
        }
      });
  }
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

    setText("confirmMoodEmoji", data.moodEmoji);
    setText("confirmMoodLabel", data.moodDisplay);
    setText("confirmBaseHours", data.baseHours.toFixed(1));
    setText("confirmAdjustedHours", data.adjustedHours.toFixed(1));
    setText(
      "optionAdjustTitle",
      data.adjustedHours > data.baseHours
        ? "Increase Study Hours 📈"
        : "Reduce Study Hours 📉",
    );
    setHTML(
      "optionAdjustDesc",
      `Study <strong>${data.adjustedHours.toFixed(1)}</strong> hours today`,
    );
    setText("optionAdjustHours", data.adjustedHours.toFixed(1));
    setText("optionKeepTitle", "Keep Same Hours ⚖️");
    setHTML(
      "optionKeepDesc",
      `Study <strong>${data.baseHours.toFixed(1)}</strong> hours with ${data.adjustedHours > data.baseHours ? "lighter" : "normal"} sessions`,
    );
    setText("optionKeepHours", data.baseHours.toFixed(1));

    let message = "";
    if (data.adjustedHours > data.baseHours) {
      message = `You're feeling <strong>${data.moodDisplay}</strong>! We recommend increasing your study time to make the most of your energy. 🚀`;
    } else if (data.adjustedHours < data.baseHours) {
      message = `You're feeling <strong>${data.moodDisplay}</strong>. You can reduce your study hours or keep the same time with lighter sessions. 💪`;
    } else {
      message = `You're feeling <strong>${data.moodDisplay}</strong>. Your study hours remain the same.`;
    }
    setHTML("confirmMoodMessage", message);

    document
      .querySelectorAll(".option-card")
      .forEach((el) => el.classList.remove("selected"));
    const confirmBtn = document.getElementById("confirmChoiceBtn");
    if (confirmBtn) confirmBtn.disabled = true;

    const modal = document.getElementById("moodConfirmationModal");
    if (modal) modal.style.display = "flex";
  }

  function closeMoodConfirmation() {
    const modal = document.getElementById("moodConfirmationModal");
    if (modal) modal.style.display = "none";
    selectedMoodData.choice = null;
    document
      .querySelectorAll(".option-card")
      .forEach((el) => el.classList.remove("selected"));
    const confirmBtn = document.getElementById("confirmChoiceBtn");
    if (confirmBtn) confirmBtn.disabled = true;
  }

  function confirmMoodChoice(choice) {
    document
      .querySelectorAll(".option-card")
      .forEach((el) => el.classList.remove("selected"));
    const cards = document.querySelectorAll(".option-card");
    if (choice === "adjust") {
      cards[0]?.classList.add("selected");
    } else {
      cards[1]?.classList.add("selected");
    }
    selectedMoodData.choice = choice;
    const confirmBtn = document.getElementById("confirmChoiceBtn");
    if (confirmBtn) confirmBtn.disabled = false;
  }

  function submitMoodChoice() {
    if (!selectedMoodData.choice) {
      showToast("Please select an option.", "warning");
      return;
    }

    const csrfToken = getCsrfToken();
    const btn = document.getElementById("confirmChoiceBtn");
    const originalText = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';
    btn.disabled = true;

    showLoader();

    fetch("/plans/save-mood/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify({
        mood: selectedMoodData.mood,
        energy_level: 3,
        choice: selectedMoodData.choice,
        adjusted_hours: selectedMoodData.adjustedHours,
        base_hours: selectedMoodData.baseHours,
        is_capped: selectedMoodData.isCapped || false,
        cap_reason: selectedMoodData.capReason || "",
      }),
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.status === "success") {
          updateLoaderProgress(30);
          closeMoodConfirmation();
          return fetch("/plans/generate/", {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-CSRFToken": csrfToken,
            },
            body: JSON.stringify({ use_saved_mood: true }),
          });
        } else {
          hideLoader();
          showToast("❌ " + data.message, "error");
          btn.innerHTML = originalText;
          btn.disabled = false;
          throw new Error("Save failed");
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
        } else if (data.status === "success" || data.is_complete) {
          updateLoaderProgress(100);
          setTimeout(() => {
            hideLoader();
            window.location.reload();
          }, 800);
        } else {
          hideLoader();
          showToast("❌ " + (data.message || "Something went wrong"), "error");
          btn.innerHTML = originalText;
          btn.disabled = false;
        }
      })
      .catch((error) => {
        console.error("Error:", error);
        hideLoader();
        if (error.message !== "Save failed") {
          showToast("❌ Something went wrong.", "error");
          btn.innerHTML = originalText;
          btn.disabled = false;
        }
      });
  }

  function generateFullPlan() {
    const csrfToken = getCsrfToken();
    showLoader();

    fetch("/plans/generate/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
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
        } else if (data.status === "success" || data.is_complete) {
          updateLoaderProgress(100);
          setTimeout(() => {
            hideLoader();
            window.location.reload();
          }, 800);
        } else {
          hideLoader();
          showToast("❌ " + (data.message || "Something went wrong"), "error");
        }
      })
      .catch((error) => {
        console.error("Error:", error);
        hideLoader();
        showToast("❌ Something went wrong. Please try again.", "error");
      });
  }

  let selectedRegenerateReasonType = "GENERAL";
  let selectedRegenerateReasonNote = "";

  function regeneratePlan() {
    const modal = document.getElementById("regenerateModal");
    if (modal) {
      modal.style.display = "flex";
      selectedRegenerateReasonType = "GENERAL";
      selectedRegenerateReasonNote = "";
      document
        .querySelectorAll('input[name="regen_reason"]')
        .forEach((el) => (el.checked = false));
      document
        .querySelectorAll(".reason-radio-option")
        .forEach((el) => el.classList.remove("selected"));
    }
  }

  function closeRegenerateModal() {
    const modal = document.getElementById("regenerateModal");
    if (modal) modal.style.display = "none";
  }

  function selectRegenerateReason(type, inputEl) {
    document
      .querySelectorAll(".reason-radio-option")
      .forEach((el) => el.classList.remove("selected"));
    if (inputEl) {
      inputEl.closest(".reason-radio-option")?.classList.add("selected");
    }
    selectedRegenerateReasonType = type;
  }

  function confirmRegenerate() {
    if (selectedRegenerateReasonType === "CHANGE_ENERGY") {
      closeRegenerateModal();
      showMoodModal();
      return;
    }

    showLoader();

    const csrfToken = getCsrfToken();
    const requestBody = {
      reason_type: selectedRegenerateReasonType,
      reason: selectedRegenerateReasonNote || "",
    };

    fetch("/plans/regenerate/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify(requestBody),
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.generating) {
          closeRegenerateModal();
          showToast(
            "⏳ Plan regeneration started in background. You will be notified when ready!",
            "info",
          );
          setTimeout(() => hideLoader(), 3000);
        } else if (data.status === "success") {
          hideLoader();
          showToast("✅ Plan regenerated successfully!", "success");
          closeRegenerateModal();
          setTimeout(() => window.location.reload(), 800);
        } else {
          hideLoader();
          showToast("❌ " + (data.message || "Something went wrong"), "error");
        }
      })
      .catch((error) => {
        hideLoader();
        console.error("Error:", error);
        showToast("❌ Something went wrong. Please try again.", "error");
      });
  }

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

    fetch("/api/plan-generation-status/", {
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
      .then((response) => response.json())
      .then((data) => {
        const notifiedKey = "planNotified_" + data.plan_id;

        if (data.generation_status === "IDLE") {
          stopPolling = true;
          if (pollInterval) {
            clearInterval(pollInterval);
            pollInterval = null;
          }
          return;
        }

        if (data.generation_status === "GENERATING") {
          return;
        }

        if (data.generation_status === "COMPLETED") {
          const alreadyNotified = sessionStorage.getItem(notifiedKey);
          if (
            data.show_toast &&
            data.message &&
            !toastShown &&
            !alreadyNotified
          ) {
            toastShown = true;
            sessionStorage.setItem(notifiedKey, "1");
            showToast(data.message, "success");
            setTimeout(() => window.location.reload(), 3000);
          }
          stopPolling = true;
          if (pollInterval) {
            clearInterval(pollInterval);
            pollInterval = null;
          }
          return;
        }

        if (data.generation_status === "FAILED") {
          if (!toastShown) {
            toastShown = true;
            showToast("❌ Plan generation failed. Please try again.", "error");
          }
          stopPolling = true;
          if (pollInterval) {
            clearInterval(pollInterval);
            pollInterval = null;
          }
        }
      })
      .catch((error) => console.error("Plan status poll error:", error));
  }

  let practiceTimerInterval = null;
  let practiceCountdown = 10;
  let practiceTimerStarted = false;

  function showPracticeModeModal() {
    const modal = document.getElementById("practiceModeModal");
    if (!modal) return;

    practiceCountdown = 10;
    practiceTimerStarted = false;
    const countdownEl = document.getElementById("practiceCountdown");
    if (countdownEl) {
      countdownEl.textContent = "10";
      countdownEl.className = "";
    }

    modal.style.display = "flex";

    setTimeout(() => {
      if (!practiceTimerStarted) {
        practiceTimerStarted = true;
        startPracticeTimer();
      }
    }, 1000);
  }

  function closePracticeModal() {
    const modal = document.getElementById("practiceModeModal");
    if (modal) {
      modal.style.display = "none";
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

    fetch("/api/practice/start/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify({}),
    })
      .then((response) => response.json())
      .then((data) => {
        hideLoader();
        if (data.status === "success") {
          showToast("🎯 Practice session started! Keep going!", "success");
          setTimeout(() => window.location.reload(), 1500);
        } else {
          showToast("❌ " + (data.message || "Something went wrong"), "error");
        }
      })
      .catch((error) => {
        console.error("Practice mode error:", error);
        hideLoader();
        showToast("❌ Something went wrong. Please try again.", "error");
      });
  }

  function startPracticeTimer() {
    if (practiceTimerInterval) {
      clearInterval(practiceTimerInterval);
    }

    const countdownEl = document.getElementById("practiceCountdown");

    practiceTimerInterval = setInterval(() => {
      practiceCountdown -= 1;

      if (countdownEl) {
        countdownEl.textContent = practiceCountdown;
        if (practiceCountdown <= 3) {
          countdownEl.className = "danger";
        } else if (practiceCountdown <= 5) {
          countdownEl.className = "warning";
        }
      }

      if (practiceCountdown <= 0) {
        clearInterval(practiceTimerInterval);
        practiceTimerInterval = null;
        closePracticeModal();
        showToast("🧘 Take a break! You deserve it.", "info");
      }
    }, 1000);
  }
  let extraRevisionAdded = false;

  function runPostCompletionFlow() {
    if (!CFG.allDoneToday) return;

    const extraOfferedKey =
      "extraOffered_" + CFG.userId + "_" + new Date().toDateString();
    if (sessionStorage.getItem(extraOfferedKey) === "true") {
    
      maybeShowCelebration();
      return;
    }

    fetch("/api/revision/check-extra/", {
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.status !== "success") {
          maybeShowCelebration();
          return;
        }
        if (data.available && data.fits) {
          sessionStorage.setItem(extraOfferedKey, "true");
          handleExtraRevisionCheckResponse(data);
        } else if (data.show_practice) {
          sessionStorage.setItem(extraOfferedKey, "true");
          showPracticeModeModal();
        } else {
          sessionStorage.setItem(extraOfferedKey, "true");
          maybeShowCelebration();
        }
      })
      .catch((error) => {
        console.error("Extra revision check error:", error);
        maybeShowCelebration();
      });
  }

  function maybeShowCelebration() {
    if (
      !(
        CFG.hasFullPlan &&
        CFG.totalTasks > 0 &&
        CFG.completedTasks === CFG.totalTasks
      )
    )
      return;

    const today = new Date().toDateString();
    const lastShown =
      CFG.userId != null
        ? sessionStorage.getItem("celebrationShown_" + CFG.userId)
        : null;
    if (lastShown === today) return;

    const modal = document.getElementById("celebrationModal");
    if (modal) {
      modal.style.display = "flex";
      createConfetti();
    }
  }

  function handleExtraRevisionCheckResponse(data) {
    if (!data || data.status !== "success" || !data.available || !data.fits)
      return;

    const modal = document.getElementById("extraRevisionModal");
    if (!modal) return;

    document.getElementById("extraRevisionHoursLeft").textContent =
      data.hours_left;
    document.getElementById("extraRevisionChapterName").textContent =
      data.revision.chapter_name;
    document.getElementById("extraRevisionSubjectName").textContent =
      data.revision.subject_name;
    document.getElementById("extraRevisionNumber").textContent =
      data.revision.display_name;
    document.getElementById("extraRevisionHoursNeeded").textContent =
      data.revision.estimated_hours;

    modal.style.display = "flex";
  }

  function closeExtraRevisionModal() {
    const modal = document.getElementById("extraRevisionModal");
    if (modal) modal.style.display = "none";
  }

  function declineExtraRevision() {
    closeExtraRevisionModal();
    showToast("📚 Take a break! Revisions available for another day.", "info");
    maybeShowCelebration();
  }

  function confirmAddExtraRevision() {
    const csrfToken = getCsrfToken();
    const btn = document.getElementById("confirmExtraRevisionBtn");
    const originalText = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Adding...';
    btn.disabled = true;
    showLoader();

    fetch("/api/revision/add-extra/", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
      body: JSON.stringify({}),
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.status === "success") {
          showToast("✅ " + data.message, "success");
          extraRevisionAdded = true;
          closeExtraRevisionModal();
          setTimeout(() => window.location.reload(), 800);
        } else {
          hideLoader();
          showToast("❌ " + (data.message || "Something went wrong"), "error");
          btn.innerHTML = originalText;
          btn.disabled = false;
          closeExtraRevisionModal();
        }
      })
      .catch((error) => {
        console.error("Add extra revision error:", error);
        hideLoader();
        showToast("❌ Something went wrong.", "error");
        btn.innerHTML = originalText;
        btn.disabled = false;
      });
  }

  let pendingCustomTask = {
    task_type: null,
    subject: null,
    chapter: null,
    estimated_hours: null,
  };
  let customTaskPlacementMode = null;
  let customTaskReplaceAction = null;

  let subjectsCache = null;
  let chapterSearchTimer = null;
  let selectedChapterId = null;

  function loadSubjectsIntoDropdown() {
    const select = document.getElementById("customTaskSubject");
    if (!select) return;

    select.innerHTML = '<option value="">-- Loading subjects... --</option>';

    fetch("/api/user-subjects/", {
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
      .then((response) => response.json())
      .then((data) => {
        if (
          data.status === "success" &&
          data.subjects &&
          data.subjects.length
        ) {
          subjectsCache = data.subjects;
          select.innerHTML =
            '<option value="">-- Select subject --</option>' +
            data.subjects
              .map(
                (s) =>
                  `<option value="${s.id}" data-name="${s.name}">${s.name}</option>`,
              )
              .join("");
        } else {
          select.innerHTML = '<option value="">No subjects found</option>';
        }
      })
      .catch((error) => {
        console.error("Load subjects error:", error);
        select.innerHTML = '<option value="">Failed to load subjects</option>';
      });
  }

  function onCustomTaskSubjectChanged() {
    const select = document.getElementById("customTaskSubject");
    const chapterInput = document.getElementById("customTaskChapter");
    const suggestionsBox = document.getElementById("chapterSuggestions");

    chapterInput.value = "";
    selectedChapterId = null;
    suggestionsBox.innerHTML = "";
    suggestionsBox.style.display = "none";

    if (select.value) {
      chapterInput.disabled = false;
      chapterInput.placeholder = "Type to search chapters...";
    } else {
      chapterInput.disabled = true;
      chapterInput.placeholder = "Select a subject first, then type to search";
    }
  }

  function onCustomTaskChapterInput() {
    const subjectSelect = document.getElementById("customTaskSubject");
    const chapterInput = document.getElementById("customTaskChapter");
    const suggestionsBox = document.getElementById("chapterSuggestions");

    selectedChapterId = null;

    const subjectId = subjectSelect.value;
    const query = chapterInput.value.trim();

    if (!subjectId) {
      suggestionsBox.style.display = "none";
      return;
    }

    if (chapterSearchTimer) clearTimeout(chapterSearchTimer);

    chapterSearchTimer = setTimeout(() => {
      fetch(
        `/api/chapters-for-subject/?subject_id=${encodeURIComponent(subjectId)}&q=${encodeURIComponent(query)}`,
        { headers: { "X-Requested-With": "XMLHttpRequest" } },
      )
        .then((response) => response.json())
        .then((data) => {
          if (data.status === "success") {
            renderChapterSuggestions(data.chapters || []);
          } else {
            suggestionsBox.style.display = "none";
          }
        })
        .catch((error) => {
          console.error("Chapter search error:", error);
          suggestionsBox.style.display = "none";
        });
    }, 250); // debounce so it fires ~immediately after typing pauses, not on every keystroke
  }

  function renderChapterSuggestions(chapters) {
    const suggestionsBox = document.getElementById("chapterSuggestions");

    if (!chapters.length) {
      suggestionsBox.innerHTML =
        '<div class="chapter-suggestion-empty">No matching chapters</div>';
      suggestionsBox.style.display = "block";
      return;
    }

    suggestionsBox.innerHTML = chapters
      .map(
        (c) =>
          `<div class="chapter-suggestion-item" data-id="${c.id}" data-name="${c.name.replace(/"/g, "&quot;")}" onclick="selectChapterSuggestion(this)">${c.name}</div>`,
      )
      .join("");
    suggestionsBox.style.display = "block";
  }

  function selectChapterSuggestion(el) {
    const chapterInput = document.getElementById("customTaskChapter");
    const suggestionsBox = document.getElementById("chapterSuggestions");

    chapterInput.value = el.dataset.name;
    selectedChapterId = el.dataset.id;
    suggestionsBox.style.display = "none";
  }

  function showAddCustomTaskModal() {
    document.getElementById("customTaskType").value = "LEARN";
    document.getElementById("customTaskChapter").value = "";
    document.getElementById("customTaskChapter").disabled = true;
    document.getElementById("chapterSuggestions").innerHTML = "";
    document.getElementById("chapterSuggestions").style.display = "none";
    selectedChapterId = null;
    loadSubjectsIntoDropdown();
    const modal = document.getElementById("customTaskModal");
    if (modal) modal.style.display = "flex";
  }

  function closeCustomTaskModal() {
    const modal = document.getElementById("customTaskModal");
    if (modal) modal.style.display = "none";
  }

  function proceedToPlacementModal() {
    const subjectSelect = document.getElementById("customTaskSubject");
    const subjectName = subjectSelect.selectedOptions[0]?.dataset.name || "";
    const hours = parseFloat(document.getElementById("customTaskHours").value);

    if (!subjectSelect.value || !subjectName) {
      showToast("Please select a subject.", "warning");
      return;
    }
    if (!hours || hours <= 0) {
      showToast("Please enter valid estimated hours.", "warning");
      return;
    }

    pendingCustomTask = {
      task_type: document.getElementById("customTaskType").value,
      subject: subjectName,
      chapter: document.getElementById("customTaskChapter").value.trim(),
      estimated_hours: hours,
    };

    customTaskPlacementMode = null;
    customTaskReplaceAction = null;
    document.getElementById("placementAddCard")?.classList.remove("selected");
    document
      .getElementById("placementReplaceCard")
      ?.classList.remove("selected");
    document.getElementById("replaceBacklogCard")?.classList.remove("selected");
    document.getElementById("replaceDeleteCard")?.classList.remove("selected");
    document.getElementById("replaceTaskSection").style.display = "none";
    document.getElementById("replaceActionSection").style.display = "none";
    document.getElementById("replaceTaskSelect").value = "";
    document.getElementById("confirmCustomTaskBtn").disabled = true;

    closeCustomTaskModal();
    const modal = document.getElementById("customTaskPlacementModal");
    if (modal) modal.style.display = "flex";
  }

  function closePlacementModal() {
    const modal = document.getElementById("customTaskPlacementModal");
    if (modal) modal.style.display = "none";
  }

  function selectPlacementMode(mode) {
    customTaskPlacementMode = mode;
    document
      .getElementById("placementAddCard")
      ?.classList.toggle("selected", mode === "add");
    document
      .getElementById("placementReplaceCard")
      ?.classList.toggle("selected", mode === "replace");

    const replaceSection = document.getElementById("replaceTaskSection");
    const confirmBtn = document.getElementById("confirmCustomTaskBtn");

    if (mode === "add") {
      replaceSection.style.display = "none";
      confirmBtn.disabled = false;
    } else {
      replaceSection.style.display = "block";
      document.getElementById("replaceActionSection").style.display = "none";
      confirmBtn.disabled = true;
    }
  }

  function onReplaceTaskChosen() {
    const taskId = document.getElementById("replaceTaskSelect").value;
    const actionSection = document.getElementById("replaceActionSection");
    const confirmBtn = document.getElementById("confirmCustomTaskBtn");

    customTaskReplaceAction = null;
    document.getElementById("replaceBacklogCard")?.classList.remove("selected");
    document.getElementById("replaceDeleteCard")?.classList.remove("selected");

    if (taskId) {
      actionSection.style.display = "block";
      confirmBtn.disabled = true;
    } else {
      actionSection.style.display = "none";
      confirmBtn.disabled = true;
    }
  }

  function selectReplaceAction(action) {
    customTaskReplaceAction = action;
    document
      .getElementById("replaceBacklogCard")
      ?.classList.toggle("selected", action === "backlog");
    document
      .getElementById("replaceDeleteCard")
      ?.classList.toggle("selected", action === "delete");
    document.getElementById("confirmCustomTaskBtn").disabled = false;
  }

  function submitCustomTask() {
    if (!customTaskPlacementMode) {
      showToast("Please choose add or replace.", "warning");
      return;
    }

    const payload = {
      task_type: pendingCustomTask.task_type,
      subject: pendingCustomTask.subject,
      chapter: pendingCustomTask.chapter,
      estimated_hours: pendingCustomTask.estimated_hours,
      mode: customTaskPlacementMode,
    };

    if (customTaskPlacementMode === "replace") {
      const taskId = document.getElementById("replaceTaskSelect").value;
      if (!taskId) {
        showToast("Please select a task to replace.", "warning");
        return;
      }
      if (!customTaskReplaceAction) {
        showToast(
          "Please choose backlog or delete for the replaced task.",
          "warning",
        );
        return;
      }
      payload.replace_task_id = taskId;
      payload.replace_action = customTaskReplaceAction;
    }

    const csrfToken = getCsrfToken();
    const btn = document.getElementById("confirmCustomTaskBtn");
    const originalText = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Adding...';
    btn.disabled = true;
    showLoader();

    fetch("/api/custom-task/add/", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
      body: JSON.stringify(payload),
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.status === "success") {
          showToast("✅ " + data.message, "success");
          closePlacementModal();
          setTimeout(() => window.location.reload(), 800);
        } else {
          hideLoader();
          showToast("❌ " + (data.message || "Something went wrong"), "error");
          btn.innerHTML = originalText;
          btn.disabled = false;
        }
      })
      .catch((error) => {
        console.error("Add custom task error:", error);
        hideLoader();
        showToast("❌ Something went wrong.", "error");
        btn.innerHTML = originalText;
        btn.disabled = false;
      });
  }
function dismissBurnoutCard(tier) {
    const csrfToken = getCsrfToken();
    fetch("/api/burnout/dismiss-card/", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
      body: JSON.stringify({ tier: tier }),
    })
      .then((r) => r.json())
      .then(() => {
        document.getElementById("burnoutCard")?.remove();
      })
      .catch((e) => console.error("Dismiss burnout card error:", e));
}

function startRecoveryWeek() {
    const csrfToken = getCsrfToken();
    showLoader();
    fetch("/api/burnout/start-recovery/", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
      body: JSON.stringify({}),
    })
      .then((r) => r.json())
      .then((data) => {
        hideLoader();
        if (data.status === "success") {
          showToast("Recovery Week started. Take it easy this week 💛", "success");
          setTimeout(() => window.location.reload(), 1000);
        } else {
          showToast("❌ " + (data.message || "Something went wrong"), "error");
        }
      });
}

function endRecoveryWeek() {
    const csrfToken = getCsrfToken();
    showLoader();
    fetch("/api/burnout/end-recovery/", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
      body: JSON.stringify({}),
    })
      .then((r) => r.json())
      .then((data) => {
        hideLoader();
        if (data.status === "success") {
          showToast("Recovery Week ended.", "info");
          setTimeout(() => window.location.reload(), 1000);
        }
      });
}

  window.dismissBurnoutCard = dismissBurnoutCard;
  window.startRecoveryWeek = startRecoveryWeek;
  window.endRecoveryWeek = endRecoveryWeek;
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
  window.showAddCustomTaskModal = showAddCustomTaskModal;
  window.closeCustomTaskModal = closeCustomTaskModal;
  window.proceedToPlacementModal = proceedToPlacementModal;
  window.closePlacementModal = closePlacementModal;
  window.selectPlacementMode = selectPlacementMode;
  window.onReplaceTaskChosen = onReplaceTaskChosen;
  window.selectReplaceAction = selectReplaceAction;
  window.submitCustomTask = submitCustomTask;
  window.onCustomTaskSubjectChanged = onCustomTaskSubjectChanged;
  window.onCustomTaskChapterInput = onCustomTaskChapterInput;
  window.selectChapterSuggestion = selectChapterSuggestion;
  window.skipMoodForToday = skipMoodForToday;

  document.addEventListener("DOMContentLoaded", function () {
    extraRevisionAdded = false;

    document
      .getElementById("logoutModal")
      ?.addEventListener("click", function (e) {
        if (e.target === this) closeLogoutModal();
      });

    document
      .getElementById("celebrationModal")
      ?.addEventListener("click", function (e) {
        if (e.target === this) closeCelebrationModal();
      });

    document
      .getElementById("extraRevisionModal")
      ?.addEventListener("click", function (e) {
        if (e.target === this) declineExtraRevision();
      });

    document
      .getElementById("practiceModeModal")
      ?.addEventListener("click", function (e) {
        if (e.target === this) closePracticeModal();
      });

    document
      .getElementById("moodModal")
      ?.addEventListener("click", function (e) {
        if (e.target === this) closeMoodModal();
      });

    document
      .getElementById("moodConfirmationModal")
      ?.addEventListener("click", function (e) {
        if (e.target === this) closeMoodConfirmation();
      });

    document
      .getElementById("regenerateModal")
      ?.addEventListener("click", function (e) {
        if (e.target === this) closeRegenerateModal();
      });
    document
      .getElementById("customTaskModal")
      ?.addEventListener("click", function (e) {
        if (e.target === this) closeCustomTaskModal();
      });
    document
      .getElementById("customTaskPlacementModal")
      ?.addEventListener("click", function (e) {
        if (e.target === this) closePlacementModal();
      });

    document.addEventListener("click", function (e) {
      const box = document.getElementById("chapterSuggestions");
      const input = document.getElementById("customTaskChapter");
      if (box && input && !box.contains(e.target) && e.target !== input) {
        box.style.display = "none";
      }
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        closeMoodModal();
        closeMoodConfirmation();
        closeRegenerateModal();
        closeLogoutModal();
        closeCelebrationModal();
        closeCustomTaskModal();
        closePlacementModal();

        const extraModal = document.getElementById("extraRevisionModal");
        if (extraModal && extraModal.style.display === "flex") {
          declineExtraRevision();
        }

        closePracticeModal();
      }
    });

    if (CFG.allDoneToday) {
      setTimeout(runPostCompletionFlow, 800);
    }

    if (!CFG.hasMood && !CFG.hasFullPlan) {
      setTimeout(function () {
        showMoodModal();
      }, 500);
    }

    if (CFG.isAuthenticated) {
      pollInterval = setInterval(pollPlanStatus, 8000);
      setTimeout(pollPlanStatus, 1000);

      window.addEventListener("beforeunload", function () {
        if (pollInterval) {
          clearInterval(pollInterval);
          pollInterval = null;
        }
      });

      document.addEventListener("visibilitychange", function () {
        if (!document.hidden && !stopPolling) {
          pollPlanStatus();
        }
      });
    }

    console.log(
      "%c🚀 MyApp - Dashboard",
      "font-size: 20px; font-weight: bold; color: #6C63FF;",
    );
    console.log(
      "%cWelcome to your dashboard!",
      "font-size: 14px; color: #6B6B8A;",
    );
  });
})();
