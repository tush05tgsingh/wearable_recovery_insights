# app/metrics/recovery.py
# HRV (heart rate variability) - higher is better 70+(well-rested, low stress), 50-70(baseline range for most people), 30-50(stressed, fatigued, poor recovery), <30(Illness, extreme fatigue, overtraining)
# RHR (resting heart rate) - lower is better. 40-60(athlete), 60-70(average), 70-80(deconditioned, overtrained), >80(very poor recovery, illness)
# Sleep Performance: how well did I sleep compared to what I needed?

import math 
from dataclasses import dataclass
from statistics import mean, stdev

@dataclass
class DayInput:
    hrv_rmssd_ms: float |None
    resting_hr: float | None 
    sleep_minutes: float | None 
    sleep_needed_minutes: float | None 

@dataclass 
class History:
    hrv_values: list[float] # prior ~30 days 
    rhr: list[float]
    sleep_perf: list[float]

# gotta write three functions - each will compute a different component of the recovery score 
# basline, z-score and then  recovery_score(today, history)

# compute personal rolling baseline for each metric 
# HRV: use previous 28 days, exclude outliers
# RHR: use previous 28 days, exclude outliers 
# sleep: use last 7 days, treat "sleep needed" as the denominator for performance 0–100
def baseline(values: list[float]) -> tuple[float, float] | None:
    """
    compute baseline for a single metric from the last 28 days of values. 
    returns mean, stdev, or None if insufficient data
    """
    values = [v for v in values if v is not None]
    if len(values) < 7:
        return None 
    return (mean(values), stdev(values)) 


# How unusual is this value compared to my history? 
# this tells us how far from normal you are. Positive=good. Negative=bad
def z_score(value: float, mu:float, sigma:float) -> float:
    """
    Standardize a value around its mean and standard deviation (z-score).
    sigma == 0: treat as no variation -> return 0.0 (neutral)
    """
    if sigma == 0: 
        return 0.0
    zscore = (value - mu) / sigma
    zscore = max(-3.0, min(3.0, zscore)) # cap at +/-3 stddev so that extreme outliers don't dominate the score, bound the influence any single input can have on your output
    return zscore

def recovery(today: DayInput, history: History) -> float | None: 
    """
    Compute recovery score (0–100) for today using the WHOOP-style methodology: 50% HRV, 25% RHR, 25% sleep.
    Returns None if any component is missing or if history is insufficient for baselines.
    """

     # Combine z-scores into a single recovery score: 50% HRV, 25% RHR, 25% sleep
    #"missing data loses confidence, so it should shrink the evidence base — not fake a neutral observation.
    parts = []

    # -----------------------------HRV ----------------------------------------

    # HRV — z-scored in log space (HRV is log-normally distributed)
    hrv_baseline = baseline([math.log(v) for v in history.hrv_values])
    if today.hrv_rmssd_ms is not None and hrv_baseline is not None:
        hrv_z = z_score(math.log(today.hrv_rmssd_ms), hrv_baseline[0], hrv_baseline[1])
        parts.append((0.5, hrv_z))
    
    # RHR — negated: elevated resting HR means WORSE recovery
    rhr_baseline = baseline(history.rhr)
    if rhr_baseline is not None and today.resting_hr is not None:
        rhr_z = - z_score(today.resting_hr, rhr_baseline[0], rhr_baseline[1])
        parts.append((0.25, rhr_z))

    # Sleep performance: % of sleep needed
    sleep_baseline = baseline(history.sleep_perf)       
    if (today.sleep_minutes is not None and today.sleep_needed_minutes is not None and sleep_baseline is not None):
        sleep_pct = min(100.0,(today.sleep_minutes / today.sleep_needed_minutes) * 100)
        sleep_z = z_score(sleep_pct, sleep_baseline[0], sleep_baseline[1])
        parts.append((0.25, sleep_z))  
    
    if not parts: 
        return None 
    
    total_weight = sum(w for w, _ in parts)
    weighted_sum = sum(w * z for w, z in parts)
    
    recovery_score = weighted_sum / total_weight * 12.5
    recovery_score = round(100  / (1 + math.exp(-1.1 * recovery_score)))
    
    return recovery_score


    
   