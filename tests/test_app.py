import pytest
from app import create_app
from models import db as _db, Patient, Doctor, Appointment, Prescription
from datetime import datetime, date


@pytest.fixture
def app():
    application = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test-secret",
        }
    )
    with application.app_context():
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def sample_patient(app):
    with app.app_context():
        p = Patient(
            first_name="Jane",
            last_name="Doe",
            date_of_birth=date(1985, 6, 15),
            email="jane.doe@example.com",
            phone="555-1234",
            insurance_id="INS-001",
        )
        _db.session.add(p)
        _db.session.commit()
        return p.id


@pytest.fixture
def sample_doctor(app):
    with app.app_context():
        d = Doctor(
            first_name="John",
            last_name="Smith",
            specialty="Cardiology",
            email="dr.smith@example.com",
            phone="555-5678",
            license_number="LIC-12345",
        )
        _db.session.add(d)
        _db.session.commit()
        return d.id


# ---- Dashboard ----

def test_dashboard_loads(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Dashboard" in resp.data or b"Medicare" in resp.data


# ---- Patients ----

def test_patients_list_empty(client):
    resp = client.get("/patients")
    assert resp.status_code == 200
    assert b"No patients" in resp.data


def test_register_patient(client, app):
    resp = client.post(
        "/patients/new",
        data={
            "first_name": "Alice",
            "last_name": "Walker",
            "date_of_birth": "1990-03-20",
            "email": "alice@example.com",
            "phone": "555-9999",
            "address": "123 Main St",
            "insurance_id": "INS-777",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Alice" in resp.data
    with app.app_context():
        patient = Patient.query.filter_by(email="alice@example.com").first()
        assert patient is not None
        assert patient.first_name == "Alice"


def test_register_patient_invalid_dob(client):
    resp = client.post(
        "/patients/new",
        data={
            "first_name": "Bob",
            "last_name": "Jones",
            "date_of_birth": "not-a-date",
            "email": "bob@example.com",
            "phone": "555-0000",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Invalid date" in resp.data


def test_patient_detail(client, app, sample_patient):
    with app.app_context():
        resp = client.get(f"/patients/{sample_patient}")
        assert resp.status_code == 200
        assert b"Jane" in resp.data


def test_edit_patient(client, app, sample_patient):
    with app.app_context():
        resp = client.post(
            f"/patients/{sample_patient}/edit",
            data={
                "first_name": "Janet",
                "last_name": "Doe",
                "date_of_birth": "1985-06-15",
                "email": "jane.doe@example.com",
                "phone": "555-1234",
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200
        patient = Patient.query.get(sample_patient)
        assert patient.first_name == "Janet"


def test_delete_patient(client, app, sample_patient):
    with app.app_context():
        resp = client.post(
            f"/patients/{sample_patient}/delete", follow_redirects=True
        )
        assert resp.status_code == 200
        assert Patient.query.get(sample_patient) is None


def test_patient_not_found(client):
    resp = client.get("/patients/9999")
    assert resp.status_code == 404


# ---- Doctors ----

def test_doctors_list_empty(client):
    resp = client.get("/doctors")
    assert resp.status_code == 200
    assert b"No doctors" in resp.data


def test_add_doctor(client, app):
    resp = client.post(
        "/doctors/new",
        data={
            "first_name": "Sarah",
            "last_name": "Connor",
            "specialty": "Neurology",
            "email": "dr.connor@example.com",
            "phone": "555-4321",
            "license_number": "LIC-99999",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Connor" in resp.data
    with app.app_context():
        doctor = Doctor.query.filter_by(email="dr.connor@example.com").first()
        assert doctor is not None
        assert doctor.specialty == "Neurology"


def test_doctor_detail(client, app, sample_doctor):
    with app.app_context():
        resp = client.get(f"/doctors/{sample_doctor}")
        assert resp.status_code == 200
        assert b"Smith" in resp.data


def test_delete_doctor(client, app, sample_doctor):
    with app.app_context():
        resp = client.post(
            f"/doctors/{sample_doctor}/delete", follow_redirects=True
        )
        assert resp.status_code == 200
        assert Doctor.query.get(sample_doctor) is None


# ---- Appointments ----

def test_appointments_list_empty(client):
    resp = client.get("/appointments")
    assert resp.status_code == 200
    assert b"No appointments" in resp.data


def test_schedule_appointment(client, app, sample_patient, sample_doctor):
    with app.app_context():
        resp = client.post(
            "/appointments/new",
            data={
                "patient_id": sample_patient,
                "doctor_id": sample_doctor,
                "appointment_date": "2026-05-01T10:00",
                "reason": "Annual checkup",
                "status": "Scheduled",
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200
        assert Appointment.query.count() == 1


def test_schedule_appointment_invalid_date(client, app, sample_patient, sample_doctor):
    with app.app_context():
        resp = client.post(
            "/appointments/new",
            data={
                "patient_id": sample_patient,
                "doctor_id": sample_doctor,
                "appointment_date": "bad-date",
                "reason": "Test",
                "status": "Scheduled",
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200
        assert b"Invalid appointment" in resp.data


def test_delete_appointment(client, app, sample_patient, sample_doctor):
    with app.app_context():
        appt = Appointment(
            patient_id=sample_patient,
            doctor_id=sample_doctor,
            appointment_date=datetime(2026, 6, 1, 9, 0),
            status="Scheduled",
        )
        _db.session.add(appt)
        _db.session.commit()
        appt_id = appt.id
        resp = client.post(
            f"/appointments/{appt_id}/delete", follow_redirects=True
        )
        assert resp.status_code == 200
        assert Appointment.query.get(appt_id) is None


# ---- Prescriptions ----

def test_prescriptions_list_empty(client):
    resp = client.get("/prescriptions")
    assert resp.status_code == 200
    assert b"No prescriptions" in resp.data


def test_create_prescription(client, app, sample_patient, sample_doctor):
    with app.app_context():
        resp = client.post(
            "/prescriptions/new",
            data={
                "patient_id": sample_patient,
                "doctor_id": sample_doctor,
                "medication_name": "Metformin",
                "dosage": "500mg twice daily",
                "instructions": "Take with meals",
                "refills_remaining": 3,
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200
        rx = Prescription.query.first()
        assert rx is not None
        assert rx.medication_name == "Metformin"
        assert rx.refills_remaining == 3


def test_delete_prescription(client, app, sample_patient, sample_doctor):
    with app.app_context():
        rx = Prescription(
            patient_id=sample_patient,
            doctor_id=sample_doctor,
            medication_name="Aspirin",
            dosage="81mg daily",
        )
        _db.session.add(rx)
        _db.session.commit()
        rx_id = rx.id
        resp = client.post(
            f"/prescriptions/{rx_id}/delete", follow_redirects=True
        )
        assert resp.status_code == 200
        assert Prescription.query.get(rx_id) is None


# ---- Model tests ----

def test_patient_full_name(app):
    with app.app_context():
        p = Patient(
            first_name="Mary",
            last_name="Johnson",
            date_of_birth=date(1970, 1, 1),
            email="mary@example.com",
            phone="555-0001",
        )
        assert p.full_name == "Mary Johnson"


def test_doctor_full_name(app):
    with app.app_context():
        d = Doctor(
            first_name="James",
            last_name="Brown",
            specialty="Oncology",
            email="dr.brown@example.com",
            phone="555-0002",
            license_number="LIC-00001",
        )
        assert d.full_name == "Dr. James Brown"
