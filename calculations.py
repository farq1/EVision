
import math
import numpy as np

from vehicles import (
    AIR_DENSITY,
    GRAVITY,
    PASSENGER_MASS_KG
)


# ==========================================
# 1. TOTAL VEHICLE MASS
# ==========================================

def calculate_total_mass(
    vehicle,
    passengers=2,
    passenger_mass=PASSENGER_MASS_KG,
    luggage_mass=20
):

    return (
        vehicle["mass_kg"]
        + passengers * passenger_mass
        + luggage_mass
    )


# ==========================================
# 2. RESISTANCE FORCES
# ==========================================

def calculate_resistance(
    vehicle,
    passengers=2,
    passenger_mass=PASSENGER_MASS_KG,
    luggage_mass=20,
    speed_kmh=80,
    wind_speed=0,
    gradient_percent=0
):

    total_mass = calculate_total_mass(
        vehicle,
        passengers,
        passenger_mass,
        luggage_mass
    )

    speed_ms = speed_kmh / 3.6

    # Positive wind speed means headwind.
    # Negative wind speed means tailwind.
    relative_air_speed = speed_ms + wind_speed

    angle = math.atan(gradient_percent / 100)

    rolling_force = (
        vehicle["rolling_resistance"]
        * total_mass
        * GRAVITY
        * math.cos(angle)
    )

    aerodynamic_force = (
        0.5
        * AIR_DENSITY
        * vehicle["drag_coefficient"]
        * vehicle["frontal_area_m2"]
        * relative_air_speed
        * abs(relative_air_speed)
    )

    gradient_force = (
        total_mass
        * GRAVITY
        * math.sin(angle)
    )

    total_force = (
        rolling_force
        + aerodynamic_force
        + gradient_force
    )

    return {
        "Total Mass (kg)": total_mass,
        "Rolling Resistance (N)": rolling_force,
        "Aerodynamic Drag (N)": aerodynamic_force,
        "Gradient Resistance (N)": gradient_force,
        "Total Tractive Force (N)": total_force
    }


# ==========================================
# 3. POWER CALCULATION
# ==========================================

def calculate_power(
    vehicle,
    total_force,
    speed_kmh
):

    speed_ms = speed_kmh / 3.6

    efficiency = (
        vehicle["efficiency_min"]
        + vehicle["efficiency_max"]
    ) / 2

    wheel_power_kw = (
        total_force * speed_ms
    ) / 1000

    battery_power_kw = (
        wheel_power_kw / efficiency
    )

    return {
        "Wheel Power (kW)": wheel_power_kw,
        "Battery Power (kW)": battery_power_kw,
        "Drivetrain Efficiency (%)": efficiency * 100
    }


# ==========================================
# 4. JOURNEY ENERGY CALCULATION
# ==========================================

def calculate_journey_energy(
    battery_power_kw,
    distance_km,
    speed_kmh
):

    if distance_km <= 0 or speed_kmh <= 0:
        raise ValueError("Distance and speed must be greater than zero.")

    journey_time = distance_km / speed_kmh

    energy_used = battery_power_kw * journey_time

    consumption = (
        energy_used * 1000
    ) / distance_km

    return {
        "Journey Time (hours)": journey_time,
        "Energy Used (kWh)": energy_used,
        "Consumption (Wh/km)": consumption
    }


# ==========================================
# 5. BATTERY SOC CALCULATION
# ==========================================

def calculate_battery_soc(
    energy_used,
    battery_capacity,
    initial_soc=100
):

    if battery_capacity <= 0:
        raise ValueError("Battery capacity must be positive.")

    if not 0 <= initial_soc <= 100:
        raise ValueError("Initial SOC must be between 0 and 100.")

    initial_energy = (
        battery_capacity * initial_soc / 100
    )

    remaining_energy = max(
        0,
        initial_energy - energy_used
    )

    remaining_soc = (
        remaining_energy / battery_capacity
    ) * 100

    battery_used_percent = (
        energy_used / battery_capacity
    ) * 100

    return {
        "Initial Energy (kWh)": initial_energy,
        "Remaining Energy (kWh)": remaining_energy,
        "Remaining SOC (%)": remaining_soc,
        "Battery Used (%)": battery_used_percent
    }


# ==========================================
# 6. DRIVING RANGE
# ==========================================

def calculate_range(
    battery_capacity,
    consumption_wh_km,
    initial_soc=100,
    reserve_soc=10
):

    if battery_capacity <= 0 or consumption_wh_km <= 0:
        raise ValueError("Battery capacity and consumption must be positive.")

    if not 0 <= reserve_soc <= initial_soc <= 100:
        raise ValueError("SOC values must satisfy 0 <= reserve <= initial <= 100.")

    usable_energy = (
        battery_capacity
        * (initial_soc - reserve_soc)
        / 100
    )

    estimated_range = (
        usable_energy * 1000
    ) / consumption_wh_km

    return estimated_range


# ==========================================
# 7. AUXILIARY ENERGY
# ==========================================

def calculate_auxiliary_energy(
    auxiliary_power_w,
    journey_time_hours
):

    return (
        auxiliary_power_w / 1000
    ) * journey_time_hours


# ==========================================
# 8. REGENERATIVE BRAKING
# ==========================================

def calculate_regenerative_energy(
    total_mass,
    initial_speed_kmh,
    final_speed_kmh=0,
    regen_efficiency=0.65,
    braking_events=1
):

    if total_mass <= 0 or braking_events < 0:
        raise ValueError("Mass must be positive and braking events non-negative.")

    if not 0 <= regen_efficiency <= 1:
        raise ValueError("Regeneration efficiency must be between 0 and 1.")

    if initial_speed_kmh < 0 or final_speed_kmh < 0:
        raise ValueError("Speeds cannot be negative.")

    if final_speed_kmh > initial_speed_kmh:
        raise ValueError("Final speed cannot exceed initial speed.")

    initial_speed = initial_speed_kmh / 3.6
    final_speed = final_speed_kmh / 3.6

    kinetic_energy_kwh = (
        0.5
        * total_mass
        * (initial_speed**2 - final_speed**2)
    ) / 3600000

    recovered_energy = (
        kinetic_energy_kwh
        * regen_efficiency
        * braking_events
    )

    return {
        "Kinetic Energy per Event (kWh)": kinetic_energy_kwh,
        "Recovered Energy (kWh)": recovered_energy
    }


# ==========================================
# 9. COMPLETE JOURNEY MODEL
# ==========================================

def calculate_complete_journey(
    vehicle,
    distance_km=100,
    speed_kmh=80,
    initial_soc=100,
    passengers=2,
    passenger_mass=75,
    luggage_mass=20,
    wind_speed=0,
    gradient_percent=0,
    auxiliary_power_w=1200,
    regen_efficiency=0.65,
    braking_events=5,
    acceleration_events=5
):

    if distance_km <= 0 or speed_kmh <= 0:
        raise ValueError("Distance and speed must be greater than zero.")

    if acceleration_events < 0:
        raise ValueError("Acceleration events cannot be negative.")

    total_mass = calculate_total_mass(
        vehicle,
        passengers,
        passenger_mass,
        luggage_mass
    )

    resistance = calculate_resistance(
        vehicle,
        passengers,
        passenger_mass,
        luggage_mass,
        speed_kmh,
        wind_speed,
        gradient_percent
    )

    power = calculate_power(
        vehicle,
        resistance["Total Tractive Force (N)"],
        speed_kmh
    )

    journey = calculate_journey_energy(
        power["Battery Power (kW)"],
        distance_km,
        speed_kmh
    )

    efficiency = power["Drivetrain Efficiency (%)"] / 100

    journey_time = journey["Journey Time (hours)"]

    traction_energy = journey["Energy Used (kWh)"]

    speed_ms = speed_kmh / 3.6

    kinetic_energy = (
        0.5 * total_mass * speed_ms**2
    ) / 3600000

    acceleration_energy = (
        kinetic_energy / efficiency
    ) * acceleration_events

    regeneration = calculate_regenerative_energy(
        total_mass,
        speed_kmh,
        0,
        regen_efficiency,
        braking_events
    )

    recovered_energy = regeneration["Recovered Energy (kWh)"]

    auxiliary_energy = calculate_auxiliary_energy(
        auxiliary_power_w,
        journey_time
    )

    net_energy = (
        traction_energy
        + acceleration_energy
        + auxiliary_energy
        - recovered_energy
    )

    battery = calculate_battery_soc(
        net_energy,
        vehicle["battery_usable_kwh"],
        initial_soc
    )

    consumption = (
        net_energy * 1000
    ) / distance_km

    estimated_range = calculate_range(
        vehicle["battery_usable_kwh"],
        consumption,
        initial_soc,
        0
    )

    return {
        "Total Mass (kg)": total_mass,
        "Rolling Resistance (N)": resistance["Rolling Resistance (N)"],
        "Aerodynamic Drag (N)": resistance["Aerodynamic Drag (N)"],
        "Gradient Resistance (N)": resistance["Gradient Resistance (N)"],
        "Total Tractive Force (N)": resistance["Total Tractive Force (N)"],
        "Wheel Power (kW)": power["Wheel Power (kW)"],
        "Battery Power (kW)": power["Battery Power (kW)"],
        "Traction Energy (kWh)": traction_energy,
        "Acceleration Energy (kWh)": acceleration_energy,
        "Auxiliary Energy (kWh)": auxiliary_energy,
        "Recovered Energy (kWh)": recovered_energy,
        "Net Energy Used (kWh)": net_energy,
        "Consumption (Wh/km)": consumption,
        "Remaining SOC (%)": battery["Remaining SOC (%)"],
        "Estimated Range (km)": estimated_range
    }
