from sqlalchemy import text
from db.load import load


def test_loads_into_sqlite(tmp_path):
    eng = load(f"sqlite:///{tmp_path / 't.db'}")
    with eng.connect() as c:
        assert c.execute(text("SELECT count(*) FROM district")).scalar() == 31
        n = c.execute(text("SELECT count(*) FROM development_score WHERE parameter='overall'")).scalar()
        assert n >= 180
        top = c.execute(text("""SELECT d.name FROM development_score s JOIN district d USING (district_id)
                                 WHERE s.year='2024-25' AND s.parameter='overall' AND s.rank_in_year=1""")).scalar()
        assert top
