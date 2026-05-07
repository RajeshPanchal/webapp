from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
import os

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

# MySQL configuration
DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'localhost'),
    'user': os.environ.get('DB_USER', 'root'),
    'password': os.environ.get('DB_PASSWORD', 'Panchal@1234'),
    'database': os.environ.get('DB_NAME', 'launchtoai'),
    'port': int(os.environ.get('DB_PORT', 3306))
}


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def init_db():
    """Create database and registration table if they don't exist."""
    try:
        conn = mysql.connector.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            port=DB_CONFIG['port']
        )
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


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
