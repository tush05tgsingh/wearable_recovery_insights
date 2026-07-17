import datetime as dt
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

class DailyMetrics(Base):
    __tablename__ = 'daily_metrics'

    id: Mapped[int] = mapped_column(primary_key=True)
    date : Mapped[dt.date] = mapped_column(nullable=False, unique=True) # this is the identity of the row 
    hrv_rmssd_ms : Mapped[float | None]
    resting_hr : Mapped[int | None]
    sleep_minutes : Mapped[int | None]
    sleep_needed_minutes : Mapped[int | None]
    sleep_deep_minutes : Mapped[int | None]
    sleep_rem_minutes : Mapped[int | None]
    fitbit_sleep_score : Mapped[int | None]
    created_at : Mapped[dt.datetime] = mapped_column(default=lambda: dt.datetime.now(dt.timezone.utc), nullable=False) # removed unique that was a bug 