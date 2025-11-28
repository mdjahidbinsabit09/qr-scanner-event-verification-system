Event Management & QR Verification System

A complete Python Flask web application for managing event registrations, generating unique QR codes, and handling on-site verification (Entry, Gift, Lunch, Snacks) using a built-in QR scanner.

Features

User Registration: Collects Name, Phone, and Photo.

Auto QR Generation: Automatically generates a downloadable QR code upon registration.

Role-Based Access:

Admin (devsabit): Full access to Dashboard, Statistics, Scanner, and Editing/Deleting users.

Accounting (accounting): Access to Add Registration, Scanner, and Verification actions (cannot access Dashboard).

QR Scanner: Integrated web-based camera scanner (defaults to back camera).

Verification System: Track 4 distinct actions per user:

Entry

Give Gift

Lunch

Snacks

Responsive Design: Fully optimized for Mobile and Desktop views.

Admin Dashboard: Visual statistics (Circular counters) and full user management.

Installation

Clone the repository:

git clone [https://github.com/YOUR_USERNAME/event-system.git](https://github.com/YOUR_USERNAME/event-system.git)
cd event-system


Install dependencies:

pip install -r requirements.txt


Run the application:

python app.py


Access the app:
Open your browser and go to http://localhost:80 (or http://localhost:5000 depending on configuration).

Usage

Default Admin Login:

Username: devsabit

Password: devdisable910@

Default Accounting Login:

Username: accounting

Password: accakib

Technology Stack

Backend: Python (Flask)

Database: SQLite

Frontend: HTML, CSS (Inline)

QR Processing: qrcode, html5-qrcode