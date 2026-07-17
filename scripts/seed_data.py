from datetime import date
import random 
from datetime import datetime, timedelta

from app.db import sessionLocal, init_db 
from app.models import DailyMetrics

Days = 60 

def make_day(d: date, rough: bool) -> DailyMetrics:
    """
    Generate realistic one day metrics for the seed data 
    """
    hrv = random.gauss(65, 8)
    resting_hr = random.gauss(58, 4)
    sleep_minutes = round(random.gauss(465, 45), 2)
    sleep_needed_minutes = round(random.gauss(480, 60), 2)
    sleep_deep_minutes = 12 * 465 / 60
    sleep_rem_minutes = 22 * 465 / 60

    if rough: 
        hrv *= 0.65 # ~35% drop
        resting_hr += random.uniform(6, 8) # resting_hr: ADD 6-8 bpm (random.uniform is fine)
        sleep_minutes = random.gauss(300, 25) # sleep_minutes: sleep < 330 minutes
        sleep_needed_minutes = random.gauss(480, 60) # sleep_needed_minutes: random.gauss(480, 60)
        sleep_deep_minutes = random.gauss(60, 15) # sleep_deep_minutes: random.gauss(60, 15)
        sleep_rem_minutes = random.gauss(120, 20) # sleep_rem_minutes: random.gauss(120, 20)

    # Calculate sleep score: 55 + (sleep/480)*40 + random.gauss(0, 3), clamped to 0-100
    raw_score = 55 + (sleep_minutes / 480) * 40 + random.gauss(0, 3)
    fitbit_sleep_score = int(min(100, max(0, raw_score)))

    metrics = DailyMetrics(
        date=d,
        hrv_rmssd_ms=hrv,
        resting_hr=resting_hr,
        sleep_minutes=sleep_minutes,
        sleep_needed_minutes=sleep_needed_minutes,
        sleep_deep_minutes=sleep_deep_minutes,
        sleep_rem_minutes=sleep_rem_minutes,
        fitbit_sleep_score=fitbit_sleep_score,
        created_at=datetime.utcnow(),
    )

    return metrics 

def main():
    """Generate 60 days of data and save to database."""
    init_db()
    today = date.today() 

    # 60 days ago back up to today (0 being yesterday)
    days = [today - timedelta(days=i) for i in range(Days)]
    session = sessionLocal()

    rough_days = random.sample(days, 5)

    rows = [make_day(d, d in rough_days) for d in days]

    with sessionLocal() as session: 
        # start with a clean slate 
        session.query(DailyMetrics).delete()
        session.add_all(rows) 
        session.commit() 

    print(f"✓ Seeded {Days} days of realistic metrics.")
    

if __name__ == "__main__":
    main()