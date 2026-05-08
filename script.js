// ==================== DOM ELEMENTS ====================
const header = document.getElementById('header');
const hamburger = document.getElementById('hamburger');
const navLinks = document.getElementById('navLinks');
const backToTop = document.getElementById('backToTop');
const registrationForm = document.getElementById('registrationForm');
const successMessage = document.getElementById('successMessage');

// ==================== MOBILE NAVIGATION ====================
hamburger.addEventListener('click', () => {
    hamburger.classList.toggle('active');
    navLinks.classList.toggle('active');
});

// Close mobile menu when a link is clicked
navLinks.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', () => {
        hamburger.classList.remove('active');
        navLinks.classList.remove('active');
    });
});

// ==================== STICKY HEADER ====================
window.addEventListener('scroll', () => {
    if (window.scrollY > 50) {
        header.classList.add('scrolled');
    } else {
        header.classList.remove('scrolled');
    }

    // Back to top button visibility
    if (window.scrollY > 500) {
        backToTop.classList.add('visible');
    } else {
        backToTop.classList.remove('visible');
    }
});

// ==================== BACK TO TOP ====================
backToTop.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
});

// ==================== SCROLL ANIMATIONS ====================
const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const scrollObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add('visible');
        }
    });
}, observerOptions);

// Add scroll animation to cards and sections
document.querySelectorAll(
    '.service-card, .course-card, .feature-card, .testimonial-card, ' +
    '.highlight-item, .about-content, .contact-wrapper'
).forEach(el => {
    el.classList.add('scroll-animate');
    scrollObserver.observe(el);
});

// ==================== FORM VALIDATION ====================
registrationForm.addEventListener('submit', (e) => {
    e.preventDefault();

    // Clear previous errors
    clearErrors();

    // Get form values
    const fullName = document.getElementById('fullName').value.trim();
    const email = document.getElementById('email').value.trim();
    const phone = document.getElementById('phone').value.trim();
    const course = document.getElementById('course').value;
    const message = document.getElementById('message').value.trim();

    let isValid = true;

    // Validate Full Name
    if (!fullName) {
        showError('fullName', 'nameError', 'Full name is required');
        isValid = false;
    } else if (fullName.length < 2) {
        showError('fullName', 'nameError', 'Name must be at least 2 characters');
        isValid = false;
    }

    // Validate Email
    if (!email) {
        showError('email', 'emailError', 'Email address is required');
        isValid = false;
    } else if (!isValidEmail(email)) {
        showError('email', 'emailError', 'Please enter a valid email address');
        isValid = false;
    }

    // Validate Phone
    if (!phone) {
        showError('phone', 'phoneError', 'Phone number is required');
        isValid = false;
    } else if (!isValidPhone(phone)) {
        showError('phone', 'phoneError', 'Please enter a valid phone number (10+ digits)');
        isValid = false;
    }

    // Validate Course Selection
    if (!course) {
        showError('course', 'courseError', 'Please select a course');
        isValid = false;
    }

    // If all valid, send to backend
    if (isValid) {
        const submitBtn = registrationForm.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Submitting...';

        fetch('/api/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ fullName, email, phone, course, message })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                successMessage.classList.add('show');
                registrationForm.reset();
            } else {
                alert(data.message || 'Registration failed. Please try again.');
            }
        })
        .catch(() => {
            alert('Network error. Please check your connection and try again.');
        })
        .finally(() => {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fas fa-paper-plane"></i> Submit Registration';
        });
    }
});

// Helper: Show error for a field
function showError(inputId, errorId, message) {
    const input = document.getElementById(inputId);
    const error = document.getElementById(errorId);
    input.classList.add('error');
    error.textContent = message;
}

// Helper: Clear all errors
function clearErrors() {
    document.querySelectorAll('.error-message').forEach(el => {
        el.textContent = '';
    });
    document.querySelectorAll('.form-group input, .form-group select').forEach(el => {
        el.classList.remove('error');
    });
}

// Helper: Validate email format
function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

// Helper: Validate phone number
function isValidPhone(phone) {
    const phoneRegex = /^[\d\s\-+()]{10,}$/;
    return phoneRegex.test(phone);
}

// ==================== ACTIVE NAV LINK HIGHLIGHT ====================
const sections = document.querySelectorAll('section[id]');

window.addEventListener('scroll', () => {
    const scrollPos = window.scrollY + 100;

    sections.forEach(section => {
        const sectionTop = section.offsetTop;
        const sectionHeight = section.offsetHeight;
        const sectionId = section.getAttribute('id');

        if (scrollPos >= sectionTop && scrollPos < sectionTop + sectionHeight) {
            navLinks.querySelectorAll('a').forEach(link => {
                link.classList.remove('active');
                if (link.getAttribute('href') === `#${sectionId}`) {
                    link.classList.add('active');
                }
            });
        }
    });
});

// ==================== HERO TYPEWRITER EFFECT ====================
const typewriterEl = document.getElementById('typewriter');
const words = ['Technology', 'AI & ML', 'Data Science', 'Deep Learning', 'Innovation'];
let wordIndex = 0;
let charIndex = 0;
let isDeleting = false;

function typeEffect() {
    const currentWord = words[wordIndex];

    if (isDeleting) {
        typewriterEl.textContent = currentWord.substring(0, charIndex - 1);
        charIndex--;
    } else {
        typewriterEl.textContent = currentWord.substring(0, charIndex + 1);
        charIndex++;
    }

    let speed = isDeleting ? 50 : 100;

    if (!isDeleting && charIndex === currentWord.length) {
        speed = 2000; // Pause at end
        isDeleting = true;
    } else if (isDeleting && charIndex === 0) {
        isDeleting = false;
        wordIndex = (wordIndex + 1) % words.length;
        speed = 400;
    }

    setTimeout(typeEffect, speed);
}

typeEffect();

// ==================== FLOATING PARTICLES ====================
function createParticles() {
    const container = document.getElementById('heroParticles');
    if (!container) return;
    const particleCount = 25;

    for (let i = 0; i < particleCount; i++) {
        const particle = document.createElement('div');
        particle.classList.add('particle');
        const size = Math.random() * 6 + 2;
        particle.style.width = size + 'px';
        particle.style.height = size + 'px';
        particle.style.left = Math.random() * 100 + '%';
        particle.style.animationDuration = (Math.random() * 15 + 10) + 's';
        particle.style.animationDelay = (Math.random() * 10) + 's';
        particle.style.opacity = Math.random() * 0.5 + 0.1;
        container.appendChild(particle);
    }
}

createParticles();

// ==================== STAT COUNTER ANIMATION ====================
function animateCounters() {
    const counters = document.querySelectorAll('.stat-number[data-target]');
    counters.forEach(counter => {
        const target = +counter.getAttribute('data-target');
        const duration = 2000;
        const start = performance.now();

        function updateCounter(currentTime) {
            const elapsed = currentTime - start;
            const progress = Math.min(elapsed / duration, 1);
            // Ease out cubic
            const eased = 1 - Math.pow(1 - progress, 3);
            counter.textContent = Math.floor(eased * target);

            if (progress < 1) {
                requestAnimationFrame(updateCounter);
            } else {
                counter.textContent = target;
            }
        }

        requestAnimationFrame(updateCounter);
    });
}

// Trigger counter animation when stats section is visible
const statsSection = document.querySelector('.hero-stats');
let statsAnimated = false;

const statsObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting && !statsAnimated) {
            statsAnimated = true;
            animateCounters();
        }
    });
}, { threshold: 0.5 });

if (statsSection) {
    statsObserver.observe(statsSection);
}

// ==================== LOAD COURSES DYNAMICALLY ====================
function loadCourses() {
    console.log('Loading courses...');
    fetch('/api/courses')
        .then(response => {
            console.log('Response status:', response.status);
            return response.json();
        })
        .then(data => {
            console.log('Courses data received:', data);
            if (data.success && data.courses) {
                console.log('Populating with', data.courses.length, 'courses');
                populateCoursesGrid(data.courses);
                populateCourseSelect(data.courses);
            } else {
                console.log('No success or empty courses');
                showNoCourses();
            }
        })
        .catch(error => {
            console.error('Error loading courses:', error);
            showCoursesError();
        });
}

function populateCoursesGrid(courses) {
    const coursesGrid = document.getElementById('coursesGrid');
    console.log('coursesGrid element:', coursesGrid);
    if (!coursesGrid) {
        console.error('coursesGrid element not found');
        return;
    }

    if (courses.length === 0) {
        coursesGrid.innerHTML = '<div class="no-courses">No courses available at the moment. Please check back later.</div>';
        return;
    }

    coursesGrid.innerHTML = '';
    courses.forEach(course => {
        const courseCard = createCourseCard(course);
        coursesGrid.appendChild(courseCard);
    });

    // Apply scroll animations to newly created cards
    const newCards = coursesGrid.querySelectorAll('.course-card');
    console.log('Created', newCards.length, 'course cards');
    newCards.forEach(card => {
        card.classList.add('scroll-animate');
        scrollObserver.observe(card);
    });
}

function populateCourseSelect(courses) {
    const courseSelect = document.getElementById('course');
    if (!courseSelect) return;

    // Clear existing options except the first one
    courseSelect.innerHTML = '<option value="">Select a course</option>';

    courses.forEach(course => {
        const option = document.createElement('option');
        option.value = course.course_name;
        option.textContent = course.course_name;
        courseSelect.appendChild(option);
    });
}

function showNoCourses() {
    const coursesGrid = document.getElementById('coursesGrid');
    if (coursesGrid) {
        coursesGrid.innerHTML = '<div class="no-courses">No courses available at the moment. Please check back later.</div>';
    }
    populateCourseSelect([]);
}

function showCoursesError() {
    const coursesGrid = document.getElementById('coursesGrid');
    if (coursesGrid) {
        coursesGrid.innerHTML = '<div class="error">Failed to load courses. Please try again later.</div>';
    }
}

function createCourseCard(course) {
    const card = document.createElement('div');
    card.className = 'course-card scroll-animate';

    // Determine icon based on course name
    const iconClass = getCourseIcon(course.course_name);

    // Format fee
    const fee = course.fee ? `₹${course.fee.toLocaleString()}` : 'Contact for pricing';

    // Format start date
    const startDate = course.start_date ? new Date(course.start_date).toLocaleDateString() : 'TBA';

    console.log('Creating card for:', course.course_name, 'with icon:', iconClass);

    card.innerHTML = `
        <div class="course-icon">
            <i class="${iconClass}"></i>
        </div>
        <div class="course-badge">New</div>
        <h3>${course.course_name}</h3>
        <p>${course.description || 'Comprehensive training program designed for modern learners.'}</p>
        <div class="course-meta">
            <span><i class="fas fa-clock"></i> ${course.duration_weeks || 'TBA'} Weeks</span>
            <span><i class="fas fa-calendar"></i> Starts ${startDate}</span>
            <span><i class="fas course-fee"></i><b> ${fee}</b></span>
        </div>
        
        <a href="#contact" class="btn btn-outline">Learn More</a>
    `;

    return card;
}

function getCourseIcon(courseName) {
    const name = courseName.toLowerCase();
    if (name.includes('artificial intelligence') || name.includes('ai')) {
        return 'fas fa-brain';
    } else if (name.includes('machine learning') || name.includes('ml')) {
        return 'fas fa-chart-line';
    } else if (name.includes('agentic') || name.includes('agent')) {
        return 'fas fa-network-wired';
    } else if (name.includes('advanced') || name.includes('technology')) {
        return 'fas fa-microchip';
    } else {
        return 'fas fa-graduation-cap';
    }
}

// Load courses when page loads
document.addEventListener('DOMContentLoaded', loadCourses);
