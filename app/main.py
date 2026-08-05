from fastapi import FastAPI
from app.metrics import garmin, oura_ring,  recovery
from app.db import sessionLocal
from app.models import DailyMetrics, ComputedScores
from datetime import datetime, timedelta
from fastapi import Query
import math

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Wearable Recovery Insights", "docs": "/docs"}

@app.get("/api/comparison")
async def get_comparison_scores(days: int = Query(30)):
    """
    Fetch recovery scores from all methodologies for comparison.
    Compute missing scores on-the-fly.
    """
    with sessionLocal() as session:
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=days)
        
        metrics = session.query(DailyMetrics)\
            .filter(DailyMetrics.date >= start_date)\
            .order_by(DailyMetrics.date)\
            .all()
        
        results = []
        hrv_hist = []
        rhr_hist = []
        sleep_hist = []
        strain_hist = []
        
        for dm in metrics:
            # Build histories (rolling 30 days)
            if dm.hrv_rmssd_ms:
                hrv_hist.append(dm.hrv_rmssd_ms)
            if dm.resting_hr:
                rhr_hist.append(dm.resting_hr)
            if dm.sleep_minutes and dm.sleep_needed_minutes:
                sleep_pct = (dm.sleep_minutes / dm.sleep_needed_minutes) * 100
                sleep_hist.append(sleep_pct)
            
            # Keep last 30 days
            hrv_hist = hrv_hist[-30:]
            rhr_hist = rhr_hist[-30:]
            sleep_hist = sleep_hist[-30:]
            
            # Compute scores
            rec_whoop = recovery.recovery(
                recovery.DayInput(
                    hrv_rmssd_ms=dm.hrv_rmssd_ms,
                    resting_hr=dm.resting_hr,
                    sleep_minutes=dm.sleep_minutes,
                    sleep_needed_minutes=dm.sleep_needed_minutes,
                ),
                recovery.History(hrv_hist, rhr_hist, sleep_hist)
            )
            
            rec_garmin = garmin.garmin_body_battery(
                garmin.GarminInput(
                    hrv_ms=dm.hrv_rmssd_ms,
                    resting_hr=dm.resting_hr,
                    sleep_minutes=dm.sleep_minutes,
                    sleep_quality=dm.fitbit_sleep_score,
                    previous_day_strain=None,  # TODO: compute strain
                ),
                hrv_hist, rhr_hist, sleep_hist, strain_hist
            )
            
            rec_oura = oura_ring.oura_readiness(
                dm.hrv_rmssd_ms,
                dm.resting_hr,
                dm.fitbit_sleep_score,  # Use as proxy for quality
                None,  # sleep_consistency not available
                None,  # activity_balance not available
                None,  # body_temp not available
                hrv_hist, rhr_hist, sleep_hist
            )

            device = [rec_whoop, rec_oura, rec_garmin]
            average_recovery_score = sum([i if i is not None else 0 for i in device])//3
            
            results.append({
                "date": str(dm.date),
                "hrv": dm.hrv_rmssd_ms,
                "rhr": dm.resting_hr,
                "average_recovery_score": average_recovery_score,
                "sleep_minutes": dm.sleep_minutes,
                "sleep_score": dm.fitbit_sleep_score,
                "recovery_whoop": rec_whoop,
                "recovery_garmin": rec_garmin,
                "recovery_oura": rec_oura,
            })
        
        return {"results": results, "count": len(results)}


