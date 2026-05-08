/* ═══════════════════════════════════════════════════════════════════════════
   Course Management System - Admin Panel JavaScript
   ═══════════════════════════════════════════════════════════════════════════ */

// ─── Configuration ──────────────────────────────────────────────────────────

const API_BASE = '';
let currentPage = 'dashboard';
let modalCallback = null;
let searchTimeout = null;

// Pagination state
const pagination = {
    courses: { page: 1, perPage: 10 },
    students: { page: 1, perPage: 10 },
    enrollments: { page: 1, perPage: 10 }
};

// ─── Auth Helpers ───────────────────────────────────────────────────────────

function getToken() {
    return localStorage.getItem('token');
}

function getHeaders() {
    return {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${getToken()}`
    };
}

function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('admin');
    window.location.href = '/';
}

function checkAuth() {
    const token = getToken();
    if (!token) {
        window.location.href = '/';
        return false;
    }
    return true;
}

// ─── Toast Notifications ────────────────────────────────────────────────────

function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
        <span>${escapeHtml(message)}</span>
    `;
    container.appendChild(toast);
    setTimeout(() => toast.classList.add('show'), 10);
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3500);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ─── Navigation ─────────────────────────────────────────────────────────────

function navigateTo(page) {
    currentPage = page;

    // Update active nav item
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.toggle('active', item.dataset.page === page);
    });

    // Show correct page
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    const targetPage = document.getElementById(`page-${page}`);
    if (targetPage) targetPage.classList.add('active');

    // Update title
    const titles = {
        'dashboard': 'Dashboard',
        'courses': 'All Courses',
        'add-course': 'Add Course',
        'students': 'All Students',
        'add-student': 'Add Student',
        'enrollments': 'Enrollments',
        'assign-course': 'Assign Course',
        'admins': 'All Admins',
        'add-admin': 'Add Admin'
    };
    document.getElementById('pageTitle').textContent = titles[page] || 'Dashboard';

    // Load page data
    switch (page) {
        case 'dashboard': loadDashboard(); break;
        case 'courses': loadCourses(); break;
        case 'students': loadStudents(); break;
        case 'enrollments': loadEnrollments(); break;
        case 'assign-course': loadEnrollmentForm(); break;
        case 'admins': loadAdmins(); break;
    }

    // Close sidebar on mobile
    document.getElementById('sidebar').classList.remove('open');
}

// ─── Sidebar Toggle ─────────────────────────────────────────────────────────

document.getElementById('menuToggle').addEventListener('click', () => {
    document.getElementById('sidebar').classList.add('open');
});

document.getElementById('sidebarClose').addEventListener('click', () => {
    document.getElementById('sidebar').classList.remove('open');
});

// Nav item clicks
document.querySelectorAll('.nav-item[data-page]').forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        navigateTo(item.dataset.page);
    });
});

// ─── Modal ──────────────────────────────────────────────────────────────────

function openModal(title, message, callback) {
    document.getElementById('modalTitle').textContent = title;
    document.getElementById('modalMessage').textContent = message;
    document.getElementById('modalOverlay').classList.add('active');
    modalCallback = callback;
}

function closeModal() {
    document.getElementById('modalOverlay').classList.remove('active');
    modalCallback = null;
}

function confirmModalAction() {
    if (modalCallback) modalCallback();
    closeModal();
}

// ─── Debounced Search ───────────────────────────────────────────────────────

function debounceSearch(type) {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => {
        pagination[type].page = 1;
        if (type === 'courses') loadCourses();
        else if (type === 'students') loadStudents();
    }, 400);
}

// ─── Dashboard ──────────────────────────────────────────────────────────────

async function loadDashboard() {
    try {
        const res = await fetch(`${API_BASE}/api/dashboard/stats`, { headers: getHeaders() });
        if (res.status === 401) return logout();
        const data = await res.json();

        document.getElementById('statCourses').textContent = data.total_courses;
        document.getElementById('statStudents').textContent = data.total_students;
        document.getElementById('statEnrollments').textContent = data.total_enrollments;
        document.getElementById('statRevenue').textContent = `₹${data.total_revenue.toLocaleString()}`;

        // Recent courses
        const coursesHtml = data.recent_courses.length
            ? data.recent_courses.map(c => `
                <tr>
                    <td>${escapeHtml(c.course_name)}</td>
                    <td>${c.duration_weeks} weeks</td>
                    <td>₹${c.fee.toLocaleString()}</td>
                </tr>
            `).join('')
            : '<tr><td colspan="3" class="text-center text-muted">No courses yet</td></tr>';
        document.getElementById('recentCoursesTable').innerHTML = coursesHtml;

        // Recent students
        const studentsHtml = data.recent_students.length
            ? data.recent_students.map(s => `
                <tr>
                    <td>${escapeHtml(s.student_name)}</td>
                    <td>${escapeHtml(s.email)}</td>
                    <td>${s.registration_date || '-'}</td>
                </tr>
            `).join('')
            : '<tr><td colspan="3" class="text-center text-muted">No students yet</td></tr>';
        document.getElementById('recentStudentsTable').innerHTML = studentsHtml;
    } catch (err) {
        showToast('Failed to load dashboard data', 'error');
    }
}

// ─── Courses ────────────────────────────────────────────────────────────────

async function loadCourses() {
    const search = document.getElementById('courseSearch')?.value || '';
    const { page, perPage } = pagination.courses;

    try {
        const res = await fetch(
            `${API_BASE}/api/courses?page=${page}&per_page=${perPage}&search=${encodeURIComponent(search)}`,
            { headers: getHeaders() }
        );
        if (res.status === 401) return logout();
        const data = await res.json();

        if (data.courses.length === 0) {
            document.getElementById('coursesTableBody').innerHTML = `
                <tr><td colspan="6" class="text-center text-muted">No courses found</td></tr>
            `;
        } else {
            document.getElementById('coursesTableBody').innerHTML = data.courses.map(c => `
                <tr>
                    <td>${c.id}</td>
                    <td><strong>${escapeHtml(c.course_name)}</strong></td>
                    <td>${c.start_date}</td>
                    <td>${c.duration_weeks} weeks</td>
                    <td>₹${c.fee.toLocaleString()}</td>
                    <td>
                        <div class="action-buttons">
                            <button class="btn-icon" onclick="editCourse(${c.id})" title="Edit">
                                <i class="fas fa-pen"></i>
                            </button>
                            <button class="btn-icon danger" onclick="deleteCourse(${c.id}, '${escapeHtml(c.course_name)}')" title="Delete">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </td>
                </tr>
            `).join('');
        }

        renderPagination('coursesPagination', data, 'courses');
    } catch (err) {
        showToast('Failed to load courses', 'error');
    }
}

async function handleCourseSubmit(e) {
    e.preventDefault();
    const btn = document.getElementById('courseSubmitBtn');
    setLoading(btn, true);

    const courseId = document.getElementById('courseId').value;
    const payload = {
        course_name: document.getElementById('courseName').value.trim(),
        description: document.getElementById('courseDescription').value.trim(),
        start_date: document.getElementById('courseStartDate').value,
        duration_weeks: document.getElementById('courseDuration').value,
        fee: document.getElementById('courseFee').value
    };

    try {
        const url = courseId ? `${API_BASE}/api/courses/${courseId}` : `${API_BASE}/api/courses`;
        const method = courseId ? 'PUT' : 'POST';

        const res = await fetch(url, {
            method,
            headers: getHeaders(),
            body: JSON.stringify(payload)
        });

        const data = await res.json();

        if (res.ok) {
            showToast(data.message || 'Course saved successfully');
            resetCourseForm();
            navigateTo('courses');
        } else {
            showToast(data.error || 'Failed to save course', 'error');
        }
    } catch (err) {
        showToast('Network error', 'error');
    } finally {
        setLoading(btn, false);
    }
}

async function editCourse(id) {
    try {
        const res = await fetch(`${API_BASE}/api/courses/${id}`, { headers: getHeaders() });
        if (res.status === 401) return logout();
        const course = await res.json();

        document.getElementById('courseId').value = course.id;
        document.getElementById('courseName').value = course.course_name;
        document.getElementById('courseDescription').value = course.description || '';
        document.getElementById('courseStartDate').value = course.start_date;
        document.getElementById('courseDuration').value = course.duration_weeks;
        document.getElementById('courseFee').value = course.fee;
        document.getElementById('courseFormTitle').innerHTML = '<i class="fas fa-edit"></i> Edit Course';

        navigateTo('add-course');
    } catch (err) {
        showToast('Failed to load course details', 'error');
    }
}

function deleteCourse(id, name) {
    openModal('Delete Course', `Are you sure you want to delete "${name}"? This action cannot be undone.`, async () => {
        try {
            const res = await fetch(`${API_BASE}/api/courses/${id}`, {
                method: 'DELETE',
                headers: getHeaders()
            });
            const data = await res.json();
            if (res.ok) {
                showToast(data.message);
                loadCourses();
            } else {
                showToast(data.error || 'Failed to delete', 'error');
            }
        } catch (err) {
            showToast('Network error', 'error');
        }
    });
}

function resetCourseForm() {
    document.getElementById('courseForm').reset();
    document.getElementById('courseId').value = '';
    document.getElementById('courseFormTitle').innerHTML = '<i class="fas fa-plus-circle"></i> Add New Course';
}

// ─── Students ───────────────────────────────────────────────────────────────

async function loadStudents() {
    const search = document.getElementById('studentSearch')?.value || '';
    const { page, perPage } = pagination.students;

    try {
        const res = await fetch(
            `${API_BASE}/api/students?page=${page}&per_page=${perPage}&search=${encodeURIComponent(search)}`,
            { headers: getHeaders() }
        );
        if (res.status === 401) return logout();
        const data = await res.json();

        if (data.students.length === 0) {
            document.getElementById('studentsTableBody').innerHTML = `
                <tr><td colspan="6" class="text-center text-muted">No students found</td></tr>
            `;
        } else {
            document.getElementById('studentsTableBody').innerHTML = data.students.map(s => `
                <tr>
                    <td>${s.id}</td>
                    <td><strong>${escapeHtml(s.student_name)}</strong></td>
                    <td>${escapeHtml(s.email)}</td>
                    <td>${escapeHtml(s.phone)}</td>
                    <td>${s.registration_date || '-'}</td>
                    <td>
                        <div class="action-buttons">
                            <button class="btn-icon" onclick="editStudent(${s.id})" title="Edit">
                                <i class="fas fa-pen"></i>
                            </button>
                            <button class="btn-icon danger" onclick="deleteStudent(${s.id}, '${escapeHtml(s.student_name)}')" title="Delete">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </td>
                </tr>
            `).join('');
        }

        renderPagination('studentsPagination', data, 'students');
    } catch (err) {
        showToast('Failed to load students', 'error');
    }
}

async function handleStudentSubmit(e) {
    e.preventDefault();
    const btn = document.getElementById('studentSubmitBtn');
    setLoading(btn, true);

    const studentId = document.getElementById('studentId').value;
    const payload = {
        student_name: document.getElementById('studentName').value.trim(),
        email: document.getElementById('studentEmail').value.trim(),
        phone: document.getElementById('studentPhone').value.trim(),
        address: document.getElementById('studentAddress').value.trim(),
        registration_date: document.getElementById('studentRegDate').value || new Date().toISOString().split('T')[0]
    };

    try {
        const url = studentId ? `${API_BASE}/api/students/${studentId}` : `${API_BASE}/api/students`;
        const method = studentId ? 'PUT' : 'POST';

        const res = await fetch(url, {
            method,
            headers: getHeaders(),
            body: JSON.stringify(payload)
        });

        const data = await res.json();

        if (res.ok) {
            showToast(data.message || 'Student saved successfully');
            resetStudentForm();
            navigateTo('students');
        } else {
            showToast(data.error || 'Failed to save student', 'error');
        }
    } catch (err) {
        showToast('Network error', 'error');
    } finally {
        setLoading(btn, false);
    }
}

async function editStudent(id) {
    try {
        const res = await fetch(`${API_BASE}/api/students/${id}`, { headers: getHeaders() });
        if (res.status === 401) return logout();
        const student = await res.json();

        document.getElementById('studentId').value = student.id;
        document.getElementById('studentName').value = student.student_name;
        document.getElementById('studentEmail').value = student.email;
        document.getElementById('studentPhone').value = student.phone;
        document.getElementById('studentAddress').value = student.address || '';
        document.getElementById('studentRegDate').value = student.registration_date || '';
        document.getElementById('studentFormTitle').innerHTML = '<i class="fas fa-user-edit"></i> Edit Student';

        navigateTo('add-student');
    } catch (err) {
        showToast('Failed to load student details', 'error');
    }
}

function deleteStudent(id, name) {
    openModal('Delete Student', `Are you sure you want to delete "${name}"? This action cannot be undone.`, async () => {
        try {
            const res = await fetch(`${API_BASE}/api/students/${id}`, {
                method: 'DELETE',
                headers: getHeaders()
            });
            const data = await res.json();
            if (res.ok) {
                showToast(data.message);
                loadStudents();
            } else {
                showToast(data.error || 'Failed to delete', 'error');
            }
        } catch (err) {
            showToast('Network error', 'error');
        }
    });
}

function resetStudentForm() {
    document.getElementById('studentForm').reset();
    document.getElementById('studentId').value = '';
    document.getElementById('studentFormTitle').innerHTML = '<i class="fas fa-user-plus"></i> Add New Student';
}

// ─── Enrollments ────────────────────────────────────────────────────────────

async function loadEnrollments() {
    const { page, perPage } = pagination.enrollments;

    try {
        const res = await fetch(
            `${API_BASE}/api/enrollments?page=${page}&per_page=${perPage}`,
            { headers: getHeaders() }
        );
        if (res.status === 401) return logout();
        const data = await res.json();

        if (data.enrollments.length === 0) {
            document.getElementById('enrollmentsTableBody').innerHTML = `
                <tr><td colspan="6" class="text-center text-muted">No enrollments yet</td></tr>
            `;
        } else {
            document.getElementById('enrollmentsTableBody').innerHTML = data.enrollments.map(e => `
                <tr>
                    <td>${e.id}</td>
                    <td><span class="badge badge-primary">${escapeHtml(e.course_name)}</span></td>
                    <td><strong>${escapeHtml(e.student_name)}</strong></td>
                    <td>${escapeHtml(e.student_email)}</td>
                    <td>${e.enrolled_at ? e.enrolled_at.split(' ')[0] : '-'}</td>
                    <td>
                        <button class="btn-icon danger" onclick="deleteEnrollment(${e.id})" title="Remove">
                            <i class="fas fa-unlink"></i>
                        </button>
                    </td>
                </tr>
            `).join('');
        }

        renderPagination('enrollmentsPagination', data, 'enrollments');
    } catch (err) {
        showToast('Failed to load enrollments', 'error');
    }
}

async function loadEnrollmentForm() {
    try {
        // Load courses for dropdown
        const coursesRes = await fetch(`${API_BASE}/api/courses?per_page=100`, { headers: getHeaders() });
        const coursesData = await coursesRes.json();

        const courseSelect = document.getElementById('enrollCourse');
        courseSelect.innerHTML = '<option value="">-- Select a Course --</option>';
        coursesData.courses.forEach(c => {
            courseSelect.innerHTML += `<option value="${c.id}">${escapeHtml(c.course_name)}</option>`;
        });

        // Load students for checkboxes
        const studentsRes = await fetch(`${API_BASE}/api/students?per_page=100`, { headers: getHeaders() });
        const studentsData = await studentsRes.json();

        const checkboxList = document.getElementById('studentCheckboxList');
        if (studentsData.students.length === 0) {
            checkboxList.innerHTML = '<p class="text-muted">No students available. Add students first.</p>';
        } else {
            checkboxList.innerHTML = studentsData.students.map(s => `
                <div class="checkbox-item">
                    <input type="checkbox" id="student_${s.id}" value="${s.id}">
                    <label for="student_${s.id}">
                        ${escapeHtml(s.student_name)}
                        <span class="student-email">${escapeHtml(s.email)}</span>
                    </label>
                </div>
            `).join('');
        }
    } catch (err) {
        showToast('Failed to load enrollment form data', 'error');
    }
}

async function handleEnrollmentSubmit(e) {
    e.preventDefault();
    const btn = document.getElementById('enrollSubmitBtn');
    setLoading(btn, true);

    const courseId = document.getElementById('enrollCourse').value;
    const checkboxes = document.querySelectorAll('#studentCheckboxList input[type="checkbox"]:checked');
    const studentIds = Array.from(checkboxes).map(cb => parseInt(cb.value));

    if (!courseId) {
        showToast('Please select a course', 'error');
        setLoading(btn, false);
        return;
    }

    if (studentIds.length === 0) {
        showToast('Please select at least one student', 'error');
        setLoading(btn, false);
        return;
    }

    try {
        const res = await fetch(`${API_BASE}/api/enrollments`, {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify({ course_id: parseInt(courseId), student_ids: studentIds })
        });

        const data = await res.json();

        if (res.ok) {
            showToast(data.message);
            if (data.errors && data.errors.length > 0) {
                data.errors.forEach(err => showToast(err, 'error'));
            }
            navigateTo('enrollments');
        } else {
            showToast(data.error || 'Failed to create enrollment', 'error');
        }
    } catch (err) {
        showToast('Network error', 'error');
    } finally {
        setLoading(btn, false);
    }
}

function deleteEnrollment(id) {
    openModal('Remove Enrollment', 'Are you sure you want to remove this enrollment?', async () => {
        try {
            const res = await fetch(`${API_BASE}/api/enrollments/${id}`, {
                method: 'DELETE',
                headers: getHeaders()
            });
            const data = await res.json();
            if (res.ok) {
                showToast(data.message);
                loadEnrollments();
            } else {
                showToast(data.error || 'Failed to remove enrollment', 'error');
            }
        } catch (err) {
            showToast('Network error', 'error');
        }
    });
}

// ─── Pagination Helper ──────────────────────────────────────────────────────

function renderPagination(containerId, data, type) {
    const container = document.getElementById(containerId);
    if (data.total_pages <= 1) {
        container.innerHTML = '';
        return;
    }

    let html = '';
    html += `<button ${data.page <= 1 ? 'disabled' : ''} onclick="goToPage('${type}', ${data.page - 1})">
        <i class="fas fa-chevron-left"></i>
    </button>`;

    const maxButtons = 5;
    let start = Math.max(1, data.page - Math.floor(maxButtons / 2));
    let end = Math.min(data.total_pages, start + maxButtons - 1);
    start = Math.max(1, end - maxButtons + 1);

    for (let i = start; i <= end; i++) {
        html += `<button class="${i === data.page ? 'active' : ''}" onclick="goToPage('${type}', ${i})">${i}</button>`;
    }

    html += `<button ${data.page >= data.total_pages ? 'disabled' : ''} onclick="goToPage('${type}', ${data.page + 1})">
        <i class="fas fa-chevron-right"></i>
    </button>`;

    container.innerHTML = html;
}

function goToPage(type, page) {
    pagination[type].page = page;
    if (type === 'courses') loadCourses();
    else if (type === 'students') loadStudents();
    else if (type === 'enrollments') loadEnrollments();
}

// ─── Loading State Helper ───────────────────────────────────────────────────

function setLoading(btn, loading) {
    const text = btn.querySelector('.btn-text');
    const loader = btn.querySelector('.btn-loader');
    if (loading) {
        text.classList.add('hidden');
        loader.classList.remove('hidden');
        btn.disabled = true;
    } else {
        text.classList.remove('hidden');
        loader.classList.add('hidden');
        btn.disabled = false;
    }
}

// ─── Admins ─────────────────────────────────────────────────────────────────

async function loadAdmins() {
    try {
        const res = await fetch(`${API_BASE}/api/admins`, { headers: getHeaders() });
        if (res.status === 401) return logout();
        const data = await res.json();

        if (data.admins.length === 0) {
            document.getElementById('adminsTableBody').innerHTML = `
                <tr><td colspan="6" class="text-center text-muted">No admins found</td></tr>
            `;
        } else {
            document.getElementById('adminsTableBody').innerHTML = data.admins.map(a => `
                <tr>
                    <td>${a.id}</td>
                    <td><strong>${escapeHtml(a.username)}</strong></td>
                    <td>${escapeHtml(a.full_name)}</td>
                    <td>${escapeHtml(a.email)}</td>
                    <td>${a.created_at ? a.created_at.split(' ')[0] : '-'}</td>
                    <td>
                        <div class="action-buttons">
                            <button class="btn-icon" onclick="editAdmin(${a.id})" title="Edit">
                                <i class="fas fa-pen"></i>
                            </button>
                            <button class="btn-icon danger" onclick="deleteAdmin(${a.id}, '${escapeHtml(a.username)}')" title="Delete">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </td>
                </tr>
            `).join('');
        }
    } catch (err) {
        showToast('Failed to load admins', 'error');
    }
}

async function handleAdminSubmit(e) {
    e.preventDefault();
    const btn = document.getElementById('adminSubmitBtn');
    setLoading(btn, true);

    const adminId = document.getElementById('adminId').value;
    const payload = {
        username: document.getElementById('adminUsername').value.trim(),
        password: document.getElementById('adminPassword').value,
        full_name: document.getElementById('adminFullName').value.trim(),
        email: document.getElementById('adminEmail').value.trim()
    };

    // For new admin, password is required
    if (!adminId && !payload.password) {
        showToast('Password is required for new admin', 'error');
        setLoading(btn, false);
        return;
    }

    try {
        const url = adminId ? `${API_BASE}/api/admins/${adminId}` : `${API_BASE}/api/admins`;
        const method = adminId ? 'PUT' : 'POST';

        const res = await fetch(url, {
            method,
            headers: getHeaders(),
            body: JSON.stringify(payload)
        });

        const data = await res.json();

        if (res.ok) {
            showToast(data.message || 'Admin saved successfully');
            resetAdminForm();
            navigateTo('admins');
        } else {
            showToast(data.error || 'Failed to save admin', 'error');
        }
    } catch (err) {
        showToast('Network error', 'error');
    } finally {
        setLoading(btn, false);
    }
}

async function editAdmin(id) {
    try {
        const res = await fetch(`${API_BASE}/api/admins/${id}`, { headers: getHeaders() });
        if (res.status === 401) return logout();
        const admin = await res.json();

        document.getElementById('adminId').value = admin.id;
        document.getElementById('adminUsername').value = admin.username;
        document.getElementById('adminFullName').value = admin.full_name;
        document.getElementById('adminEmail').value = admin.email;
        document.getElementById('adminPassword').value = '';
        document.getElementById('adminPassword').removeAttribute('required');
        document.getElementById('adminPasswordHint').classList.remove('hidden');
        document.getElementById('adminFormTitle').innerHTML = '<i class="fas fa-user-edit"></i> Edit Admin';

        navigateTo('add-admin');
    } catch (err) {
        showToast('Failed to load admin details', 'error');
    }
}

function deleteAdmin(id, username) {
    openModal('Delete Admin', `Are you sure you want to delete admin "${username}"? This action cannot be undone.`, async () => {
        try {
            const res = await fetch(`${API_BASE}/api/admins/${id}`, {
                method: 'DELETE',
                headers: getHeaders()
            });
            const data = await res.json();
            if (res.ok) {
                showToast(data.message);
                loadAdmins();
            } else {
                showToast(data.error || 'Failed to delete admin', 'error');
            }
        } catch (err) {
            showToast('Network error', 'error');
        }
    });
}

function resetAdminForm() {
    document.getElementById('adminForm').reset();
    document.getElementById('adminId').value = '';
    document.getElementById('adminPassword').setAttribute('required', '');
    document.getElementById('adminPasswordHint').classList.add('hidden');
    document.getElementById('adminFormTitle').innerHTML = '<i class="fas fa-user-cog"></i> Add New Admin';
}

// ─── Initialize ─────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    if (!checkAuth()) return;

    // Set admin name
    const admin = JSON.parse(localStorage.getItem('admin') || '{}');
    document.getElementById('adminName').textContent = admin.full_name || 'Admin';

    // Load dashboard
    loadDashboard();
});
