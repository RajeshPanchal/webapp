from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
import os
from admin.config import Config

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

# Use database configuration from admin/config.py
DB_CONFIG = Config.DB_CONFIG


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def get_db_connection_without_database():
    """Get database connection without specifying database (for creating database)."""
    db_config = DB_CONFIG.copy()
    db_config.pop('database', None)
    return mysql.connector.connect(**db_config)


def init_db():
    """Create database and registration table if they don't exist."""
    try:
        conn = get_db_connection_without_database()
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}`")
        cursor.execute(f"USE `{DB_CONFIG['database']}`")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS registrations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(255) NOT NULL,
                email VARCHAR(255) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                course VARCHAR(100) NOT NULL,
                message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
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
        """)
        conn.commit()
        cursor.close()
        conn.close()
        print("Database initialized successfully.")
    except Error as e:
        print(f"Error initializing database: {e}")


@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')


@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'No data provided'}), 400

    full_name = data.get('fullName', '').strip()
    email = data.get('email', '').strip()
    phone = data.get('phone', '').strip()
    course = data.get('course', '').strip()
    message = data.get('message', '').strip()

    # Server-side validation
    errors = []
    if not full_name or len(full_name) < 2:
        errors.append('Full name is required (min 2 characters)')
    if not email or '@' not in email:
        errors.append('Valid email address is required')
    if not phone or len(phone) < 10:
        errors.append('Valid phone number is required')
    if not course:
        errors.append('Please select a course')

    if errors:
        return jsonify({'success': False, 'message': ', '.join(errors)}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO registrations (full_name, email, phone, course, message)
               VALUES (%s, %s, %s, %s, %s)""",
            (full_name, email, phone, course, message)
        )
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'message': 'Your registration request has been received! We will get in touch with you shortly.'
        }), 201

    except Error as e:
        print(f"Database error: {e}")
        return jsonify({
            'success': False,
            'message': 'Something went wrong. Please try again later.'
        }), 500


@app.route('/api/courses', methods=['GET'])
def get_courses():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check if table exists
        cursor.execute("SHOW TABLES LIKE 'courses'")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            cursor.close()
            conn.close()
            return jsonify({'success': True, 'courses': [], 'message': 'Courses table not found'}), 200
        
        cursor.execute("SELECT * FROM courses ORDER BY created_at DESC")
        courses = cursor.fetchall()
        cursor.close()
        conn.close()

        # Format the data
        for course in courses:
            course['start_date'] = str(course['start_date']) if course['start_date'] else None
            course['fee'] = float(course['fee']) if course['fee'] else 0
            course['created_at'] = str(course['created_at']) if course['created_at'] else None
            course['updated_at'] = str(course['updated_at']) if course['updated_at'] else None

        print(f"Returning {len(courses)} courses")
        return jsonify({'success': True, 'courses': courses}), 200

    except Error as e:
        print(f"Database error in /api/courses: {e}")
        return jsonify({
            'success': False,
            'courses': [],
            'error': str(e)
        }), 200


if __name__ == '__main__':
    init_db()
    print("=" * 60)
    print("Starting Main Flask App (webapp)")
    print("Routes available:")
    print("  - GET  /                   (index.html)")
    print("  - GET  /api/courses        (list courses)")
    print("  - POST /api/register       (register student)")
    print("=" * 60)
    app.run(debug=True, port=5000)
