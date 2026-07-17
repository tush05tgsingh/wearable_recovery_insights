from app.db import init_db, sessionLocal
from app.models import DailyMetrics
from app.metrics.recovery import DayInput, History, recovery


def main(): 
    # check if recovery.db is populated 
    init_db() 
    with sessionLocal() as session: 
        count = session.query(DailyMetrics).count()
        print(f"Found {count} days of metrics.")

        if count == 0: 
            print("No data found. Run seed_data.py first.")
            return 

        #fetch all rows in the db and sort them by date 
        rows = session.query(DailyMetrics).order_by(DailyMetrics.date).all() 

        results = []

        for i, dm in enumerate(rows):
            # get the previous rows (history) for calculations
            prev = rows[max(0, i - 30):i]

            history = History(hrv_values=[], rhr=[], sleep_perf=[])
            
            # update history with previous day's data (excluding today)
            history.hrv_values.extend([p.hrv_rmssd_ms for p in prev if p.hrv_rmssd_ms is not None])
            history.rhr.extend([p.resting_hr for p in prev if p.resting_hr is not None])
            history.sleep_perf.extend([(p.sleep_minutes / p.sleep_needed_minutes) * 100 for p in prev if p.sleep_minutes is not None and p.sleep_needed_minutes is not None])
            
            input_day = DayInput(
                hrv_rmssd_ms=dm.hrv_rmssd_ms,
                resting_hr=dm.resting_hr,
                sleep_minutes=dm.sleep_minutes,
                sleep_needed_minutes=dm.sleep_needed_minutes,
            )

            r = recovery(input_day, history) 
            
            print(f"{dm.date} | HRV: {dm.hrv_rmssd_ms} | RHR: {dm.resting_hr} | Sleep: {dm.sleep_minutes} | Recovery: {r}")
            
            results.append((dm.date,dm.hrv_rmssd_ms,dm.resting_hr,dm.sleep_minutes,r))

        #Print a table 
        print("\n")
        print("----------------------------------------")
        print("| Date | HRV | RHR | Sleep | Recovery |")
        print("----------------------------------------")
        for date, hrv, rhr, sleep, recovery_score in results: 
            observations = ""
            if recovery_score is None:
                observations = "Not enough data to calculate recovery score"
            elif recovery_score < 30:
                observations += "Low recovery - rest"
            elif recovery_score < 60:
                observations += "Moderate recovery - train lightly"
            else:
                observations += "Good recovery - train hard"
            print(f"| {date} | {hrv} | {rhr} | {sleep} | {recovery_score} | {observations}")
            

if __name__ == "__main__": 
    main()