from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import timedelta, datetime
import mysql.connector
from mysql.connector import Error
from config import Config

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(BASE_DIR)

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = Config.SECRET_KEY
app.config['JWT_SECRET_KEY'] = Config.JWT_SECRET_KEY
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(seconds=Config.JWT_ACCESS_TOKEN_EXPIRES)

CORS(app)
jwt = JWTManager(app)


# ─── Database Helpers ────────────────────────────────────────────────────────

def get_db():
    """Get database connection."""
    return mysql.connector.connect(**Config.DB_CONFIG)


def dict_cursor(conn):
    """Get a dictionary cursor."""
    return conn.cursor(dictionary=True)


def get_db_without_database():
    """Get database connection without specifying database (for creating database)."""
    db_config = Config.DB_CONFIG.copy()
    db_config.pop('database', None)
    return mysql.connector.connect(**db_config)


def init_db():
    """Initialize database tables."""
    # Create database if it doesn't exist
    conn = get_db_without_database()
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}`")
    conn.commit()
    cur.close()
    conn.close()

    # Now connect to the database and create tables
    conn = get_db()
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            full_name VARCHAR(255) NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            description TEXT,
            start_date DATE NOT NULL,
            duration_weeks INT NOT NULL,
            fee DECIMAL(10, 2) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_name VARCHAR(255) NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            phone VARCHAR(20) NOT NULL,
            address TEXT,
            registration_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS course_students (
            id INT AUTO_INCREMENT PRIMARY KEY,
            course_id INT NOT NULL,
            student_id INT NOT NULL,
            enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_enrollment (course_id, student_id),
            FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    ''')

    # Create default admin if not exists
    cur.execute("SELECT id FROM admins WHERE username = 'admin'")
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO admins (username, password_hash, full_name, email) VALUES (%s, %s, %s, %s)",
            ('admin', 'admin123', 'System Administrator', 'admin@coursemanager.com')
        )

    conn.commit()
    cur.close()
    conn.close()
    print("Database initialized successfully!")


# ─── Page Routes ─────────────────────────────────────────────────────────────

@app.route('/')
def index_page():
    return send_from_directory(PARENT_DIR, 'index.html')


@app.route('/login')
def login_page():
    return render_template('login.html')


@app.route('/dashboard')
def dashboard_page():
    return render_template('dashboard.html')


@app.route('/<path:filename>')
def serve_static_files(filename):
    """Serve static files (css, js, images) from parent directory."""
    # Reject API routes - they should be handled by specific route handlers
    if filename.startswith('api/'):
        from flask import abort
        abort(404)
    
    file_path = os.path.join(PARENT_DIR, filename)
    if os.path.isfile(file_path):
        return send_from_directory(PARENT_DIR, filename)
    return 'Not Found', 404


# ─── Auth API ────────────────────────────────────────────────────────────────

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request body'}), 400

    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400

    conn = get_db()
    cur = dict_cursor(conn)
    cur.execute("SELECT * FROM admins WHERE username = %s", (username,))
    admin = cur.fetchone()
    cur.close()
    conn.close()

    if not admin or admin['password_hash'] != password:
        return jsonify({'error': 'Invalid credentials'}), 401

    access_token = create_access_token(identity=str(admin['id']))
    return jsonify({
        'token': access_token,
        'admin': {
            'id': admin['id'],
            'username': admin['username'],
            'full_name': admin['full_name'],
            'email': admin['email']
        }
    }), 200


@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_current_admin():
    admin_id = get_jwt_identity()
    conn = get_db()
    cur = dict_cursor(conn)
    cur.execute("SELECT id, username, full_name, email FROM admins WHERE id = %s", (admin_id,))
    admin = cur.fetchone()
    cur.close()
    conn.close()

    if not admin:
        return jsonify({'error': 'Admin not found'}), 404
    return jsonify(admin), 200


# ─── Admin Management API ────────────────────────────────────────────────────

@app.route('/api/admins', methods=['GET'])
@jwt_required()
def get_admins():
    conn = get_db()
    cur = dict_cursor(conn)
    cur.execute("SELECT id, username, full_name, email, created_at FROM admins ORDER BY id DESC")
    admins = cur.fetchall()
    cur.close()
    conn.close()

    for a in admins:
        a['created_at'] = str(a['created_at']) if a['created_at'] else None

    return jsonify({'admins': admins}), 200


@app.route('/api/admins', methods=['POST'])
@jwt_required()
def create_admin():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request body'}), 400

    required_fields = ['username', 'password', 'full_name', 'email']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    conn = get_db()
    cur = dict_cursor(conn)

    # Check duplicate username
    cur.execute("SELECT id FROM admins WHERE username = %s", (data['username'],))
    if cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'An admin with this username already exists'}), 409

    # Check duplicate email
    cur.execute("SELECT id FROM admins WHERE email = %s", (data['email'],))
    if cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'An admin with this email already exists'}), 409

    cur.execute(
        "INSERT INTO admins (username, password_hash, full_name, email) VALUES (%s, %s, %s, %s)",
        (data['username'], data['password'], data['full_name'], data['email'])
    )
    conn.commit()
    admin_id = cur.lastrowid

    cur.execute("SELECT id, username, full_name, email, created_at FROM admins WHERE id = %s", (admin_id,))
    admin = cur.fetchone()
    cur.close()
    conn.close()

    admin['created_at'] = str(admin['created_at'])

    return jsonify({'message': 'Admin created successfully', 'admin': admin}), 201


@app.route('/api/admins/<int:admin_id>', methods=['GET'])
@jwt_required()
def get_admin(admin_id):
    conn = get_db()
    cur = dict_cursor(conn)
    cur.execute("SELECT id, username, full_name, email, created_at FROM admins WHERE id = %s", (admin_id,))
    admin = cur.fetchone()
    cur.close()
    conn.close()

    if not admin:
        return jsonify({'error': 'Admin not found'}), 404

    admin['created_at'] = str(admin['created_at'])
    return jsonify(admin), 200


@app.route('/api/admins/<int:admin_id>', methods=['PUT'])
@jwt_required()
def update_admin(admin_id):
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request body'}), 400

    conn = get_db()
    cur = dict_cursor(conn)

    cur.execute("SELECT id FROM admins WHERE id = %s", (admin_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'Admin not found'}), 404

    # Check duplicate username (exclude current)
    cur.execute("SELECT id FROM admins WHERE username = %s AND id != %s", (data['username'], admin_id))
    if cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'An admin with this username already exists'}), 409

    # Check duplicate email (exclude current)
    cur.execute("SELECT id FROM admins WHERE email = %s AND id != %s", (data['email'], admin_id))
    if cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'An admin with this email already exists'}), 409

    if data.get('password'):
        cur.execute(
            "UPDATE admins SET username = %s, password_hash = %s, full_name = %s, email = %s WHERE id = %s",
            (data['username'], data['password'], data['full_name'], data['email'], admin_id)
        )
    else:
        cur.execute(
            "UPDATE admins SET username = %s, full_name = %s, email = %s WHERE id = %s",
            (data['username'], data['full_name'], data['email'], admin_id)
        )
    conn.commit()

    cur.execute("SELECT id, username, full_name, email, created_at FROM admins WHERE id = %s", (admin_id,))
    admin = cur.fetchone()
    cur.close()
    conn.close()

    admin['created_at'] = str(admin['created_at'])
    return jsonify({'message': 'Admin updated successfully', 'admin': admin}), 200


@app.route('/api/admins/<int:admin_id>', methods=['DELETE'])
@jwt_required()
def delete_admin(admin_id):
    # Prevent deleting yourself
    current_admin_id = int(get_jwt_identity())
    if current_admin_id == admin_id:
        return jsonify({'error': 'You cannot delete your own account'}), 400

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT id FROM admins WHERE id = %s", (admin_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'Admin not found'}), 404

    cur.execute("DELETE FROM admins WHERE id = %s", (admin_id,))
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({'message': 'Admin deleted successfully'}), 200


# ─── Course API ──────────────────────────────────────────────────────────────

@app.route('/api/courses', methods=['GET'])
def get_courses():
    search = request.args.get('search', '')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    offset = (page - 1) * per_page

    conn = get_db()
    cur = dict_cursor(conn)

    if search:
        search_param = f'%{search}%'
        cur.execute(
            "SELECT COUNT(*) as total FROM courses WHERE course_name LIKE %s OR description LIKE %s",
            (search_param, search_param)
        )
        total = cur.fetchone()['total']
        cur.execute(
            "SELECT * FROM courses WHERE course_name LIKE %s OR description LIKE %s ORDER BY id DESC LIMIT %s OFFSET %s",
            (search_param, search_param, per_page, offset)
        )
    else:
        cur.execute("SELECT COUNT(*) as total FROM courses")
        total = cur.fetchone()['total']
        cur.execute("SELECT * FROM courses ORDER BY id DESC LIMIT %s OFFSET %s", (per_page, offset))

    courses = cur.fetchall()
    cur.close()
    conn.close()

    for course in courses:
        course['start_date'] = str(course['start_date']) if course['start_date'] else None
        course['fee'] = float(course['fee']) if course['fee'] else 0
        course['created_at'] = str(course['created_at']) if course['created_at'] else None
        course['updated_at'] = str(course['updated_at']) if course['updated_at'] else None

    return jsonify({
        'success': True,
        'courses': courses,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page
    }), 200


@app.route('/api/courses', methods=['POST'])
@jwt_required()
def create_course():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request body'}), 400

    required_fields = ['course_name', 'start_date', 'duration_weeks', 'fee']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    conn = get_db()
    cur = dict_cursor(conn)
    cur.execute(
        """INSERT INTO courses (course_name, description, start_date, duration_weeks, fee)
           VALUES (%s, %s, %s, %s, %s)""",
        (data['course_name'], data.get('description', ''), data['start_date'],
         int(data['duration_weeks']), float(data['fee']))
    )
    conn.commit()
    course_id = cur.lastrowid

    cur.execute("SELECT * FROM courses WHERE id = %s", (course_id,))
    course = cur.fetchone()
    cur.close()
    conn.close()

    course['start_date'] = str(course['start_date'])
    course['fee'] = float(course['fee'])
    course['created_at'] = str(course['created_at'])
    course['updated_at'] = str(course['updated_at'])

    return jsonify({'message': 'Course created successfully', 'course': course}), 201


@app.route('/api/courses/<int:course_id>', methods=['GET'])
@jwt_required()
def get_course(course_id):
    conn = get_db()
    cur = dict_cursor(conn)
    cur.execute("SELECT * FROM courses WHERE id = %s", (course_id,))
    course = cur.fetchone()
    cur.close()
    conn.close()

    if not course:
        return jsonify({'error': 'Course not found'}), 404

    course['start_date'] = str(course['start_date'])
    course['fee'] = float(course['fee'])
    course['created_at'] = str(course['created_at'])
    course['updated_at'] = str(course['updated_at'])

    return jsonify(course), 200


@app.route('/api/courses/<int:course_id>', methods=['PUT'])
@jwt_required()
def update_course(course_id):
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request body'}), 400

    conn = get_db()
    cur = dict_cursor(conn)

    cur.execute("SELECT id FROM courses WHERE id = %s", (course_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'Course not found'}), 404

    cur.execute(
        """UPDATE courses SET course_name = %s, description = %s, start_date = %s,
           duration_weeks = %s, fee = %s WHERE id = %s""",
        (data['course_name'], data.get('description', ''), data['start_date'],
         int(data['duration_weeks']), float(data['fee']), course_id)
    )
    conn.commit()

    cur.execute("SELECT * FROM courses WHERE id = %s", (course_id,))
    course = cur.fetchone()
    cur.close()
    conn.close()

    course['start_date'] = str(course['start_date'])
    course['fee'] = float(course['fee'])
    course['created_at'] = str(course['created_at'])
    course['updated_at'] = str(course['updated_at'])

    return jsonify({'message': 'Course updated successfully', 'course': course}), 200


@app.route('/api/courses/<int:course_id>', methods=['DELETE'])
@jwt_required()
def delete_course(course_id):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT id FROM courses WHERE id = %s", (course_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'Course not found'}), 404

    cur.execute("DELETE FROM courses WHERE id = %s", (course_id,))
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({'message': 'Course deleted successfully'}), 200


# ─── Student API ─────────────────────────────────────────────────────────────

@app.route('/api/students', methods=['GET'])
@jwt_required()
def get_students():
    search = request.args.get('search', '')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    offset = (page - 1) * per_page

    conn = get_db()
    cur = dict_cursor(conn)

    if search:
        search_param = f'%{search}%'
        cur.execute(
            "SELECT COUNT(*) as total FROM students WHERE student_name LIKE %s OR email LIKE %s",
            (search_param, search_param)
        )
        total = cur.fetchone()['total']
        cur.execute(
            "SELECT * FROM students WHERE student_name LIKE %s OR email LIKE %s ORDER BY id DESC LIMIT %s OFFSET %s",
            (search_param, search_param, per_page, offset)
        )
    else:
        cur.execute("SELECT COUNT(*) as total FROM students")
        total = cur.fetchone()['total']
        cur.execute("SELECT * FROM students ORDER BY id DESC LIMIT %s OFFSET %s", (per_page, offset))

    students = cur.fetchall()
    cur.close()
    conn.close()

    for student in students:
        student['registration_date'] = str(student['registration_date']) if student['registration_date'] else None
        student['created_at'] = str(student['created_at']) if student['created_at'] else None
        student['updated_at'] = str(student['updated_at']) if student['updated_at'] else None

    return jsonify({
        'students': students,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page
    }), 200


@app.route('/api/students', methods=['POST'])
@jwt_required()
def create_student():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request body'}), 400

    required_fields = ['student_name', 'email', 'phone']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    conn = get_db()
    cur = dict_cursor(conn)

    # Check duplicate email
    cur.execute("SELECT id FROM students WHERE email = %s", (data['email'],))
    if cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'A student with this email already exists'}), 409

    cur.execute(
        """INSERT INTO students (student_name, email, phone, address, registration_date)
           VALUES (%s, %s, %s, %s, %s)""",
        (data['student_name'], data['email'], data['phone'],
         data.get('address', ''), data.get('registration_date', datetime.now().strftime('%Y-%m-%d')))
    )
    conn.commit()
    student_id = cur.lastrowid

    cur.execute("SELECT * FROM students WHERE id = %s", (student_id,))
    student = cur.fetchone()
    cur.close()
    conn.close()

    student['registration_date'] = str(student['registration_date'])
    student['created_at'] = str(student['created_at'])
    student['updated_at'] = str(student['updated_at'])

    return jsonify({'message': 'Student created successfully', 'student': student}), 201


@app.route('/api/students/<int:student_id>', methods=['GET'])
@jwt_required()
def get_student(student_id):
    conn = get_db()
    cur = dict_cursor(conn)
    cur.execute("SELECT * FROM students WHERE id = %s", (student_id,))
    student = cur.fetchone()
    cur.close()
    conn.close()

    if not student:
        return jsonify({'error': 'Student not found'}), 404

    student['registration_date'] = str(student['registration_date'])
    student['created_at'] = str(student['created_at'])
    student['updated_at'] = str(student['updated_at'])

    return jsonify(student), 200


@app.route('/api/students/<int:student_id>', methods=['PUT'])
@jwt_required()
def update_student(student_id):
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request body'}), 400

    conn = get_db()
    cur = dict_cursor(conn)

    cur.execute("SELECT id FROM students WHERE id = %s", (student_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'Student not found'}), 404

    # Check duplicate email (exclude current student)
    cur.execute("SELECT id FROM students WHERE email = %s AND id != %s", (data['email'], student_id))
    if cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'A student with this email already exists'}), 409

    cur.execute(
        """UPDATE students SET student_name = %s, email = %s, phone = %s,
           address = %s, registration_date = %s WHERE id = %s""",
        (data['student_name'], data['email'], data['phone'],
         data.get('address', ''), data.get('registration_date'), student_id)
    )
    conn.commit()

    cur.execute("SELECT * FROM students WHERE id = %s", (student_id,))
    student = cur.fetchone()
    cur.close()
    conn.close()

    student['registration_date'] = str(student['registration_date'])
    student['created_at'] = str(student['created_at'])
    student['updated_at'] = str(student['updated_at'])

    return jsonify({'message': 'Student updated successfully', 'student': student}), 200


@app.route('/api/students/<int:student_id>', methods=['DELETE'])
@jwt_required()
def delete_student(student_id):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT id FROM students WHERE id = %s", (student_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'Student not found'}), 404

    cur.execute("DELETE FROM students WHERE id = %s", (student_id,))
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({'message': 'Student deleted successfully'}), 200


# ─── Course Registration (Enrollment) API ────────────────────────────────────

@app.route('/api/enrollments', methods=['GET'])
@jwt_required()
def get_enrollments():
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    offset = (page - 1) * per_page

    conn = get_db()
    cur = dict_cursor(conn)

    cur.execute("SELECT COUNT(*) as total FROM course_students")
    total = cur.fetchone()['total']

    cur.execute("""
        SELECT cs.id, cs.course_id, cs.student_id, cs.enrolled_at,
               c.course_name, s.student_name, s.email as student_email
        FROM course_students cs
        JOIN courses c ON cs.course_id = c.id
        JOIN students s ON cs.student_id = s.id
        ORDER BY cs.enrolled_at DESC
        LIMIT %s OFFSET %s
    """, (per_page, offset))

    enrollments = cur.fetchall()
    cur.close()
    conn.close()

    for e in enrollments:
        e['enrolled_at'] = str(e['enrolled_at']) if e['enrolled_at'] else None

    return jsonify({
        'enrollments': enrollments,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page
    }), 200


@app.route('/api/enrollments', methods=['POST'])
@jwt_required()
def create_enrollment():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request body'}), 400

    course_id = data.get('course_id')
    student_ids = data.get('student_ids', [])

    if not course_id:
        return jsonify({'error': 'course_id is required'}), 400
    if not student_ids:
        return jsonify({'error': 'At least one student_id is required'}), 400

    conn = get_db()
    cur = dict_cursor(conn)

    # Verify course exists
    cur.execute("SELECT id FROM courses WHERE id = %s", (course_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'Course not found'}), 404

    enrolled = []
    errors = []

    for student_id in student_ids:
        # Verify student exists
        cur.execute("SELECT id FROM students WHERE id = %s", (student_id,))
        if not cur.fetchone():
            errors.append(f'Student {student_id} not found')
            continue

        # Check if already enrolled
        cur.execute(
            "SELECT id FROM course_students WHERE course_id = %s AND student_id = %s",
            (course_id, student_id)
        )
        if cur.fetchone():
            errors.append(f'Student {student_id} is already enrolled in this course')
            continue

        cur.execute(
            "INSERT INTO course_students (course_id, student_id) VALUES (%s, %s)",
            (course_id, student_id)
        )
        enrolled.append(student_id)

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({
        'message': f'{len(enrolled)} student(s) enrolled successfully',
        'enrolled': enrolled,
        'errors': errors
    }), 201


@app.route('/api/enrollments/<int:enrollment_id>', methods=['DELETE'])
@jwt_required()
def delete_enrollment(enrollment_id):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT id FROM course_students WHERE id = %s", (enrollment_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({'error': 'Enrollment not found'}), 404

    cur.execute("DELETE FROM course_students WHERE id = %s", (enrollment_id,))
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({'message': 'Enrollment removed successfully'}), 200


@app.route('/api/courses/<int:course_id>/students', methods=['GET'])
@jwt_required()
def get_course_students(course_id):
    conn = get_db()
    cur = dict_cursor(conn)

    cur.execute("""
        SELECT s.*, cs.enrolled_at
        FROM students s
        JOIN course_students cs ON s.id = cs.student_id
        WHERE cs.course_id = %s
        ORDER BY cs.enrolled_at DESC
    """, (course_id,))

    students = cur.fetchall()
    cur.close()
    conn.close()

    for s in students:
        s['registration_date'] = str(s['registration_date']) if s['registration_date'] else None
        s['created_at'] = str(s['created_at']) if s['created_at'] else None
        s['updated_at'] = str(s['updated_at']) if s['updated_at'] else None
        s['enrolled_at'] = str(s['enrolled_at']) if s['enrolled_at'] else None

    return jsonify({'students': students}), 200


# ─── Dashboard Stats API ─────────────────────────────────────────────────────

@app.route('/api/dashboard/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    conn = get_db()
    cur = dict_cursor(conn)

    cur.execute("SELECT COUNT(*) as count FROM courses")
    total_courses = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) as count FROM students")
    total_students = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) as count FROM course_students")
    total_enrollments = cur.fetchone()['count']

    cur.execute("SELECT COALESCE(SUM(fee), 0) as total FROM courses")
    total_revenue = float(cur.fetchone()['total'])

    # Recent courses
    cur.execute("SELECT * FROM courses ORDER BY created_at DESC LIMIT 5")
    recent_courses = cur.fetchall()
    for c in recent_courses:
        c['start_date'] = str(c['start_date']) if c['start_date'] else None
        c['fee'] = float(c['fee']) if c['fee'] else 0
        c['created_at'] = str(c['created_at']) if c['created_at'] else None
        c['updated_at'] = str(c['updated_at']) if c['updated_at'] else None

    # Recent students
    cur.execute("SELECT * FROM students ORDER BY created_at DESC LIMIT 5")
    recent_students = cur.fetchall()
    for s in recent_students:
        s['registration_date'] = str(s['registration_date']) if s['registration_date'] else None
        s['created_at'] = str(s['created_at']) if s['created_at'] else None
        s['updated_at'] = str(s['updated_at']) if s['updated_at'] else None

    cur.close()
    conn.close()

    return jsonify({
        'total_courses': total_courses,
        'total_students': total_students,
        'total_enrollments': total_enrollments,
        'total_revenue': total_revenue,
        'recent_courses': recent_courses,
        'recent_students': recent_students
    }), 200


# ─── Database Init Route (call manually when ready) ─────────────────────────

@app.route('/api/init-db', methods=['POST'])
def initialize_database():
    try:
        init_db()
        return jsonify({'message': 'Database initialized successfully'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ─── Swagger API Docs ────────────────────────────────────────────────────────

@app.route('/api/docs')
def swagger_ui():
    return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>API Documentation - Course Management</title>
    <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5.11.0/swagger-ui.css">
    <style>
        body { margin: 0; padding: 0; }
        .topbar { display: none; }
    </style>
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="https://unpkg.com/swagger-ui-dist@5.11.0/swagger-ui-bundle.js"></script>
    <script>
        SwaggerUIBundle({
            url: "/static/swagger.json",
            dom_id: "#swagger-ui",
            presets: [SwaggerUIBundle.presets.apis, SwaggerUIBundle.SwaggerUIStandalonePreset],
            layout: "BaseLayout",
            deepLinking: true
        });
    </script>
</body>
</html>'''


# ─── Main ────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    app.run(debug=True, port=5000)
