# Course Management System - Admin Panel

A modern, responsive admin panel for managing courses, students, and enrollments.

## Tech Stack

- **Backend:** Python Flask with REST APIs
- **Database:** PostgreSQL
- **Authentication:** JWT (JSON Web Tokens)
- **Frontend:** Vanilla JavaScript with modern CSS

## Features

- JWT-based admin authentication
- Course CRUD (Add, Edit, Update, Delete, List)
- Student CRUD (Add, Edit, Update, Delete, List)
- Course-Student enrollment (Many-to-Many)
- Dashboard with statistics
- Search and pagination on data tables
- Responsive design (mobile/tablet/desktop)
- Toast notifications
- Modal confirmations for destructive actions
- Loading states on form submissions

## Setup

### 1. Install PostgreSQL

Ensure PostgreSQL is installed and running.

### 2. Create Database

```sql
CREATE DATABASE course_management;
```

### 3. Install Python Dependencies

```bash
cd admin
pip install -r requirements.txt
```

### 4. Configure Environment (Optional)

Set environment variables or edit `config.py`:

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=course_management
export DB_USER=postgres
export DB_PASSWORD=postgres
export JWT_SECRET_KEY=your-secret-key
```

### 5. Run the Application

```bash
python app.py
```

The app will:
- Auto-create all database tables
- Create a default admin user
- Start the server at `http://localhost:5000`

### 6. Login

- **URL:** http://localhost:5000
- **Username:** `admin`
- **Password:** `admin123`

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | Admin login |
| GET | `/api/auth/me` | Get current admin |
| GET | `/api/dashboard/stats` | Dashboard statistics |
| GET | `/api/courses` | List courses (paginated) |
| POST | `/api/courses` | Create course |
| GET | `/api/courses/:id` | Get single course |
| PUT | `/api/courses/:id` | Update course |
| DELETE | `/api/courses/:id` | Delete course |
| GET | `/api/students` | List students (paginated) |
| POST | `/api/students` | Create student |
| GET | `/api/students/:id` | Get single student |
| PUT | `/api/students/:id` | Update student |
| DELETE | `/api/students/:id` | Delete student |
| GET | `/api/enrollments` | List enrollments |
| POST | `/api/enrollments` | Enroll students in course |
| DELETE | `/api/enrollments/:id` | Remove enrollment |
| GET | `/api/courses/:id/students` | Get students in a course |

## Project Structure

```
admin/
├── app.py              # Flask backend with all REST APIs
├── config.py           # Configuration settings
├── requirements.txt    # Python dependencies
├── schema.sql          # Database schema (reference)
├── README.md           # This file
├── templates/
│   ├── login.html      # Login page
│   └── dashboard.html  # Main dashboard SPA
└── static/
    ├── css/
    │   └── style.css   # All styles
    └── js/
        └── app.js      # Frontend JavaScript
```
