from sqlalchemy import text


def test_db_connection(engine):
    with engine.connect() as conn:
        value = conn.execute(text("SELECT 1")).scalar_one()
    assert value == 1
