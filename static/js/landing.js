// ============================================================
// HAMBURGER MENU TOGGLE
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    const hamburger = document.getElementById('hamburger');
    const navLinks = document.querySelector('.nav-links');
    
    if (hamburger) {
        hamburger.addEventListener('click', function() {
            this.classList.toggle('active');
            navLinks.classList.toggle('active');
        });
    }
    
    // Close menu when a link is clicked (mobile)
    const navLinkItems = document.querySelectorAll('.nav-link');
    navLinkItems.forEach(link => {
        link.addEventListener('click', function() {
            hamburger.classList.remove('active');
            navLinks.classList.remove('active');
        });
    });
    
    // Smooth scroll for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
});

// ============================================================
// PARALLAX EFFECT FOR FLOATING ELEMENTS
// ============================================================
document.addEventListener('mousemove', function(e) {
    const elements = document.querySelectorAll('.floating-element');
    const x = (e.clientX / window.innerWidth - 0.5) * 20;
    const y = (e.clientY / window.innerHeight - 0.5) * 20;
    
    elements.forEach((el, index) => {
        const speed = (index + 1) * 0.2;
        el.style.transform = `translate(${x * speed}px, ${y * speed}px)`;
    });
});

// ============================================================
// SCROLL ANIMATION (For mobile scrolling)
// ============================================================
const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.opacity = '1';
            entry.target.style.transform = 'translateY(0)';
        }
    });
}, observerOptions);

document.querySelectorAll('.about-card').forEach(card => {
    card.style.opacity = '0';
    card.style.transform = 'translateY(30px)';
    card.style.transition = 'all 0.6s cubic-bezier(0.4, 0, 0.2, 1)';
    observer.observe(card);
});

// ============================================================
// CONSOLE WELCOME MESSAGE
// ============================================================
console.log('%c🚀 Welcome to MyApp!', 'font-size: 24px; font-weight: bold; color: #6C63FF;');
console.log('%cBuilding the future, one solution at a time.', 'font-size: 14px; color: #6B6B8A;');