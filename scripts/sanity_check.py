from sqlalchemy import func
from app.db import sessionLocal
from app.models import DailyMetrics

with sessionLocal() as session: 
    # select the average HRV 
    avg_hrv = session.query(func.avg(DailyMetrics.hrv_rmssd_ms)).scalar()

    # select the minimum sleep 
    min_sleep = session.query(func.min(DailyMetrics.sleep_minutes)).scalar()

    worst = (
        session.query(DailyMetrics.date, DailyMetrics.hrv_rmssd_ms)
        .order_by(DailyMetrics.hrv_rmssd_ms)
        .limit(5)
        .all()
    )

    print(f"Average HRV: {avg_hrv:.1f} ms | Minimum sleep: {min_sleep} minutes")
    print("----------------------------------------")
    print("Five worst HRV days:")   
    for date, hrv in worst: 
        print(f"{date}: {hrv} ms")
    
    

