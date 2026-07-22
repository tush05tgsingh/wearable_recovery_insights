from sqlalchemy.orm.attributes import create_proxied_attribute
from sqlalchemy.sql.coercions import _expression_collection_was_a_list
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

def FitbitToken(Base):
    "stores fitbit token for fitbit API Access"
    __tablename__ = 'fitbit_token'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id : Mapped[str] = mapped_column(unique=True, nullable=False)
    access_token : Mapped[str] = mapped_column(nullable=False)
    refresh_token : Mapped[str] = mapped_column(nullable=False)
    expires_at : Mapped[dt.datetime] = mapped_column(nullable=False)
    created_at : Mapped[dt.datetime] = mapped_column(default=lambda: dt.datetime.now(dt.timezone.utc), nullable=False) 
    updated_at : Mapped[dt.datetime] = mapped_column(default=lambda: dt.datetime.now(dt.timezone.utc), onupdate=lambda: dt.datetime.now(dt.timezone.utc), nullable=False) 

    def is_expired(self) -> bool:
        return dt.datetime.now(dt.timezone.utc) > self.expires_at

    def refresh_needed(self) -> bool:
        return dt.datetime.now(dt.timezone.utc) >= (self.expires_at - dt.timedelta(minutes=5))

class ComputedScores(Base):
    """Stores recovery scores from all methodologies."""
    __tablename__ = "computed_scores"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    date : Mapped[dt.date] = mapped_column(nullable=False, unique=True)
    
    # Your WHOOP-style
    recovery_whoop : Mapped[float | None]
    strain_whoop : Mapped[float | None]
    
    # Other methodologies
    recovery_garmin : Mapped[float | None]
    recovery_oura : Mapped[float | None]
    recovery_fitbit : Mapped[float | None]
    
    # Raw metrics (for dashboard reference)
    hrv_rmssd_ms : Mapped[float | None]
    resting_hr : Mapped[float | None]
    sleep_minutes : Mapped[float | None]
    sleep_quality : Mapped[float | None]  # 0-100
    
    created_at : Mapped[dt.datetime] = mapped_column(default=lambda: dt.datetime.now(dt.timezone.utc), nullable=False)
    updated_at : Mapped[dt.datetime] = mapped_column(default=lambda: dt.datetime.now(dt.timezone.utc), onupdate=lambda: dt.datetime.now(dt.timezone.utc), nullable=False)