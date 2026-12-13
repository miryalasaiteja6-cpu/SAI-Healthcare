import app
import database


ADMIN_PASSWORD = "AdminPass123!"


def use_test_database(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "DB_FILE", str(tmp_path / "healthcare.db"))
    database.init_database()


def make_handler(address=("127.0.0.1", 0)):
    handler = app.HealthcareRequestHandler.__new__(app.HealthcareRequestHandler)
    handler.client_address = address
    handler.headers = {}
    responses = []
    handler.send_json = lambda status, payload: responses.append((status, payload))
    return handler, responses


def test_admin_setup_is_local_one_time_and_uses_a_salted_password_hash(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)
    handler, responses = make_handler()

    handler.handle_admin_setup({
        "password": ADMIN_PASSWORD,
        "password_confirmation": ADMIN_PASSWORD,
    })

    status, result = responses.pop()
    assert status == 201
    assert result["account_id"] == "MSAITEJA"
    assert database.has_admin_account()
    assert database.authenticate_admin("MSAITEJA", ADMIN_PASSWORD)["name"] == "M SAITEJA"
    assert database.authenticate_admin("MSAITEJA", "WrongPass123!") is None

    connection = database.get_db()
    stored_hash = connection.execute(
        "SELECT password_hash FROM admin_accounts WHERE id = 'MSAITEJA'"
    ).fetchone()["password_hash"]
    connection.close()
    assert stored_hash.startswith("pbkdf2_sha256$")
    assert stored_hash != database.hash_password(ADMIN_PASSWORD)

    handler.handle_admin_setup({
        "password": ADMIN_PASSWORD,
        "password_confirmation": ADMIN_PASSWORD,
    })
    assert responses.pop()[0] == 409


def test_admin_setup_rejects_non_loopback_and_mismatched_passwords(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)
    handler, responses = make_handler(("192.0.2.1", 0))
    handler.handle_admin_setup({
        "password": ADMIN_PASSWORD,
        "password_confirmation": ADMIN_PASSWORD,
    })
    assert responses.pop()[0] == 403
    assert not database.has_admin_account()

    handler, responses = make_handler()
    handler.handle_admin_setup({
        "password": ADMIN_PASSWORD,
        "password_confirmation": "DifferentPass123!",
    })
    assert responses.pop()[0] == 400
    assert not database.has_admin_account()


def test_admin_login_creates_a_short_lived_bearer_session(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)
    database.create_admin_account(ADMIN_PASSWORD)
    monkeypatch.setattr(app, "ADMIN_SESSIONS", {})
    monkeypatch.setattr(app, "FAILED_LOGIN_ATTEMPTS", {})
    monkeypatch.setattr(app, "ADMIN_LOGIN_LOCKED_UNTIL", {})
    handler, responses = make_handler()

    assert not handler.require_admin_session()
    assert responses.pop()[0] == 401

    handler.handle_login({
        "role": "admin",
        "identifier": "MSAITEJA",
        "password": ADMIN_PASSWORD,
    })

    status, result = responses.pop()
    assert status == 200
    assert result["role"] == "admin"
    assert app.ADMIN_SESSIONS[result["access_token"]]["account_id"] == "MSAITEJA"

    handler.headers = {"Authorization": f"Bearer {result['access_token']}"}
    assert handler.require_admin_session()


def test_admin_sign_in_locks_briefly_after_repeated_failures(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)
    database.create_admin_account(ADMIN_PASSWORD)
    monkeypatch.setattr(app, "FAILED_LOGIN_ATTEMPTS", {})
    monkeypatch.setattr(app, "ADMIN_LOGIN_LOCKED_UNTIL", {})
    handler, responses = make_handler()

    handler.handle_login({
        "role": "admin",
        "identifier": "MSAITEJA",
        "password": "WrongPass123!",
    })
    assert responses.pop()[0] == 401
    app.FAILED_LOGIN_ATTEMPTS[app.failed_attempt_key("admin", "MSAITEJA")] = 4
    handler.handle_login({
        "role": "admin",
        "identifier": "MSAITEJA",
        "password": "WrongPass123!",
    })
    assert responses.pop()[0] == 429

    handler.handle_login({
        "role": "admin",
        "identifier": "MSAITEJA",
        "password": ADMIN_PASSWORD,
    })
    assert responses.pop()[0] == 429


def test_deactivated_accounts_cannot_sign_in_and_admin_data_excludes_notes(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)
    app.create_demo_seed_data()
    appointment = database.add_appointment({
        "doctor_id": "D2001",
        "patient_id": "P1001",
        "appointment_date": "2035-01-01",
        "appointment_time": "09:00",
        "status": "scheduled",
        "notes": "private clinical note",
    })

    dashboard = database.get_admin_dashboard_data()
    assert "notes" not in dashboard["appointments"][0]
    assert database.cancel_admin_appointment(appointment["id"])
    assert not database.cancel_admin_appointment(appointment["id"])

    assert database.set_account_status("patient", "P1001", "inactive")
    assert database.authenticate_patient("P1001", "patient123") is None
    assert not database.verify_security_pin("patient", "P1001", "1234")
