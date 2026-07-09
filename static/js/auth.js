document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.toggle-password').forEach(button => {
        button.addEventListener('click', function() {
            const targetId = this.dataset.target;
            const passwordInput = document.getElementById(targetId);
            
            if (passwordInput) {
                const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';
                passwordInput.setAttribute('type', type);
                const icon = this.querySelector('i');
                if (icon) {
                    icon.classList.toggle('fa-eye');
                    icon.classList.toggle('fa-eye-slash');
                }
            }
        });
    });
    const passwordInput = document.getElementById('id_password1');
    const confirmPasswordInput = document.getElementById('id_password2');
    
    if (passwordInput) {
        const requirements = document.querySelectorAll('.requirement');
        const matchIndicator = document.getElementById('passwordMatchIndicator');

        passwordInput.addEventListener('input', function() {
            const password = this.value;
            const rules = {
                length: password.length >= 8,
                uppercase: /[A-Z]/.test(password),
                lowercase: /[a-z]/.test(password),
                number: /[0-9]/.test(password),
                special: /[!@#$%^&*(),.?":{}|<>]/.test(password)
            };
            requirements.forEach(req => {
                const rule = req.dataset.rule;
                const icon = req.querySelector('i');
                
                if (rules[rule]) {
                    req.classList.remove('unmet');
                    req.classList.add('met');
                    if (icon) {
                        icon.className = 'fas fa-check-circle';
                    }
                } else {
                    req.classList.remove('met');
                    req.classList.add('unmet');
                    if (icon) {
                        icon.className = 'fas fa-circle';
                    }
                }
            });
            if (confirmPasswordInput && confirmPasswordInput.value) {
                checkPasswordMatch(password, confirmPasswordInput.value);
            }
        });
        if (confirmPasswordInput) {
            confirmPasswordInput.addEventListener('input', function() {
                const password = passwordInput ? passwordInput.value : '';
                const confirmPassword = this.value;
                checkPasswordMatch(password, confirmPassword);
            });
        }

        function checkPasswordMatch(password, confirmPassword) {
            if (!matchIndicator) return;
            
            const icon = matchIndicator.querySelector('i');
            const text = matchIndicator.querySelector('span');
            
            if (confirmPassword.length === 0) {
                matchIndicator.className = 'password-match-indicator';
                if (icon) icon.className = 'fas fa-circle';
                if (text) text.textContent = 'Passwords match';
                return;
            }
            
            if (password === confirmPassword) {
                matchIndicator.className = 'password-match-indicator match';
                if (icon) icon.className = 'fas fa-check-circle';
                if (text) text.textContent = 'Passwords match ✓';
            } else {
                matchIndicator.className = 'password-match-indicator no-match';
                if (icon) icon.className = 'fas fa-times-circle';
                if (text) text.textContent = 'Passwords do not match';
            }
        }
    }
    const authForm = document.querySelector('.auth-form');
    
    if (authForm) {
        const pwd1 = document.getElementById('id_password1');
        const pwd2 = document.getElementById('id_password2');
        
        if (pwd1 && pwd2) {
            authForm.addEventListener('submit', function(e) {
                const password = pwd1.value;
                const confirmPassword = pwd2.value;
                if (password !== confirmPassword) {
                    e.preventDefault();
                    
                    pwd2.classList.add('error');
                    pwd2.focus();
                    let errorDiv = document.querySelector('.field-error.password-match-error');
                    if (!errorDiv) {
                        errorDiv = document.createElement('div');
                        errorDiv.className = 'field-error password-match-error';
                        errorDiv.innerHTML = '<i class="fas fa-exclamation-circle"></i> Passwords do not match.';
                        pwd2.parentElement.after(errorDiv);
                    }
                }
            });
            pwd2.addEventListener('input', function() {
                this.classList.remove('error');
                const errorDiv = document.querySelector('.field-error.password-match-error');
                if (errorDiv) {
                    errorDiv.remove();
                }
            });
        }
    }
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
    console.log('%c🚀 MyApp - Authentication', 'font-size: 20px; font-weight: bold; color: #6C63FF;');
    console.log('%cSecure and production-ready authentication', 'font-size: 14px; color: #6B6B8A;');
});