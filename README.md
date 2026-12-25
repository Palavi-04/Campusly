# Campusly — College Event & Club Management System

---

## Table of Contents

- [About the Project](#about-the-project)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Database Design](#database-design)
- [Setup Instructions](#setup-instructions)
- [Demo Login Credentials](#demo-login-credentials)
- [Page Flow](#page-flow)
- [Security](#security)
- [Future Enhancements](#future-enhancements)
- [References](#references)
- [GitHub Repository](#github-repository)

---

## About the Project

Managing college clubs, event registrations and attendance manually can lead to scattered information and unnecessary administrative work. **Campusly** is a full-stack web application designed to bring these activities together on a single platform.

Students can discover events, register and participate in college activities. Club leaders and administrators have dedicated roles for managing campus activities.

---

## Features

### Student Features
- User registration and login
- Browse college clubs and events
- Event registration
- QR-based attendance
- Event feedback

### Club Leader and Administrator Features
- Role-based access
- Club and event management
- Attendance and participation management

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Django |
| Database | SQLite |
| Database Access | Django ORM |
| Local Server | Django development server |

---

## Project Structure

```text
Campusly/
├── backend/              # Django backend
├── css/                  # Stylesheets
├── includes/             # Shared components
├── js/                   # JavaScript files
├── src/                  # Frontend source files
├── .env.example          # Example environment configuration
├── README.md             # Project documentation
├── requirements-dev.txt  # Development and testing dependencies
├── requirements.txt      # Application dependencies
└── schema.sql            # SQL schema reference
```

---

## Database Design

Campusly uses SQLite for local data storage and Django ORM for database operations. Django migrations are used to initialize the database.

### Main Data Entities (Conceptual)

| Entity | Purpose |
|---|---|
| Users | Stores user accounts and roles |
| Clubs | Represents college clubs |
| Events | Stores college event information |
| Registrations | Connects students with events |
| Attendance | Records event participation |
| Feedback | Stores submitted feedback |

### Conceptual Relationships

- A club can organize multiple events.
- Students can register for multiple events.
- An event can have multiple registrations, attendance records and feedback entries.

These are conceptual entities, not exact SQL table or column names. Refer to the Django models, migrations and `schema.sql` for implementation details.

---

## Setup Instructions

### Prerequisites

- Python installed on your computer
- pip (Python package installer)
- A web browser

### Step 1 — Download the Project

Open the GitHub repository, select **Code → Download ZIP**, and extract the downloaded folder.

### Step 2 — Create a Virtual Environment

Open Command Prompt inside the extracted Campusly folder (Windows):

```cmd
python -m venv venv
venv\Scripts\activate
```

### Step 3 — Install Dependencies

```cmd
pip install -r requirements.txt
```

If environment configuration is required, use `.env.example` as a reference to create your local `.env` file. Do not publish real secrets.

### Step 4 — Initialize the Database

```cmd
cd backend
python manage.py migrate
```

### Step 5 — Create Demo Data (Optional)

```cmd
python manage.py seed_demo
```

### Step 6 — Start the Website

```cmd
python manage.py runserver
```

Open the following address in your browser:

```text
http://127.0.0.1:8000/
```

Keep the Command Prompt window open while using the website.

### Running the Project Again

After the initial setup, open Command Prompt inside Campusly and run:

```cmd
venv\Scripts\activate
cd backend
python manage.py runserver
```

---

## Demo Login Credentials

Available after successfully running the demo data command.

| Role | Email | Password |
|---|---|---|
| Student | student1@campusly.edu | Student@1234 |
| Club Leader | leader@campusly.edu | Leader@1234 |
| Administrator | admin@campusly.edu | Admin@1234 |

These credentials are for local demonstration only, not production use.

---

## Page Flow

```text
Home
├── Registration / Login
├── Student Area
│   ├── Browse clubs and events
│   ├── Register for events
│   ├── Attendance
│   └── Feedback
├── Club Leader Area
│   └── Club and event management
└── Administrator Area
    └── Platform management
```

This diagram represents the conceptual user flow rather than exact URL routes.

---

## Security

The project uses Django as its backend framework. Django provides built-in facilities for password hashing, session management, CSRF protection and parameterized ORM queries. Role-based access is part of the application design. Actual security depends on the implementation and configuration of each feature.

Keep private environment variables and local database files out of public repositories.

---

## Future Enhancements

- Email notifications for upcoming events
- Advanced event analytics and reporting
- Calendar integration
- Public hosting for online access

---

## References

- [Python Documentation](https://docs.python.org/3/)
- [Django Documentation](https://docs.djangoproject.com/)
- [SQLite Documentation](https://www.sqlite.org/docs.html)
- [MDN Web Docs](https://developer.mozilla.org/)

---

## GitHub Repository

[Campusly — Source Code](https://github.com/Palavi-04/Campusly)

---

**Campusly** | Full-stack web development portfolio project

