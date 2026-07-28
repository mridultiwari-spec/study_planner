function showLogoutModal() {
  document.getElementById("logoutModal").style.display = "flex";
}

function closeLogoutModal() {
  document.getElementById("logoutModal").style.display = "none";
}

function confirmLogout() {
  const csrfToken = document.querySelector(
    'input[name="csrfmiddlewaretoken"]',
  ) ?.value;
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

document.getElementById("logoutModal").addEventListener("click", function (e) {
  if (e.target === this) closeLogoutModal();
});

function startTask(taskId) {
  showToast("🎯 Starting task... Good luck! 💪", "info");
  setTimeout(() => {
    showToast("✅ Task started! Focus and conquer! 🚀", "success");
  }, 1000);
}

function showToast(message, type = "info") {
  const container = document.getElementById("toastContainer");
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
                margin-left: auto;
                margin-right: auto;
                position: fixed;
                bottom: 2rem;
                left: 50%;
                transform: translateX(-50%);
                z-index: 99999;
            `;

  toast.textContent = message;
  document.body.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(50px)";
    toast.style.transition = "all 0.3s ease";
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

console.log(
  "%c🚀 MyApp - Dashboard",
  "font-size: 20px; font-weight: bold; color: #6C63FF;",
);
console.log("%cWelcome to your dashboard!", "font-size: 14px; color: #6B6B8A;");

function showLogoutModal() {
  document.getElementById("logoutModal").style.display = "flex";
}

function closeLogoutModal() {
  document.getElementById("logoutModal").style.display = "none";
}

function confirmLogout() {
  const csrfToken =
    document.querySelector("[name=csrfmiddlewaretoken]")?.value ||
    document.querySelector('input[name="csrfmiddlewaretoken"]')?.value;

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
console.log(
  "%c🚀 MyApp Dashboard",
  "font-size: 20px; font-weight: bold; color: #6C63FF;",
);
console.log("%cWelcome to your dashboard!", "font-size: 14px; color: #6B6B8A;");
console.log(
  "%c✅ Dashboard loaded successfully",
  "font-size: 12px; color: #4CAF50;",
);
