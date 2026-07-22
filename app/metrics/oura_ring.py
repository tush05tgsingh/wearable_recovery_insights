import math
from statistics import mean, stdev

def oura_readiness(
    hrv_ms: float | None,
    resting_hr: float | None,
    sleep_quality: float | None,  # 0-100
    sleep_consistency: float | None,  # 0-100 (past 2 weeks)
    activity_balance: float | None,  # -1 to +1 (under/overtraining)
    body_temp_deviation: float | None,  # degrees from baseline
    hrv_history: list[float],
    rhr_history: list[float],
    sleep_history: list[float],
) -> float | None:
    """
    Oura Readiness Score (0–100).
    Proprietary algorithm approximation using patent data.
    Weighs sleep quality heavily, includes activity balance & body temp.
    """
    if not hrv_history or not rhr_history:
        return None
    
    components = []
    
    # Sleep contribution (35%)
    if sleep_quality is not None:
        sleep_score = sleep_quality  # Already 0-100
        components.append(("Sleep", 0.35, sleep_score))
    
    # HRV contribution (30%)
    if hrv_ms is not None and hrv_history:
        log_hrv = [math.log(h) for h in hrv_history if h > 0]
        if log_hrv:
            hrv_baseline = mean(log_hrv)
            if len(log_hrv) < 2:
                hrv_std = 1.0
            else:
                hrv_std = stdev(log_hrv)
                if hrv_std <= 0:
                    hrv_std = 1.0
            
            hrv_z = (math.log(hrv_ms) - hrv_baseline) / hrv_std
            hrv_z = max(-3, min(3, hrv_z))
            hrv_score = 50 + (hrv_z * 16.67)  # -50 to +50 → 0-100
            components.append(("HRV", 0.30, max(0, min(100, hrv_score))))
    
    # RHR contribution (20%)
    if resting_hr is not None and rhr_history:
        rhr_history_clean = [r for r in rhr_history if r is not None]
        if rhr_history_clean:
            rhr_baseline = mean(rhr_history_clean)
            if len(rhr_history_clean) < 2:
                rhr_std = 1.0
            else:
                rhr_std = stdev(rhr_history_clean)
                if rhr_std <= 0:
                    rhr_std = 1.0
            
            rhr_z = (resting_hr - rhr_baseline) / rhr_std
            rhr_z = max(-3, min(3, -rhr_z))  # Inverted: low RHR is good
            rhr_score = 50 + (rhr_z * 16.67)
            components.append(("RHR", 0.20, max(0, min(100, rhr_score))))
    
    # Activity balance (10%) — negative if overtraining
    if activity_balance is not None:
        # -1 to +1 → penalty if >0.25 (overtraining)
        activity_score = 100 * (1 - abs(min(activity_balance, 0.25)) / 0.25)
        components.append(("Activity", 0.10, activity_score))
    
    # Body temperature (5%) — deviation from norm
    if body_temp_deviation is not None:
        temp_score = 100 * max(0, 1 - abs(body_temp_deviation) / 0.5)  # ±0.5°C is normal
        components.append(("Temp", 0.05, temp_score))
    
    if not components:
        return None
    
    total_weight = sum(w for _, w, _ in components)
    weighted_sum = sum(w * score for _, w, score in components)
    
    readiness = round(weighted_sum / total_weight if total_weight > 0 else 50)
    return max(0, min(100, readiness))