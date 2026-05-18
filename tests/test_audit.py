from app.services import audit_service


def test_audit_record_does_not_raise(monkeypatch):
    # Even with an unserializable payload, write must not throw.
    class Weird:
        pass

    audit_service.record(
        action="test.smoke",
        actor_user_id=1, actor_email="x@y.z",
        target_type="submission", target_id=999,
        payload={"weird": Weird()},
    )
