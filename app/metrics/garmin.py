import math
from statistics import mean, stdev
from dataclasses import dataclass

@dataclass
class GarminInput:
    hrv_ms: float | None
    resting_hr: float | None
    sleep_minutes: float | None
    sleep_quality: float | None  # 0-100 (sleep efficiency)
    previous_day_strain: float | None  # 0-21 scale

def get_baseline(history: list[float], log_space: bool = False) -> tuple[float, float] | None:
    """
    Compute mean and standard deviation for history safely.
    Returns (mean, stdev) or None if history is empty.
    """
    if log_space:
        values = [math.log(h) for h in history if h is not None and h > 0]
    else:
        values = [h for h in history if h is not None]
        
    if not values:
        return None
        
    mu = mean(values)
    if len(values) < 2:
        return mu, 1.0
        
    sd = stdev(values)
    return mu, (sd if sd > 0 else 1.0)

def garmin_body_battery(
    today: GarminInput,
    hrv_history: list[float],
    rhr_history: list[float],
    sleep_history: list[float],
    strain_history: list[float],
) -> float | None:
    """
    Garmin Body Battery (0–100).
    Approximation based on patent filings.
    Combines HRV, RHR, sleep quality, and training strain.
    """
    hrv_baseline = get_baseline(hrv_history, log_space=True)
    rhr_baseline = get_baseline(rhr_history, log_space=False)
    sleep_baseline = get_baseline(sleep_history, log_space=False)
    
    if not hrv_baseline or not rhr_baseline or not sleep_baseline:
        return None
    
    scores = []
    
    # HRV contribution (positive)
    if today.hrv_ms and today.hrv_ms > 0:
        hrv_z = (math.log(today.hrv_ms) - hrv_baseline[0]) / hrv_baseline[1]
        hrv_z = max(-3, min(3, hrv_z))
        scores.append(("HRV", hrv_z * 20))  # -60 to +60
    
    # RHR contribution (negative = bad)
    if today.resting_hr:
        rhr_z = (today.resting_hr - rhr_baseline[0]) / rhr_baseline[1]
        rhr_z = max(-3, min(3, rhr_z))
        scores.append(("RHR", -rhr_z * 20))  # inverted: high RHR = low battery
    
    # Sleep contribution
    if today.sleep_quality:
        sleep_z = (today.sleep_quality - sleep_baseline[0]) / sleep_baseline[1]
        sleep_z = max(-3, min(3, sleep_z))
        scores.append(("Sleep", sleep_z * 15))
    
    # Training strain (chronic load reduces battery)
    if today.previous_day_strain is not None and strain_history:
        strain_history_clean = [s for s in strain_history if s is not None]
        if strain_history_clean:
            strain_baseline = mean(strain_history_clean)
            strain_delta = today.previous_day_strain - strain_baseline
            scores.append(("Strain", -strain_delta * 5))  # high strain = lower battery
    
    if not scores:
        return None
    
    total = sum(score for _, score in scores)
    # Normalize to 0-100 with sigmoid
    battery = round(100 / (1 + math.exp(-total / 30)))
    return battery