from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, Patient, Doctor, Appointment, Prescription
from datetime import datetime


def create_app(config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "medicare-secret-key"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///medicare.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if config:
        app.config.update(config)

    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.context_processor
    def inject_current_year():
        return {"current_year": datetime.now().year}

    @app.route("/")
    def index():
        patient_count = Patient.query.count()
        doctor_count = Doctor.query.count()
        appointment_count = Appointment.query.count()
        upcoming = (
            Appointment.query.filter(
                Appointment.appointment_date >= datetime.now(),
                Appointment.status == "Scheduled",
            )
            .order_by(Appointment.appointment_date)
            .limit(5)
            .all()
        )
        return render_template(
            "index.html",
            patient_count=patient_count,
            doctor_count=doctor_count,
            appointment_count=appointment_count,
            upcoming=upcoming,
        )

    # --- Patients ---

    @app.route("/patients")
    def patients():
        all_patients = Patient.query.order_by(Patient.last_name).all()
        return render_template("patients.html", patients=all_patients)

    @app.route("/patients/new", methods=["GET", "POST"])
    def new_patient():
        if request.method == "POST":
            dob_str = request.form.get("date_of_birth")
            try:
                dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                flash("Invalid date of birth format.", "danger")
                return render_template("patient_form.html", patient=None)

            patient = Patient(
                first_name=request.form["first_name"],
                last_name=request.form["last_name"],
                date_of_birth=dob,
                email=request.form["email"],
                phone=request.form["phone"],
                address=request.form.get("address"),
                insurance_id=request.form.get("insurance_id"),
            )
            db.session.add(patient)
            db.session.commit()
            flash("Patient registered successfully.", "success")
            return redirect(url_for("patients"))
        return render_template("patient_form.html", patient=None)

    @app.route("/patients/<int:patient_id>")
    def patient_detail(patient_id):
        patient = Patient.query.get_or_404(patient_id)
        return render_template("patient_detail.html", patient=patient)

    @app.route("/patients/<int:patient_id>/edit", methods=["GET", "POST"])
    def edit_patient(patient_id):
        patient = Patient.query.get_or_404(patient_id)
        if request.method == "POST":
            dob_str = request.form.get("date_of_birth")
            try:
                dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                flash("Invalid date of birth format.", "danger")
                return render_template("patient_form.html", patient=patient)

            patient.first_name = request.form["first_name"]
            patient.last_name = request.form["last_name"]
            patient.date_of_birth = dob
            patient.email = request.form["email"]
            patient.phone = request.form["phone"]
            patient.address = request.form.get("address")
            patient.insurance_id = request.form.get("insurance_id")
            db.session.commit()
            flash("Patient updated successfully.", "success")
            return redirect(url_for("patient_detail", patient_id=patient.id))
        return render_template("patient_form.html", patient=patient)

    @app.route("/patients/<int:patient_id>/delete", methods=["POST"])
    def delete_patient(patient_id):
        patient = Patient.query.get_or_404(patient_id)
        db.session.delete(patient)
        db.session.commit()
        flash("Patient removed.", "info")
        return redirect(url_for("patients"))

    # --- Doctors ---

    @app.route("/doctors")
    def doctors():
        all_doctors = Doctor.query.order_by(Doctor.last_name).all()
        return render_template("doctors.html", doctors=all_doctors)

    @app.route("/doctors/new", methods=["GET", "POST"])
    def new_doctor():
        if request.method == "POST":
            doctor = Doctor(
                first_name=request.form["first_name"],
                last_name=request.form["last_name"],
                specialty=request.form["specialty"],
                email=request.form["email"],
                phone=request.form["phone"],
                license_number=request.form["license_number"],
            )
            db.session.add(doctor)
            db.session.commit()
            flash("Doctor added successfully.", "success")
            return redirect(url_for("doctors"))
        return render_template("doctor_form.html", doctor=None)

    @app.route("/doctors/<int:doctor_id>")
    def doctor_detail(doctor_id):
        doctor = Doctor.query.get_or_404(doctor_id)
        return render_template("doctor_detail.html", doctor=doctor)

    @app.route("/doctors/<int:doctor_id>/edit", methods=["GET", "POST"])
    def edit_doctor(doctor_id):
        doctor = Doctor.query.get_or_404(doctor_id)
        if request.method == "POST":
            doctor.first_name = request.form["first_name"]
            doctor.last_name = request.form["last_name"]
            doctor.specialty = request.form["specialty"]
            doctor.email = request.form["email"]
            doctor.phone = request.form["phone"]
            doctor.license_number = request.form["license_number"]
            db.session.commit()
            flash("Doctor updated successfully.", "success")
            return redirect(url_for("doctor_detail", doctor_id=doctor.id))
        return render_template("doctor_form.html", doctor=doctor)

    @app.route("/doctors/<int:doctor_id>/delete", methods=["POST"])
    def delete_doctor(doctor_id):
        doctor = Doctor.query.get_or_404(doctor_id)
        db.session.delete(doctor)
        db.session.commit()
        flash("Doctor removed.", "info")
        return redirect(url_for("doctors"))

    # --- Appointments ---

    @app.route("/appointments")
    def appointments():
        all_appointments = (
            Appointment.query.order_by(Appointment.appointment_date.desc()).all()
        )
        return render_template("appointments.html", appointments=all_appointments)

    @app.route("/appointments/new", methods=["GET", "POST"])
    def new_appointment():
        patients = Patient.query.order_by(Patient.last_name).all()
        doctors = Doctor.query.order_by(Doctor.last_name).all()
        if request.method == "POST":
            dt_str = request.form.get("appointment_date")
            try:
                appt_dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M")
            except (ValueError, TypeError):
                flash("Invalid appointment date/time.", "danger")
                return render_template(
                    "appointment_form.html",
                    appointment=None,
                    patients=patients,
                    doctors=doctors,
                )
            appointment = Appointment(
                patient_id=int(request.form["patient_id"]),
                doctor_id=int(request.form["doctor_id"]),
                appointment_date=appt_dt,
                reason=request.form.get("reason"),
                status=request.form.get("status", "Scheduled"),
                notes=request.form.get("notes"),
            )
            db.session.add(appointment)
            db.session.commit()
            flash("Appointment scheduled successfully.", "success")
            return redirect(url_for("appointments"))
        return render_template(
            "appointment_form.html",
            appointment=None,
            patients=patients,
            doctors=doctors,
        )

    @app.route("/appointments/<int:appointment_id>/edit", methods=["GET", "POST"])
    def edit_appointment(appointment_id):
        appointment = Appointment.query.get_or_404(appointment_id)
        patients = Patient.query.order_by(Patient.last_name).all()
        doctors = Doctor.query.order_by(Doctor.last_name).all()
        if request.method == "POST":
            dt_str = request.form.get("appointment_date")
            try:
                appt_dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M")
            except (ValueError, TypeError):
                flash("Invalid appointment date/time.", "danger")
                return render_template(
                    "appointment_form.html",
                    appointment=appointment,
                    patients=patients,
                    doctors=doctors,
                )
            appointment.patient_id = int(request.form["patient_id"])
            appointment.doctor_id = int(request.form["doctor_id"])
            appointment.appointment_date = appt_dt
            appointment.reason = request.form.get("reason")
            appointment.status = request.form.get("status", "Scheduled")
            appointment.notes = request.form.get("notes")
            db.session.commit()
            flash("Appointment updated.", "success")
            return redirect(url_for("appointments"))
        return render_template(
            "appointment_form.html",
            appointment=appointment,
            patients=patients,
            doctors=doctors,
        )

    @app.route("/appointments/<int:appointment_id>/delete", methods=["POST"])
    def delete_appointment(appointment_id):
        appointment = Appointment.query.get_or_404(appointment_id)
        db.session.delete(appointment)
        db.session.commit()
        flash("Appointment removed.", "info")
        return redirect(url_for("appointments"))

    # --- Prescriptions ---

    @app.route("/prescriptions")
    def prescriptions():
        all_prescriptions = Prescription.query.order_by(
            Prescription.prescribed_date.desc()
        ).all()
        return render_template("prescriptions.html", prescriptions=all_prescriptions)

    @app.route("/prescriptions/new", methods=["GET", "POST"])
    def new_prescription():
        patients = Patient.query.order_by(Patient.last_name).all()
        doctors = Doctor.query.order_by(Doctor.last_name).all()
        if request.method == "POST":
            prescription = Prescription(
                patient_id=int(request.form["patient_id"]),
                doctor_id=int(request.form["doctor_id"]),
                medication_name=request.form["medication_name"],
                dosage=request.form["dosage"],
                instructions=request.form.get("instructions"),
                refills_remaining=int(request.form.get("refills_remaining", 0)),
            )
            db.session.add(prescription)
            db.session.commit()
            flash("Prescription created successfully.", "success")
            return redirect(url_for("prescriptions"))
        return render_template(
            "prescription_form.html",
            prescription=None,
            patients=patients,
            doctors=doctors,
        )

    @app.route("/prescriptions/<int:prescription_id>/delete", methods=["POST"])
    def delete_prescription(prescription_id):
        prescription = Prescription.query.get_or_404(prescription_id)
        db.session.delete(prescription)
        db.session.commit()
        flash("Prescription removed.", "info")
        return redirect(url_for("prescriptions"))

    return app


if __name__ == "__main__":
    app = create_app()
    app.run()
