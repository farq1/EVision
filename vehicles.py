import pandas as pd

# ==========================================
# EVISION VEHICLE DATABASE
# ==========================================

vehicles = {
    "BYD ATTO 3 Evo": {
        "mass_kg": 1990,
        "drag_coefficient": 0.290,
        "frontal_area_m2": 2.54,
        "rolling_resistance": 0.0085,

        "battery_usable_kwh": 74.8,
        "battery_nominal_kwh": 76.0,

        "consumption_wh_km": 185,
        "efficiency_min": 0.88,
        "efficiency_max": 0.90,

        "range_km": 405,
        "top_speed_kmh": 160,
        "max_dc_charging_kw": 220,
        "max_ac_charging_kw": 11,

        "driving_modes": {
            "Eco": {
                "speed_factor": 0.90,
                "aux_factor": 0.75,
                "efficiency_offset": 0.02,
                "label": "Eco — Lower aux draw, smoother acceleration",
            },
            "Normal": {
                "speed_factor": 1.00,
                "aux_factor": 1.00,
                "efficiency_offset": 0.00,
                "label": "Normal — Balanced everyday driving",
            },
            "Sport": {
                "speed_factor": 1.12,
                "aux_factor": 1.20,
                "efficiency_offset": -0.04,
                "label": "Sport — Sharper throttle, higher power draw",
            },
        },
    },

    "Tesla Model 3": {
        "mass_kg": 1762,
        "drag_coefficient": 0.219,
        "frontal_area_m2": 2.22,
        "rolling_resistance": 0.0080,

        "battery_usable_kwh": 60.0,
        "battery_nominal_kwh": 64.0,

        "consumption_wh_km": 133,
        "efficiency_min": 0.90,
        "efficiency_max": 0.92,

        "range_km": 450,
        "top_speed_kmh": 200,
        "max_dc_charging_kw": 170,
        "max_ac_charging_kw": 11,

        "driving_modes": {
            "Eco": {
                "speed_factor": 0.90,
                "aux_factor": 0.75,
                "efficiency_offset": 0.02,
                "label": "Eco — Chill acceleration & eco climate",
            },
            "Normal": {
                "speed_factor": 1.00,
                "aux_factor": 1.00,
                "efficiency_offset": 0.00,
                "label": "Normal — Standard driving profile",
            },
            "Sport": {
                "speed_factor": 1.15,
                "aux_factor": 1.20,
                "efficiency_offset": -0.05,
                "label": "Sport — Performance response, higher draw",
            },
        },
    },
}


# ==========================================
# SHARED ENGINEERING CONSTANTS
# ==========================================

AIR_DENSITY = 1.225
GRAVITY = 9.81
PASSENGER_MASS_KG = 75


# ==========================================
# VEHICLE DATABASE TABLE
# ==========================================

vehicle_df = pd.DataFrame(vehicles).T

vehicle_df["efficiency_avg"] = (
    vehicle_df["efficiency_min"]
    + vehicle_df["efficiency_max"]
) / 2

vehicle_df["CdA"] = (
    vehicle_df["drag_coefficient"]
    * vehicle_df["frontal_area_m2"]
)


def get_vehicle_data(vehicle_name):
    """Return the specifications of a selected vehicle."""
    return vehicles[vehicle_name]