from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.database.db import make_engine, make_session_factory


class Base(DeclarativeBase):
    pass


class SampleRecord(Base):
    __tablename__ = "sample_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


def test_session_factory_persists_records_across_sessions(tmp_path: Path) -> None:
    database_path = tmp_path / "sample.db"
    engine = make_engine(f"sqlite:///{database_path.as_posix()}")
    Base.metadata.create_all(engine)
    session_factory = make_session_factory(engine)

    try:
        with session_factory.begin() as session:
            session.add(SampleRecord(name="Clock"))

        with session_factory() as session:
            record = session.scalar(select(SampleRecord))

        assert record is not None
        assert record.name == "Clock"
    finally:
        engine.dispose()
