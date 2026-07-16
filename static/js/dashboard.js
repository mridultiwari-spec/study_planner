
function showLogoutModal() {
    document.getElementById('logoutModal').style.display = 'flex';
}

function closeLogoutModal() {
    document.getElementById('logoutModal').style.display = 'none';
}

function confirmLogout() {
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
                      document.querySelector('input[name="csrfmiddlewaretoken"]')?.value;
    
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
console.log('%c🚀 MyApp Dashboard', 'font-size: 20px; font-weight: bold; color: #6C63FF;');
console.log('%cWelcome to your dashboard!', 'font-size: 14px; color: #6B6B8A;');
console.log('%c✅ Dashboard loaded successfully', 'font-size: 12px; color: #4CAF50;');