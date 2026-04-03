# Medicare

A healthcare management web application built with Python and Flask.

## Features

- **Patient Management** – Register, view, edit, and delete patients with insurance details
- **Doctor Directory** – Add and manage doctors by specialty and license
- **Appointment Scheduling** – Book, edit, and track appointments with status updates
- **Prescription Tracking** – Create and manage patient prescriptions with refill counts
- **Dashboard** – At-a-glance stats and upcoming appointment overview

## Tech Stack

- **Backend**: Python 3 / Flask
- **Database**: SQLite with SQLAlchemy ORM
- **Frontend**: Jinja2 templates, vanilla CSS

## Getting Started

### Prerequisites

- Python 3.10+

### Installation

```bash
pip install -r requirements.txt
```

### Running the app

```bash
python app.py
```

Then open [http://localhost:5000](http://localhost:5000) in your browser.

### Running tests

```bash
pytest tests/
```

## Project Structure

```
Medicare/
├── app.py              # Flask application factory and routes
├── models.py           # SQLAlchemy database models
├── requirements.txt    # Python dependencies
├── templates/          # Jinja2 HTML templates
│   ├── base.html
│   ├── index.html
│   ├── patients.html / patient_form.html / patient_detail.html
│   ├── doctors.html / doctor_form.html / doctor_detail.html
│   ├── appointments.html / appointment_form.html
│   └── prescriptions.html / prescription_form.html
├── static/
│   └── css/style.css
└── tests/
    └── test_app.py
```
