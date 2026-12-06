# Hostel Complaint & Leave Management System

**A full-stack Django web application that digitizes hostel maintenance tracking, technician workflows, and QR-based student leave passes.**

---

## Overview
The Hostel Complaint & Leave Management System is a centralized web platform connecting **Students**, **Hostel Administrators**, and **Maintenance Technicians**. Built using Python and Django, the platform streamlines room maintenance requests from submission to resolution while providing an integrated student leave approval workflow with digital gate passes.

## Problem Statement
Traditional hostel maintenance relies on manual logbooks, verbal reporting to wardens, and uncoordinated technician dispatching. This often leads to lost complaints, lack of status visibility for students, delayed repairs, and unverified leave tracking. This system eliminates manual bottlenecks by introducing role-based dashboards, automated complaint escalation, and transparent status tracking.

## Database & Schema
Instead of a static CSV dataset, this project uses a relational **SQLite (`db.sqlite3`)** database managed via **Django ORM** across **8 core models**:
* **`User` (Custom `AbstractUser`):** Manages role-based authentication (`STUDENT`, `ADMIN`, `TECHNICIAN`) along with room numbers, phone details, and technician specializations.
* **`Complaint`:** Stores unique UUID-generated tracking IDs (e.g., `HC-A12B3C`), descriptions, photo evidence, student/admin priority levels (`LOW` to `CRITICAL`), and lifecycle statuses (`SUBMITTED` through `CLOSED`/`REOPENED`/`ESCALATED`).
* **`Category`:** Organizes issues into Electrical, Plumbing, Cleaning, Furniture, and Internet.
* **`WorkReport`:** Records technician repair notes, materials used, repair costs, and proof-of-work photographs (`OneToOneField` with `Complaint`).
* **`LeaveRequest`:** Tracks leave dates, destinations, guardian approval tokens (UUID), return status, and approval states (`PENDING`, `APPROVED`, `REJECTED`, `LATE`).
* **`Feedback`:** Stores 1–5 star ratings and student comments post-resolution.
* **`Notification` & `ComplaintComment`:** Handles real-time in-app alerts and discussion threads.

## Tools and Technologies
* **Backend:** Python, Django (MVT Architecture), Django ORM
* **Frontend:** HTML5, CSS3, JavaScript
* **Database:** SQLite3
* **Libraries:** `qrcode`, `Pillow` (image handling), `uuid`, `io`, `base64`
* **Version Control & Tools:** Git, GitHub, VS Code

## Architecture & Methods
* **Django MVT Pattern:** Clean separation between database models (`models.py`), business logic (`views.py`), URL routing (`urls.py`), and role-specific HTML templates (`templates/`).
* **Role-Based Access & Dashboards:** A unified `/dashboard/` route dynamically renders tailored interfaces for Students, Admins, and Technicians based on `request.user.role`.
* **Automated Escalation & Late Tracking:** Helper routines (`check_and_escalate_complaints()` and `check_late_returns()`) automatically flag overdue maintenance tasks (>24 hours unupdated or past deadline) and overdue student returns.
* **In-Memory QR Generation:** Approved leave requests encode the leave ID and student username into a PNG QR code, converted to a Base64 string for direct template rendering without cluttering server storage.

## Key Features & Insights
* **End-to-End Complaint Lifecycle:** Students submit complaints with photos; Admins assign technicians and set deadlines (1 day for High/Critical, 3 days for standard); Technicians accept tasks and upload repair proof.
* **Accountability Loop:** Students can reopen resolved complaints if an issue recurs (which automatically elevates priority to `HIGH` and alerts Admins) or submit 1–5 ratings once satisfied.
* **Digital Gate Pass System:** Multi-step leave workflow supporting parent token verification, admin approval, and scannable QR gate passes.
* **Admin Analytics:** Uses Django ORM aggregation (`Count`, `Avg`) to track category-wise complaint volume and technician performance.

## Dashboard / Output
* **Student Portal:** Complaint submission form, live status tracker, leave application portal, and Base64 QR gate pass view.
* **Admin Portal:** Master complaint table with search/filtering, technician assignment controls, escalation alerts, and ORM analytics dashboard.
* **Technician Portal:** Assigned task queue, accept/reject actions, and work report submission form with cost/material logging.

## How to Run this Project?

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/hostel-complaint-management-system.git
   cd hostel-complaint-management-system
   python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
pip install django pillow qrcode
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver

## Results & Conclusion

The system successfully replaces paper-based hostel workflows with a structured, auditable digital platform. By combining role-based permissions, automated priority deadlines, and QR gate passes, it reduces administrative overhead and improves response transparency for hostel residents.

## Future Work

- Implement background task scheduling (using Celery/Redis) for real-time automated escalations independent of admin page loads.
- Add a dedicated QR scanner endpoint for hostel security guards to verify gate passes at entry/exit points.
- Enforce stricter object-level permission decorators across all detail views and remove duplicate view definitions.

## Author & Contact

- **Name:** Ananya Pathak
- **Email:** [ananyapathak0523@gmail.com](mailto:ananyapathak0523@gmail.com)
