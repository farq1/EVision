import html
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from calculations import calculate_complete_journey
from vehicles import vehicles

# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="EVision | EV Energy Analyzer",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# 2. DESIGN TOKENS & CONSTANTS
# =========================================================

NAVY = "#0B1F33"
NAVY_SURFACE = "#132D46"
NAVY_ACTIVE = "#1A4367"
BLUE = "#0F6292"
TEAL = "#0D9488"
TEAL_BRIGHT = "#2DD4BF"
GOLD = "#C8922E"
SLATE_900 = "#0F172A"
SLATE_700 = "#334155"
SLATE_500 = "#64748B"
BORDER = "#E2E8F0"
CANVAS = "#F6F8FB"

EMERALD = "#059669"
AMBER = "#D97706"
ROSE = "#DC2626"

_app_dir = Path(__file__).parent
LOGO_PATH = next(
    (p for name in ["uet_logo.png", "uet_logo.jpg", "uet_logo.jpeg", "uet_logo.webp"]
     if (p := _app_dir / name).exists()),
    _app_dir / "uet_logo.png",
)
PAGES = [
    "Dashboard",
    "Vehicle Configuration",
    "Journey Configuration",
    "Energy Analysis",
    "Vehicle Comparison",
    "Engineering Recommendations",
    "References & Sources",
]

DEFAULT_DRIVING_MODES = {
    "Eco": {"speed_factor": 0.90, "aux_factor": 0.75, "efficiency_offset": 0.02, "label": "Eco — Lower aux draw, smoother acceleration"},
    "Normal": {"speed_factor": 1.00, "aux_factor": 1.00, "efficiency_offset": 0.00, "label": "Normal — Balanced everyday driving"},
    "Sport": {"speed_factor": 1.12, "aux_factor": 1.20, "efficiency_offset": -0.04, "label": "Sport — Sharper throttle, higher power draw"},
}

DEFAULT_JOURNEY = {
    "distance_km": 100.0,
    "speed_kmh": 80,
    "initial_soc": 100,
    "target_soc": 20,
    "passengers": 2,
    "passenger_mass": 75,
    "luggage_mass": 20,
    "wind_speed_kmh": 0,
    "gradient_percent": 0.0,
    "auxiliary_power_w": 1200,
}

JOURNEY_PRESETS = {
    "City Commute": {
        "distance_km": 40.0,
        "speed_kmh": 50,
        "initial_soc": 90,
        "target_soc": 20,
        "passengers": 1,
        "passenger_mass": 75,
        "luggage_mass": 10,
        "wind_speed_kmh": 0,
        "gradient_percent": 0.0,
        "auxiliary_power_w": 900,
    },
    "M-2 Motorway": {
        "distance_km": 375.0,
        "speed_kmh": 110,
        "initial_soc": 100,
        "target_soc": 15,
        "passengers": 3,
        "passenger_mass": 75,
        "luggage_mass": 45,
        "wind_speed_kmh": 0,
        "gradient_percent": 0.5,
        "auxiliary_power_w": 1500,
    },
    "Hilly Ascent": {
        "distance_km": 120.0,
        "speed_kmh": 70,
        "initial_soc": 95,
        "target_soc": 20,
        "passengers": 4,
        "passenger_mass": 75,
        "luggage_mass": 50,
        "wind_speed_kmh": 10,
        "gradient_percent": 4.0,
        "auxiliary_power_w": 1800,
    },
    "Headwind Cruise": {
        "distance_km": 200.0,
        "speed_kmh": 100,
        "initial_soc": 100,
        "target_soc": 20,
        "passengers": 2,
        "passenger_mass": 75,
        "luggage_mass": 25,
        "wind_speed_kmh": 30,
        "gradient_percent": 0.0,
        "auxiliary_power_w": 1400,
    },
}

WIDGET_CONFIG = {
    "distance_input": "distance_km",
    "speed_input": "speed_kmh",
    "soc_input": "initial_soc",
    "target_soc_input": "target_soc",
    "passengers_input": "passengers",
    "passenger_mass_input": "passenger_mass",
    "luggage_input": "luggage_mass",
    "wind_input": "wind_speed_kmh",
    "gradient_input": "gradient_percent",
    "auxiliary_input": "auxiliary_power_w",
}


# =========================================================
# 3. SESSION STATE MANAGEMENT
# =========================================================

if "journey_config" not in st.session_state:
    st.session_state.journey_config = DEFAULT_JOURNEY.copy()

if "main_navigation" not in st.session_state:
    st.session_state.main_navigation = PAGES[0]

if "selected_vehicle" not in st.session_state:
    st.session_state.selected_vehicle = list(vehicles.keys())[0]

if "driving_mode" not in st.session_state:
    st.session_state.driving_mode = "Normal"

for widget_key, config_key in WIDGET_CONFIG.items():
    if widget_key not in st.session_state:
        st.session_state[widget_key] = st.session_state.journey_config[config_key]


def get_vehicle_top_speed(vehicle_name, vehicle_dict):
    if "top_speed_kmh" in vehicle_dict:
        return int(vehicle_dict["top_speed_kmh"])
    return 200 if "tesla" in vehicle_name.lower() else 160


def get_vehicle_modes(vehicle_dict):
    return vehicle_dict.get("driving_modes", DEFAULT_DRIVING_MODES)


def save_journey_value(config_name, widget_key):
    st.session_state.journey_config[config_name] = st.session_state[widget_key]


def apply_journey_preset(preset_values):
    st.session_state.journey_config = preset_values.copy()
    for widget_key, config_key in WIDGET_CONFIG.items():
        st.session_state[widget_key] = preset_values[config_key]


def get_active_preset_name():
    cfg = st.session_state.journey_config
    for name, vals in JOURNEY_PRESETS.items():
        if all(float(cfg[k]) == float(vals[k]) for k in vals):
            return name
    if all(float(cfg[k]) == float(DEFAULT_JOURNEY[k]) for k in DEFAULT_JOURNEY):
        return "Reset Defaults"
    return None


def set_page(target_page):
    st.session_state.main_navigation = target_page


# =========================================================
# 4. EVISION DESIGN SYSTEM (CSS)
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    color-scheme: light !important;
    --ev-navy: #0B1F33;
    --ev-navy-surface: #132D46;
    --ev-navy-active: #1A4367;
    --ev-blue: #0F6292;
    --ev-teal: #0D9488;
    --ev-teal-bright: #2DD4BF;
    --ev-gold: #C8922E;
    --ev-canvas: #F6F8FB;
    --ev-card: #FFFFFF;
    --ev-border: #E2E8F0;
    --ev-text: #0F172A;
    --ev-body: #334155;
    --ev-muted: #64748B;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

.stApp {
    background-color: var(--ev-canvas) !important;
    color: var(--ev-body) !important;
}

header[data-testid="stHeader"] {
    background-color: transparent !important;
    border-bottom: none !important;
    height: 2.5rem !important;
}

header[data-testid="stHeader"] button,
header[data-testid="stHeader"] svg {
    color: var(--ev-navy) !important;
    fill: var(--ev-navy) !important;
}

/* Visible sidebar UNHIDE button */
[data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"] {
    background-color: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 8px !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.08) !important;
    color: #0B1F33 !important;
    opacity: 1 !important;
    visibility: visible !important;
}

[data-testid="collapsedControl"] button,
[data-testid="stExpandSidebarButton"] button,
[data-testid="collapsedControl"] svg,
[data-testid="stExpandSidebarButton"] svg {
    color: #0B1F33 !important;
    fill: #0B1F33 !important;
    opacity: 1 !important;
}

[data-testid="collapsedControl"]:hover,
[data-testid="stExpandSidebarButton"]:hover {
    background-color: #EFF6FF !important;
    border-color: #0F6292 !important;
}

[data-testid="stToolbar"] { right: 1rem; top: 0.25rem; }

[data-testid="stDecoration"] {
    background: linear-gradient(90deg, #0B1F33 0%, #0F6292 55%, #0D9488 100%) !important;
    height: 3px !important;
}

[data-testid="stMain"] .block-container {
    max-width: 1520px;
    padding: 3.1rem 2.2rem 1.0rem 2.2rem !important;
}

[data-testid="stMain"] [data-testid="stVerticalBlock"] { gap: 0.6rem !important; }

h1, h2, h3, h4 {
    color: var(--ev-text) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    letter-spacing: -0.025em !important;
}

p, label, .stMarkdown { color: var(--ev-body); }
[data-testid="stCaptionContainer"] p { color: var(--ev-muted) !important; font-size: 13px !important; }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
    background-color: var(--ev-navy) !important;
    border-right: 1px solid #16304B !important;
    min-width: 286px !important;
    max-width: 286px !important;
}

section[data-testid="stSidebar"] > div:first-child {
    background-color: var(--ev-navy) !important;
    padding: 0.55rem 0.95rem 0.85rem 0.95rem !important;
}

[data-testid="stSidebarHeader"] {
    height: 2rem !important;
    min-height: 2rem !important;
    padding: 0.3rem 0.4rem 0 0 !important;
    margin-bottom: 0.15rem !important;
}

section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.42rem !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] { background-color: var(--ev-navy) !important; }
section[data-testid="stSidebar"] hr { border-color: rgba(148, 163, 184, 0.18) !important; margin: 0.7rem 0 !important; }
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span { color: #CBD5E1; }

[data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebarCollapseButton"] svg {
    color: #CBD5E1 !important;
    fill: #CBD5E1 !important;
}

.ev-brand { display: flex; align-items: center; gap: 12px; padding: 4px 4px 6px 4px; }
.ev-brand-mark {
    width: 44px; height: 44px; min-width: 44px; border-radius: 10px;
    background: #FFFFFF; color: #0B1F33; border: 2px solid #C8922E;
    display: flex; align-items: center; justify-content: center;
    font-size: 13px; font-weight: 800; letter-spacing: 0.04em;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
}
.ev-brand-title { color: #FFFFFF; font-size: 19px; font-weight: 800; letter-spacing: -0.02em; line-height: 1.15; }
.ev-brand-sub { color: #94A3B8; font-size: 10px; font-weight: 600; letter-spacing: 0.09em; text-transform: uppercase; margin-top: 2px; }
.ev-nav-heading {
    color: #5EEAD4; font-size: 10px; font-weight: 700; letter-spacing: 0.12em;
    text-transform: uppercase; padding: 2px 6px 6px 6px; margin-bottom: 2px; line-height: 1.3;
}

section[data-testid="stSidebar"] .stButton { margin-bottom: 0 !important; }
section[data-testid="stSidebar"] .stButton > button {
    width: 100% !important; min-height: 38px !important; padding: 0.42rem 0.85rem !important;
    border-radius: 8px !important; justify-content: flex-start !important; text-align: left !important;
    font-size: 13px !important; font-weight: 500 !important; box-shadow: none !important;
}
section[data-testid="stSidebar"] .stButton > button > div,
section[data-testid="stSidebar"] .stButton > button [data-testid="stMarkdownContainer"] {
    width: 100% !important; display: flex !important; justify-content: flex-start !important; text-align: left !important;
}
section[data-testid="stSidebar"] .stButton > button p { text-align: left !important; width: 100% !important; }
section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
    background: transparent !important; color: #CBD5E1 !important; border: 1px solid transparent !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="secondary"] p { color: #CBD5E1 !important; font-size: 13px !important; font-weight: 500 !important; margin: 0 !important; }
section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover { background: rgba(255,255,255,0.07) !important; color: #FFFFFF !important; }
section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover p { color: #FFFFFF !important; }
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: #1A4367 !important; color: #FFFFFF !important;
    border: 1px solid rgba(94, 234, 212, 0.25) !important; box-shadow: inset 3px 0 0 #2DD4BF !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] p { color: #FFFFFF !important; font-size: 13px !important; font-weight: 600 !important; margin: 0 !important; }

.ev-meta-card {
    background: rgba(255, 255, 255, 0.055); border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 12px; padding: 16px; margin-top: 10px;
}
.ev-meta-title {
    color: #5EEAD4; font-size: 11.5px; font-weight: 800; letter-spacing: 0.11em;
    text-transform: uppercase; margin-bottom: 12px; padding-bottom: 7px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.18);
}
.ev-meta-grid { display: grid; grid-template-columns: 1fr; gap: 10px; }
.ev-meta-row { display: flex; flex-direction: column; gap: 1px; }
.ev-meta-key { color: #94A3B8; font-size: 10.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; }
.ev-meta-val { color: #FFFFFF; font-size: 14.5px; font-weight: 700; line-height: 1.25; }
.ev-meta-uni { margin-top: 8px; padding-top: 7px; border-top: 1px solid rgba(148, 163, 184, 0.2); line-height: 1.3; }
.ev-meta-uni-name { color: #E2E8F0; font-size: 13px; font-weight: 700; }
.ev-meta-uni-loc { color: #94A3B8; font-size: 12px; font-weight: 500; margin-top: 1px; }

/* ---------- Header & Context Strip ---------- */
.ev-topbar {
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
    gap: 12px; padding-bottom: 12px; margin-bottom: 8px; border-bottom: 1px solid var(--ev-border);
}
.ev-eyebrow { font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ev-blue); margin-bottom: 2px; }
.ev-page-title { color: var(--ev-text); font-size: 26px; font-weight: 800; letter-spacing: -0.03em; line-height: 1.14; margin: 0; }
.ev-page-subtitle { color: var(--ev-muted); font-size: 13.5px; margin-top: 3px; line-height: 1.35; }
.ev-context-strip {
    display: flex; flex-wrap: wrap; align-items: center; gap: 6px;
    background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 10px;
    padding: 6px 10px; box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
.ev-ctx-item { display: flex; align-items: baseline; gap: 4px; padding: 2px 8px; border-right: 1px solid #E2E8F0; }
.ev-ctx-item:last-child { border-right: none; }
.ev-ctx-label { font-size: 10.5px; font-weight: 600; color: var(--ev-muted); text-transform: uppercase; letter-spacing: 0.04em; }
.ev-ctx-value { font-size: 12.5px; font-weight: 700; color: var(--ev-text); font-variant-numeric: tabular-nums; }

/* ---------- Section Heading ---------- */
.ev-section {
    color: var(--ev-text); font-size: 15px; font-weight: 700; letter-spacing: -0.015em;
    margin: 12px 0 6px 0; display: flex; align-items: center; gap: 8px;
}
.ev-section::before { content: ""; width: 3px; height: 14px; border-radius: 2px; background: var(--ev-blue); display: inline-block; }

/* ---------- KPI Cards ---------- */
.ev-kpi-card {
    background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 12px;
    padding: 16px 18px 14px 18px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    min-height: 124px; height: 100%; display: flex; flex-direction: column; justify-content: space-between;
}
.ev-kpi-card:hover { border-color: #CBD5E1; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06); }
.ev-kpi-label { font-size: 11.5px; font-weight: 600; color: var(--ev-muted); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 6px; }
.ev-kpi-value-row { display: flex; align-items: baseline; gap: 6px; }
.ev-kpi-value { font-size: 29px; font-weight: 800; color: var(--ev-text); letter-spacing: -0.03em; line-height: 1.1; font-variant-numeric: tabular-nums; }
.ev-kpi-unit { font-size: 13.5px; font-weight: 600; color: var(--ev-muted); }
.ev-kpi-sub { margin-top: 7px; font-size: 12px; color: var(--ev-muted); display: flex; align-items: center; gap: 6px; font-variant-numeric: tabular-nums; }
.ev-bar-track { width: 100%; height: 6px; background: #E2E8F0; border-radius: 999px; margin-top: 8px; overflow: hidden; }
.ev-bar-fill { height: 100%; border-radius: 999px; }

/* ---------- Badges ---------- */
.ev-badge { display: inline-flex; align-items: center; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; white-space: nowrap; }
.ev-badge-green { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
.ev-badge-amber { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
.ev-badge-red { background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; }
.ev-badge-blue { background: #EFF6FF; color: #0F6292; border: 1px solid #BFDBFE; }
.ev-badge-slate { background: #F1F5F9; color: #475569; border: 1px solid #E2E8F0; }

/* ---------- Cards ---------- */
.ev-ref-card {
    background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 12px;
    padding: 16px 18px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04); margin-bottom: 10px;
    display: flex; flex-direction: column; gap: 6px;
}
.ev-ref-title { font-size: 15px; font-weight: 700; color: var(--ev-text); }
.ev-ref-desc { font-size: 12.5px; color: var(--ev-muted); line-height: 1.45; }
.ev-ref-link { font-size: 12.5px; font-weight: 600; color: var(--ev-blue) !important; text-decoration: none; word-break: break-all; }
.ev-ref-link:hover { text-decoration: underline; }

.ev-cfg-title {
    font-size: 13px; font-weight: 700; color: var(--ev-blue); text-transform: uppercase;
    letter-spacing: 0.06em; margin-bottom: 4px; padding-bottom: 6px; border-bottom: 1px solid #F1F5F9;
}

.ev-comp-card {
    background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 12px;
    padding: 16px 18px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04); margin-bottom: 12px;
}
.ev-comp-header {
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
    gap: 8px; padding-bottom: 12px; margin-bottom: 12px; border-bottom: 1px solid #F1F5F9;
}
.ev-comp-name { font-size: 17px; font-weight: 700; color: var(--ev-text); display: flex; align-items: center; gap: 8px; }
.ev-swatch { width: 10px; height: 10px; border-radius: 3px; display: inline-block; }
.ev-comp-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.ev-comp-stat-label { font-size: 10.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; color: var(--ev-muted); margin-bottom: 3px; }
.ev-comp-stat-val { font-size: 19px; font-weight: 800; color: var(--ev-text); font-variant-numeric: tabular-nums; line-height: 1.15; }
.ev-comp-stat-unit { font-size: 11px; font-weight: 600; color: var(--ev-muted); margin-left: 2px; }
.ev-comp-stat-delta { font-size: 11px; font-weight: 600; margin-top: 2px; font-variant-numeric: tabular-nums; }

.ev-summary-banner {
    background: #FFFFFF; border: 1px solid #DCE7F2; border-left: 4px solid var(--ev-teal);
    border-radius: 10px; padding: 11px 16px; margin-bottom: 14px; font-size: 13px;
    color: var(--ev-body); line-height: 1.5; box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}

[data-testid="stPlotlyChart"] {
    background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 11px;
    padding: 8px 12px 4px 12px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}

.ev-telemetry-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-top: 4px; }
.ev-telemetry-item {
    background: #FFFFFF; border: 1px solid var(--ev-border); border-radius: 11px;
    padding: 13px 16px; display: flex; align-items: center; justify-content: space-between;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}
.ev-telemetry-text { display: flex; flex-direction: column; gap: 2px; }
.ev-telemetry-label { font-size: 12px; color: var(--ev-text); font-weight: 700; }
.ev-telemetry-hint { font-size: 11px; color: var(--ev-muted); }
.ev-telemetry-val { font-size: 18px; color: var(--ev-blue); font-weight: 800; font-variant-numeric: tabular-nums; }

.ev-rec-card {
    background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 11px;
    padding: 14px 16px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03); height: 100%; margin-bottom: 10px;
}
.ev-rec-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 6px; }
.ev-rec-title { font-size: 13.5px; font-weight: 700; color: var(--ev-text); }
.ev-rec-body { font-size: 12.5px; color: var(--ev-body); line-height: 1.5; }

.ev-status-banner {
    border-radius: 11px; padding: 14px 18px; margin: 12px 0 16px 0;
    display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; border: 1px solid;
}
.ev-status-green { background: #ECFDF5; border-color: #A7F3D0; color: #065F46; }
.ev-status-amber { background: #FFFBEB; border-color: #FDE68A; color: #92400E; }
.ev-status-red { background: #FEF2F2; border-color: #FECACA; color: #991B1B; }
.ev-status-title { font-size: 14px; font-weight: 700; margin-bottom: 3px; }
.ev-status-text { font-size: 12.5px; line-height: 1.45; opacity: 0.92; }

[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--ev-card) !important; border: 1px solid var(--ev-border) !important;
    border-radius: 12px !important; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
    padding: 10px 12px !important; margin-bottom: 6px !important;
}

/* Main Area Buttons (incl. Highlighted Quick Scenario) */
[data-testid="stMain"] .stButton > button[kind="secondary"] {
    background: #FFFFFF !important; color: var(--ev-text) !important;
    border: 1px solid #CBD5E1 !important; border-radius: 8px !important;
    font-size: 12.5px !important; font-weight: 600 !important; padding: 0.45rem 0.9rem !important;
}
[data-testid="stMain"] .stButton > button[kind="secondary"]:hover {
    border-color: var(--ev-blue) !important; color: var(--ev-blue) !important; background: #F0F9FF !important;
}
[data-testid="stMain"] .stButton > button[kind="primary"] {
    background: var(--ev-navy) !important; color: #FFFFFF !important;
    border: 1px solid var(--ev-teal) !important; border-radius: 8px !important;
    font-size: 12.5px !important; font-weight: 700 !important; padding: 0.45rem 0.9rem !important;
    box-shadow: 0 3px 10px rgba(11, 31, 51, 0.18), inset 0 -2px 0 var(--ev-teal-bright) !important;
}
[data-testid="stMain"] .stButton > button[kind="primary"] p { color: #FFFFFF !important; font-weight: 700 !important; margin: 0 !important; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid var(--ev-border); margin-bottom: 14px; background: transparent; }
.stTabs [data-baseweb="tab"] {
    height: auto !important; padding: 9px 18px !important; margin: 0 !important;
    background: transparent !important; border: none !important; border-bottom: 2px solid transparent !important;
    border-radius: 8px 8px 0 0 !important; color: var(--ev-muted) !important; font-weight: 600 !important;
}
.stTabs [data-baseweb="tab"] p { color: var(--ev-muted) !important; font-size: 13.5px !important; font-weight: 600 !important; margin: 0 !important; }
.stTabs [data-baseweb="tab"][aria-selected="true"] { background: #EFF6FF !important; border-bottom: 2px solid var(--ev-blue) !important; }
.stTabs [data-baseweb="tab"][aria-selected="true"] p { color: var(--ev-blue) !important; font-weight: 700 !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--ev-blue) !important; height: 2px !important; }

/* Selects & Inputs */
[data-testid="stSelectbox"] div[data-baseweb="select"],
[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
[data-baseweb="select"] > div,
[data-baseweb="popover"],
ul[role="listbox"],
li[role="option"] { background-color: #FFFFFF !important; color: #0F172A !important; }
[data-testid="stSelectbox"] div[data-baseweb="select"] > div { border: 1px solid #CBD5E1 !important; border-radius: 8px !important; }
[data-testid="stSelectbox"] span { color: #0F172A !important; }
.stNumberInput > div > div { background: #FFFFFF !important; border-radius: 8px !important; }
.stNumberInput input { background: #FFFFFF !important; color: var(--ev-text) !important; font-variant-numeric: tabular-nums; }

/* Tables */
.ev-table-wrap { background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 12px; overflow: hidden; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04); margin-bottom: 12px; }
table.ev-table { width: 100%; border-collapse: collapse; font-size: 13px; }
table.ev-table thead th { background: #F8FAFC; color: var(--ev-muted); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; padding: 10px 14px; text-align: left; border-bottom: 1px solid var(--ev-border); }
table.ev-table thead th.num, table.ev-table tbody td.num { text-align: right; font-variant-numeric: tabular-nums; }
table.ev-table tbody td { padding: 10px 14px; color: var(--ev-body); border-bottom: 1px solid #F1F5F9; }
table.ev-table tbody tr:last-child td { border-bottom: none; }
table.ev-table tbody td.param { color: var(--ev-text); font-weight: 600; }
table.ev-table tbody tr.total-row td { background: #F8FAFC; color: var(--ev-text); font-weight: 700; border-top: 1px solid var(--ev-border); }

/* Footer */
.ev-footer {
    margin-top: 14px; padding-top: 10px; border-top: 1px solid var(--ev-border);
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;
    gap: 8px; color: var(--ev-muted); font-size: 11.5px;
}

/* SOC Track */
.ev-soc-panel { background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 12px; padding: 18px 20px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04); margin-top: 10px; }
.ev-soc-track { position: relative; width: 100%; height: 28px; background: #E2E8F0; border-radius: 8px; overflow: visible; margin: 14px 0 8px 0; }
.ev-soc-initial { position: absolute; top: 0; left: 0; height: 100%; background: #CBD5E1; border-radius: 8px; }
.ev-soc-remaining { position: absolute; top: 0; left: 0; height: 100%; border-radius: 8px; transition: width 0.3s ease; }
.ev-soc-reserve-line { position: absolute; top: -6px; bottom: -6px; left: 10%; width: 2px; background: #DC2626; z-index: 3; }
.ev-soc-legend { position: relative; height: 18px; font-size: 11.5px; color: var(--ev-muted); font-variant-numeric: tabular-nums; }

@media (max-width: 960px) {
    [data-testid="stMain"] .block-container { padding: 2.6rem 1rem 0.8rem 1rem !important; }
    .ev-comp-stats, .ev-telemetry-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# 5. HELPER FUNCTIONS & UI COMPONENTS
# =========================================================

def run_vehicle_calculation(vehicle, overrides=None, mode_name=None, vehicle_name=None):
    cfg = st.session_state.journey_config.copy()
    if overrides:
        cfg.update(overrides)

    active_mode = mode_name or st.session_state.driving_mode
    mode_cfg = get_vehicle_modes(vehicle).get(active_mode, DEFAULT_DRIVING_MODES["Normal"])

    adj_vehicle = vehicle.copy()
    eff_off = mode_cfg.get("efficiency_offset", 0.0)
    adj_vehicle["efficiency_min"] = max(0.50, min(0.98, vehicle["efficiency_min"] + eff_off))
    adj_vehicle["efficiency_max"] = max(0.55, min(0.99, vehicle["efficiency_max"] + eff_off))

    eff_aux = cfg["auxiliary_power_w"] * mode_cfg.get("aux_factor", 1.0)
    top_spd = get_vehicle_top_speed(vehicle_name or st.session_state.selected_vehicle, vehicle)
    eff_speed = min(top_spd, cfg["speed_kmh"])

    return calculate_complete_journey(
        vehicle=adj_vehicle,
        distance_km=cfg["distance_km"],
        speed_kmh=eff_speed,
        initial_soc=cfg["initial_soc"],
        passengers=cfg["passengers"],
        passenger_mass=cfg["passenger_mass"],
        luggage_mass=cfg["luggage_mass"],
        wind_speed=cfg["wind_speed_kmh"] / 3.6,
        gradient_percent=cfg["gradient_percent"],
        auxiliary_power_w=eff_aux,
    )


def section_title(title):
    st.markdown(f'<div class="ev-section">{html.escape(title)}</div>', unsafe_allow_html=True)


def render_page_header(title, subtitle, eyebrow="EVision Motorway Analyzer"):
    cfg = st.session_state.journey_config
    items = [
        ("Mode", st.session_state.driving_mode),
        ("Dist", f"{cfg['distance_km']:.0f} km"),
        ("Speed", f"{cfg['speed_kmh']} km/h"),
        ("SOC", f"{cfg['initial_soc']}%→{cfg.get('target_soc', 20)}%"),
        ("Load", f"{cfg['passengers']} pax"),
    ]
    if cfg["wind_speed_kmh"] != 0:
        direction = "HW" if cfg["wind_speed_kmh"] > 0 else "TW"
        items.append(("Wind", f"{abs(cfg['wind_speed_kmh'])} km/h {direction}"))
    if cfg["gradient_percent"] != 0:
        items.append(("Grade", f"{cfg['gradient_percent']:+.1f}%"))

    chips_html = "".join(
        f'<div class="ev-ctx-item"><span class="ev-ctx-label">{k}</span><span class="ev-ctx-value">{v}</span></div>'
        for k, v in items
    )
    st.markdown(
        f"""
        <div class="ev-topbar">
            <div>
                <div class="ev-eyebrow">{html.escape(eyebrow)}</div>
                <div class="ev-page-title">{html.escape(title)}</div>
                <div class="ev-page-subtitle">{html.escape(subtitle)}</div>
            </div>
            <div class="ev-context-strip">{chips_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label, value, unit="", sub_html="", progress_pct=None, progress_color=TEAL):
    bar_html = ""
    if progress_pct is not None:
        clamped = max(0.0, min(100.0, float(progress_pct)))
        bar_html = (
            f'<div class="ev-bar-track">'
            f'<div class="ev-bar-fill" style="width:{clamped:.1f}%;background:{progress_color};"></div>'
            f'</div>'
        )
    unit_html = f'<span class="ev-kpi-unit">{html.escape(unit)}</span>' if unit else ""
    sub_block = f'<div class="ev-kpi-sub">{sub_html}</div>' if sub_html else ""
    st.markdown(
        f"""
        <div class="ev-kpi-card">
            <div class="ev-kpi-label">{html.escape(label)}</div>
            <div class="ev-kpi-value-row">
                <span class="ev-kpi-value">{html.escape(value)}</span>
                {unit_html}
            </div>
            {sub_block}
            {bar_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def soc_color(soc_pct, target_soc=None):
    threshold = target_soc if target_soc is not None else 10
    if soc_pct < threshold:
        return ROSE
    if soc_pct < threshold + 10:
        return AMBER
    return TEAL


def soc_badge(soc_pct, target_soc=None):
    if target_soc is not None:
        if soc_pct < target_soc:
            return f'<span class="ev-badge ev-badge-red">Below {target_soc:.0f}% Target</span>'
        if soc_pct < target_soc + 10:
            return f'<span class="ev-badge ev-badge-amber">Near {target_soc:.0f}% Target</span>'
        return f'<span class="ev-badge ev-badge-green">Meets {target_soc:.0f}% Target</span>'
    if soc_pct < 10:
        return '<span class="ev-badge ev-badge-red">Critical Reserve</span>'
    if soc_pct < 20:
        return '<span class="ev-badge ev-badge-amber">Low Reserve</span>'
    return '<span class="ev-badge ev-badge-green">Above 10% Reserve</span>'


def render_html_table(headers, rows, align_right_cols=None, total_last=False):
    align_right_cols = set(align_right_cols or [])
    thead = "".join(
        f'<th class="{"num" if i in align_right_cols else ""}">{html.escape(str(h))}</th>'
        for i, h in enumerate(headers)
    )
    tbody_rows = []
    for r_idx, row in enumerate(rows):
        cls = ' class="total-row"' if (total_last and r_idx == len(rows) - 1) else ""
        cells = []
        for c_idx, val in enumerate(row):
            if c_idx == 0:
                cells.append(f'<td class="param">{html.escape(str(val))}</td>')
            elif c_idx in align_right_cols:
                cells.append(f'<td class="num">{val}</td>')
            else:
                cells.append(f"<td>{html.escape(str(val))}</td>")
        tbody_rows.append(f"<tr{cls}>{''.join(cells)}</tr>")
    st.markdown(
        f"""
        <div class="ev-table-wrap">
            <table class="ev-table">
                <thead><tr>{thead}</tr></thead>
                <tbody>{"".join(tbody_rows)}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig, height=315, show_legend=False):
    fig.update_layout(
        template="plotly_white",
        height=height,
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", color=SLATE_700, size=12),
        title=dict(
            font=dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", size=14.5, color=SLATE_900, weight="bold"),
            x=0.01, xanchor="left", y=0.96,
        ),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=14, r=16, t=46, b=36),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.18,
            xanchor="center",
            x=0.5,
            title=dict(text=""),
            font=dict(color=SLATE_700, size=11.5),
            bgcolor="rgba(255,255,255,0)",
        ),
        hoverlabel=dict(bgcolor="#0F172A", bordercolor="#0F172A", font=dict(color="#FFFFFF", size=12)),
        xaxis=dict(title_font=dict(color=SLATE_500, size=11.5), tickfont=dict(color=SLATE_700, size=11.5), gridcolor="#F1F5F9", zerolinecolor="#CBD5E1", showline=True, linecolor="#E2E8F0"),
        yaxis=dict(title_font=dict(color=SLATE_500, size=11.5), tickfont=dict(color=SLATE_700, size=11.5), gridcolor="#F1F5F9", zerolinecolor="#CBD5E1", showline=False),
        bargap=0.36,
    )
    return fig


def show_chart(fig, height=330, show_legend=False):
    fig = apply_plotly_theme(fig, height=height, show_legend=show_legend)
    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None,
        config={"displayModeBar": False, "responsive": True},
    )


def render_footer():
    st.markdown(
        """
        <div class="ev-footer">
            <span><strong>EVision</strong> &middot; Electric Vehicle Motorway Energy Analyzer</span>
            <span>ICP for Data Science &middot; University of Engineering and Technology, Lahore</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# 6. SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:
    if LOGO_PATH.exists():
        logo_col, text_col = st.columns([1, 2.6])
        with logo_col:
            st.image(str(LOGO_PATH), width=46)
        with text_col:
            st.markdown('<div style="padding-top:2px;"><div class="ev-brand-title">EVision</div><div class="ev-brand-sub">EV Energy Analyzer</div></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="ev-brand"><div class="ev-brand-mark">UET</div><div><div class="ev-brand-title">EVision</div><div class="ev-brand-sub">EV Energy Analyzer</div></div></div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown('<div class="ev-nav-heading" style="padding-bottom:10px;margin-bottom:6px;">Navigation</div>', unsafe_allow_html=True)

    current_page = st.session_state.main_navigation
    for nav_item in PAGES:
        is_active = current_page == nav_item
        st.button(
            nav_item,
            key=f"nav_btn_{nav_item}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
            on_click=set_page,
            args=(nav_item,),
        )

    st.markdown("---")
    st.markdown(
        """
        <div class="ev-meta-card">
            <div class="ev-meta-title">Project Information</div>
            <div class="ev-meta-grid">
                <div class="ev-meta-row">
                    <span class="ev-meta-key">Developed by</span>
                    <span class="ev-meta-val">Farhan Naeem</span>
                </div>
                <div class="ev-meta-row">
                    <span class="ev-meta-key">Reg. No.</span>
                    <span class="ev-meta-val">2025-AU-46</span>
                </div>
                <div class="ev-meta-row">
                    <span class="ev-meta-key">Submitted to</span>
                    <span class="ev-meta-val">Mr. Usman Sheikh</span>
                </div>
                <div class="ev-meta-row">
                    <span class="ev-meta-key">Course</span>
                    <span class="ev-meta-val">ICP for Data Science</span>
                </div>
            </div>
            <div class="ev-meta-uni">
                <div class="ev-meta-uni-name">University of Engineering &amp; Technology</div>
                <div class="ev-meta-uni-loc">Lahore, Pakistan</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

page = st.session_state.main_navigation


# =========================================================
# 7. PAGE: DASHBOARD
# =========================================================

if page == "Dashboard":
    render_page_header(
        "Executive Dashboard",
        "Real-time motorway energy consumption, range feasibility, and resistance overview.",
    )

    cfg = st.session_state.journey_config
    target_soc = float(cfg.get("target_soc", 20))
    lbl_col, ctrl_left, ctrl_right = st.columns([0.9, 2.2, 2.9], vertical_alignment="center")
    with lbl_col:
        st.markdown('<div style="font-size:12px;font-weight:700;color:#475569;text-transform:uppercase;letter-spacing:0.05em;">Active Vehicle</div>', unsafe_allow_html=True)
    with ctrl_left:
        selected_vehicle = st.selectbox("Active Electric Vehicle", list(vehicles.keys()), key="selected_vehicle", label_visibility="collapsed")

    vehicle = vehicles[selected_vehicle]
    result = run_vehicle_calculation(vehicle, vehicle_name=selected_vehicle)
    rem_soc = result["Remaining SOC (%)"]

    with ctrl_right:
        if rem_soc < target_soc:
            st.markdown(f'<div style="text-align:right;"><span class="ev-badge ev-badge-red">Below {target_soc:.0f}% Target &mdash; Action Needed</span></div>', unsafe_allow_html=True)
        elif rem_soc < target_soc + 10:
            st.markdown(f'<div style="text-align:right;"><span class="ev-badge ev-badge-amber">Tight Margin vs {target_soc:.0f}% Target</span></div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div style="text-align:right;"><span class="ev-badge ev-badge-green">Journey Feasible &mdash; Meets {target_soc:.0f}% Target</span></div>', unsafe_allow_html=True)

    initial_energy = vehicle["battery_usable_kwh"] * cfg["initial_soc"] / 100.0
    consumed_energy = min(initial_energy, max(0.0, result["Net Energy Used (kWh)"]))
    remaining_energy = max(0.0, initial_energy - consumed_energy)
    bench = vehicle["consumption_wh_km"]
    delta_wh = result["Consumption (Wh/km)"] - bench
    delta_cls = "ev-badge-green" if delta_wh <= 0 else "ev-badge-amber"

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Usable Battery", f"{vehicle['battery_usable_kwh']:.1f}", "kWh", f"{initial_energy:.1f} kWh available at {cfg['initial_soc']}% SOC")
    with k2:
        render_kpi_card("Energy Consumption", f"{result['Consumption (Wh/km)']:.1f}", "Wh/km", f'<span class="ev-badge {delta_cls}">{delta_wh:+.1f} vs {bench} bench</span>')
    with k3:
        range_margin = result["Estimated Range (km)"] - cfg["distance_km"]
        margin_txt = f"+{range_margin:.1f} km beyond destination" if range_margin >= 0 else f"{range_margin:.1f} km short of destination"
        render_kpi_card("Estimated Range", f"{result['Estimated Range (km)']:.1f}", "km", margin_txt)
    with k4:
        render_kpi_card("Remaining Battery", f"{rem_soc:.1f}", "%", soc_badge(rem_soc, target_soc), progress_pct=rem_soc, progress_color=soc_color(rem_soc, target_soc))

    section_title("Performance Overview")
    left, right = st.columns(2)
    with left:
        fig_donut = go.Figure(data=[go.Pie(
            labels=["Consumed Energy", "Remaining Energy"],
            values=[consumed_energy, remaining_energy],
            hole=0.58,
            marker=dict(colors=[BLUE, TEAL], line=dict(color="#FFFFFF", width=3)),
            textinfo="percent",
            textfont=dict(color="#FFFFFF", size=13),
            hovertemplate="<b>%{label}</b><br>%{value:.2f} kWh (%{percent})<extra></extra>",
        )])
        fig_donut.add_annotation(
            text=f"<b style='font-size:26px;color:#0F172A;'>{consumed_energy:.1f}</b><span style='font-size:12.5px;color:#64748B;'><br>kWh used</span>",
            x=0.5, y=0.5, showarrow=False, align="center",
        )
        fig_donut = apply_plotly_theme(fig_donut, height=345, show_legend=True)
        fig_donut.update_layout(title=dict(text="Battery Energy Distribution", x=0.01, xanchor="left", y=0.95), legend=dict(orientation="h", yanchor="top", y=-0.04, xanchor="center", x=0.5))
        st.plotly_chart(fig_donut, use_container_width=True, theme=None, config={"displayModeBar": False, "responsive": True})

    with right:
        force_df = pd.DataFrame({
            "Resistance": ["Gradient", "Rolling", "Aerodynamic"],
            "Force (N)": [result["Gradient Resistance (N)"], result["Rolling Resistance (N)"], result["Aerodynamic Drag (N)"]],
        })
        fig_force = px.bar(force_df, x="Force (N)", y="Resistance", orientation="h", title="Resistance Force Breakdown", color="Resistance", color_discrete_map={"Rolling": BLUE, "Aerodynamic": TEAL, "Gradient": GOLD}, text="Force (N)")
        fig_force.update_traces(texttemplate="%{text:.1f} N", textposition="outside", cliponaxis=False)
        fig_force.update_layout(xaxis_title="Force (N)", yaxis_title="", xaxis_range=[min(0, force_df["Force (N)"].min() * 1.25), max(force_df["Force (N)"].max(), 1.0) * 1.26])
        show_chart(fig_force, height=345, show_legend=False)

    section_title("Power & Load Telemetry")
    est_time_min = (cfg["distance_km"] / max(cfg["speed_kmh"], 1)) * 60.0
    hours, mins = int(est_time_min // 60), int(round(est_time_min % 60))
    time_str = f"{hours}h {mins}m" if hours > 0 else f"{mins} min"

    st.markdown(
        f"""
        <div class="ev-telemetry-grid">
            <div class="ev-telemetry-item"><div class="ev-telemetry-text"><span class="ev-telemetry-label">Total Tractive Force</span><span class="ev-telemetry-hint">Rolling + Aero + Grade</span></div><span class="ev-telemetry-val">{result['Total Tractive Force (N)']:.1f} N</span></div>
            <div class="ev-telemetry-item"><div class="ev-telemetry-text"><span class="ev-telemetry-label">Wheel Power</span><span class="ev-telemetry-hint">Mechanical output (F &times; v)</span></div><span class="ev-telemetry-val">{result['Wheel Power (kW)']:.2f} kW</span></div>
            <div class="ev-telemetry-item"><div class="ev-telemetry-text"><span class="ev-telemetry-label">Battery Power</span><span class="ev-telemetry-hint">Electrical draw (P / &eta;)</span></div><span class="ev-telemetry-val">{result['Battery Power (kW)']:.2f} kW</span></div>
            <div class="ev-telemetry-item"><div class="ev-telemetry-text"><span class="ev-telemetry-label">Est. Travel Time</span><span class="ev-telemetry-hint">At {cfg['speed_kmh']} km/h steady speed</span></div><span class="ev-telemetry-val">{time_str}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# 8. PAGE: VEHICLE CONFIGURATION
# =========================================================

elif page == "Vehicle Configuration":
    render_page_header("Vehicle Configuration", "Inspect physical, aerodynamic, battery, top speed, and drivetrain parameters for each EV.")

    selected_vehicle = st.selectbox("Select Electric Vehicle", list(vehicles.keys()), key="selected_vehicle")
    vehicle = vehicles[selected_vehicle]
    top_spd = get_vehicle_top_speed(selected_vehicle, vehicle)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Curb Mass", f"{vehicle['mass_kg']:,}", "kg", "Unladen vehicle weight")
    with c2:
        render_kpi_card("Usable Battery", f"{vehicle['battery_usable_kwh']:.1f}", "kWh", "Net pack capacity")
    with c3:
        render_kpi_card("Drag Coefficient", f"{vehicle['drag_coefficient']:.3f}", "Cd", f"Frontal area {vehicle['frontal_area_m2']} m²")
    with c4:
        render_kpi_card("Top Speed Limit", f"{top_spd}", "km/h", "Configured speed cap")

    left, right = st.columns([1.25, 1])
    with left:
        section_title("Full Technical Specifications")
        cd_a = vehicle["drag_coefficient"] * vehicle["frontal_area_m2"]
        rows = [
            ["Curb Mass", f"{vehicle['mass_kg']:,}", "kg"],
            ["Drag Coefficient (Cd)", f"{vehicle['drag_coefficient']:.3f}", "—"],
            ["Frontal Area (A)", f"{vehicle['frontal_area_m2']:.2f}", "m²"],
            ["Effective Drag Area (Cd·A)", f"{cd_a:.3f}", "m²"],
            ["Rolling Resistance (Crr)", f"{vehicle['rolling_resistance']:.4f}", "—"],
            ["Usable Battery Capacity", f"{vehicle['battery_usable_kwh']:.1f}", "kWh"],
            ["Top Speed Limit", f"{top_spd}", "km/h"],
            ["Benchmark Consumption", f"{vehicle['consumption_wh_km']}", "Wh/km"],
            ["Efficiency Range", f"{vehicle['efficiency_min']*100:.0f}–{vehicle['efficiency_max']*100:.0f}", "%"],
        ]
        render_html_table(["Engineering Parameter", "Value", "Unit"], rows, align_right_cols={1})
    with right:
        section_title("Benchmark Efficiency vs Fleet")
        fleet_df = pd.DataFrame([
            {"Vehicle": name, "Benchmark (Wh/km)": v["consumption_wh_km"], "Highlight": "Selected" if name == selected_vehicle else "Other"}
            for name, v in vehicles.items()
        ])
        fig_fleet = px.bar(fleet_df, x="Vehicle", y="Benchmark (Wh/km)", color="Highlight", color_discrete_map={"Selected": BLUE, "Other": "#94A3B8"}, text="Benchmark (Wh/km)", title="Rated Consumption Benchmark (Lower is Better)")
        fig_fleet.update_traces(texttemplate="%{text:.0f} Wh/km", textposition="outside", cliponaxis=False)
        fig_fleet.update_layout(xaxis_title="", yaxis_title="Wh/km", yaxis_range=[0, fleet_df["Benchmark (Wh/km)"].max() * 1.25])
        show_chart(fig_fleet, height=405, show_legend=False)


# =========================================================
# 9. PAGE: JOURNEY CONFIGURATION
# =========================================================

elif page == "Journey Configuration":
    render_page_header(
        "Journey Configuration",
        "Select vehicle, driving mode, target arrival SOC, and route parameters in one complete view.",
    )

    # Vehicle & Driving Mode selector row
    v_col, m_col = st.columns([1.4, 1.6])
    with v_col:
        st.selectbox("Active Vehicle", list(vehicles.keys()), key="selected_vehicle")
    active_vehicle_name = st.session_state.selected_vehicle
    active_vehicle = vehicles[active_vehicle_name]
    max_speed = get_vehicle_top_speed(active_vehicle_name, active_vehicle)

    # Clamp speed safely when switching from Tesla (200) to BYD (160)
    if st.session_state.speed_input > max_speed:
        st.session_state.speed_input = max_speed
        st.session_state.journey_config["speed_kmh"] = max_speed

    with m_col:
        st.radio(
            "Driving Mode",
            ["Eco", "Normal", "Sport"],
            horizontal=True,
            key="driving_mode",
            help="Adjusts drivetrain efficiency and auxiliary/HVAC power draw based on the selected vehicle's mode profile.",
        )
    mode_desc = get_vehicle_modes(active_vehicle)[st.session_state.driving_mode]["label"]
    st.caption(f"Active Mode: **{mode_desc}** | Max Speed for **{active_vehicle_name}**: **{max_speed} km/h**")

    section_title("Quick Scenarios")
    active_preset = get_active_preset_name()
    pcols = st.columns(len(JOURNEY_PRESETS) + 1)
    for idx, (preset_name, preset_vals) in enumerate(JOURNEY_PRESETS.items()):
        is_selected = active_preset == preset_name
        with pcols[idx]:
            st.button(
                f"✓ {preset_name}" if is_selected else preset_name,
                key=f"preset_{preset_name}",
                use_container_width=True,
                type="primary" if is_selected else "secondary",
                on_click=apply_journey_preset,
                args=(preset_vals,),
            )
    with pcols[-1]:
        is_default = active_preset == "Reset Defaults"
        st.button(
            "✓ Reset Defaults" if is_default else "Reset Defaults",
            key="preset_reset",
            use_container_width=True,
            type="primary" if is_default else "secondary",
            on_click=apply_journey_preset,
            args=(DEFAULT_JOURNEY,),
        )

    section_title("Route & Environment Parameters")
    col_a, col_b, col_c = st.columns(3)

    with col_a:
        with st.container(border=True):
            st.markdown('<div class="ev-cfg-title">1. Journey &amp; Battery</div>', unsafe_allow_html=True)
            st.number_input("Distance (km)", min_value=1.0, max_value=2000.0, step=5.0, key="distance_input", on_change=save_journey_value, args=("distance_km", "distance_input"))
            st.number_input(f"Driving Speed (km/h · max {max_speed})", min_value=20, max_value=max_speed, step=5, key="speed_input", on_change=save_journey_value, args=("speed_kmh", "speed_input"))
            st.slider("Initial Battery SOC (%)", min_value=0, max_value=100, key="soc_input", on_change=save_journey_value, args=("initial_soc", "soc_input"))
            st.slider("Target Arrival SOC (%)", min_value=5, max_value=90, key="target_soc_input", on_change=save_journey_value, args=("target_soc", "target_soc_input"))

    with col_b:
        with st.container(border=True):
            st.markdown('<div class="ev-cfg-title">2. Passengers &amp; Payload</div>', unsafe_allow_html=True)
            st.number_input("Number of Passengers", min_value=1, max_value=7, key="passengers_input", on_change=save_journey_value, args=("passengers", "passengers_input"))
            st.number_input("Avg. Passenger Mass (kg)", min_value=40, max_value=150, step=5, key="passenger_mass_input", on_change=save_journey_value, args=("passenger_mass", "passenger_mass_input"))
            st.number_input("Luggage Mass (kg)", min_value=0, max_value=300, step=5, key="luggage_input", on_change=save_journey_value, args=("luggage_mass", "luggage_input"))

    with col_c:
        with st.container(border=True):
            st.markdown('<div class="ev-cfg-title">3. Road &amp; Weather</div>', unsafe_allow_html=True)
            st.slider("Wind Speed (km/h)", min_value=-60, max_value=60, key="wind_input", on_change=save_journey_value, args=("wind_speed_kmh", "wind_input"))
            st.caption("Positive = headwind · Negative = tailwind")
            st.number_input("Road Gradient (%)", min_value=-15.0, max_value=15.0, step=0.5, key="gradient_input", on_change=save_journey_value, args=("gradient_percent", "gradient_input"))
            st.number_input("Auxiliary Power (W)", min_value=0, max_value=5000, step=100, key="auxiliary_input", on_change=save_journey_value, args=("auxiliary_power_w", "auxiliary_input"))

    cfg = st.session_state.journey_config
    payload_kg = cfg["passengers"] * cfg["passenger_mass"] + cfg["luggage_mass"]
    rel_air_kmh = max(0, cfg["speed_kmh"] + cfg["wind_speed_kmh"])
    travel_hrs = cfg["distance_km"] / max(cfg["speed_kmh"], 1)
    aux_kwh = (cfg["auxiliary_power_w"] / 1000.0) * travel_hrs

    section_title("Derived Journey Summary (Auto-Saved)")
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        render_kpi_card("Travel Time", f"{travel_hrs:.2f}", "hours", f"{int(round(travel_hrs * 60))} minutes at steady speed")
    with s2:
        render_kpi_card("Total Payload", f"{payload_kg}", "kg", f"{cfg['passengers']} × {cfg['passenger_mass']} kg + {cfg['luggage_mass']} kg")
    with s3:
        wind_note = "Headwind adds drag" if cfg["wind_speed_kmh"] > 0 else ("Tailwind lowers drag" if cfg["wind_speed_kmh"] < 0 else "Calm air conditions")
        render_kpi_card("Relative Air Speed", f"{rel_air_kmh}", "km/h", wind_note)
    with s4:
        render_kpi_card("Auxiliary Load", f"{aux_kwh:.2f}", "kWh", f"{cfg['auxiliary_power_w']} W base draw")

    section_title(f"Instant Fleet Feasibility Preview ({st.session_state.driving_mode} Mode)")
    preview_rows = []
    target_soc = float(cfg.get("target_soc", 20))
    for vname, vdata in vehicles.items():
        vres = run_vehicle_calculation(vdata, vehicle_name=vname)
        rem = vres["Remaining SOC (%)"]
        status_label = f"Below {target_soc:.0f}% Target" if rem < target_soc else ("Tight Margin" if rem < target_soc + 10 else "Meets Target")
        preview_rows.append([vname, f"{vres['Consumption (Wh/km)']:.1f}", f"{vres['Net Energy Used (kWh)']:.2f}", f"{vres['Estimated Range (km)']:.1f}", f"{rem:.1f}%", status_label])
    render_html_table(["Vehicle", "Consumption (Wh/km)", "Net Energy (kWh)", "Est. Range (km)", "Arrival SOC", "Target Status"], preview_rows, align_right_cols={1, 2, 3, 4})


# =========================================================
# 10. PAGE: ENERGY ANALYSIS (ALL 4 REQUIRED GRAPHS)
# =========================================================

elif page == "Energy Analysis":
    render_page_header("Energy Analysis", "Speed/range curves, SOC depletion, driving mode comparison, and resistive force breakdowns.")

    selected_vehicle = st.selectbox("Select Vehicle for Analysis", list(vehicles.keys()), key="selected_vehicle")
    vehicle = vehicles[selected_vehicle]
    result = run_vehicle_calculation(vehicle, vehicle_name=selected_vehicle)
    cfg = st.session_state.journey_config
    target_soc = float(cfg.get("target_soc", 20))
    max_spd = get_vehicle_top_speed(selected_vehicle, vehicle)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Net Energy Used", f"{result['Net Energy Used (kWh)']:.2f}", "kWh", f"Over {cfg['distance_km']:.1f} km ({st.session_state.driving_mode})")
    with k2:
        render_kpi_card("Consumption", f"{result['Consumption (Wh/km)']:.1f}", "Wh/km", f"Benchmark: {vehicle['consumption_wh_km']} Wh/km")
    with k3:
        render_kpi_card("Remaining SOC", f"{result['Remaining SOC (%)']:.1f}", "%", soc_badge(result["Remaining SOC (%)"], target_soc), progress_pct=result["Remaining SOC (%)"], progress_color=soc_color(result["Remaining SOC (%)"], target_soc))
    with k4:
        render_kpi_card("Estimated Range", f"{result['Estimated Range (km)']:.1f}", "km", f"From {cfg['initial_soc']}% starting SOC")

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "Speed & Range Curves",
        "SOC vs Distance",
        "Driving Modes",
        "Resistance Forces",
        "Power Profile",
        "Energy Breakdown",
    ])

    with tab1:
        speeds = list(range(40, max_spd + 1, 10))
        sweep_df = pd.DataFrame([
            {
                "Speed (km/h)": s,
                "Consumption (Wh/km)": run_vehicle_calculation(vehicle, overrides={"speed_kmh": s}, vehicle_name=selected_vehicle)["Consumption (Wh/km)"],
                "Estimated Range (km)": run_vehicle_calculation(vehicle, overrides={"speed_kmh": s}, vehicle_name=selected_vehicle)["Estimated Range (km)"],
            }
            for s in speeds
        ])
        cur_spd_clamped = min(cfg["speed_kmh"], max_spd)

        c_left, c_right = st.columns(2)
        with c_left:
            fig_cons_spd = go.Figure()
            fig_cons_spd.add_trace(go.Scatter(x=sweep_df["Speed (km/h)"], y=sweep_df["Consumption (Wh/km)"], mode="lines+markers", name="Consumption", line=dict(color=BLUE, width=3), marker=dict(size=7, color=BLUE), hovertemplate="<b>%{x} km/h</b><br>%{y:.1f} Wh/km<extra></extra>"))
            fig_cons_spd.add_trace(go.Scatter(x=[cur_spd_clamped], y=[result["Consumption (Wh/km)"]], mode="markers", name="Current Speed", marker=dict(size=12, color=GOLD, line=dict(color="#FFFFFF", width=2)), hovertemplate="<b>Current: %{x} km/h</b><br>%{y:.1f} Wh/km<extra></extra>"))
            fig_cons_spd.update_layout(title="Energy Consumption vs. Speed", xaxis_title="Cruising Speed (km/h)", yaxis_title="Consumption (Wh/km)")
            show_chart(fig_cons_spd, height=360, show_legend=True)

        with c_right:
            fig_rng_spd = go.Figure()
            fig_rng_spd.add_trace(go.Scatter(x=sweep_df["Speed (km/h)"], y=sweep_df["Estimated Range (km)"], mode="lines+markers", name="Estimated Range", line=dict(color=TEAL, width=3), marker=dict(size=7, color=TEAL), hovertemplate="<b>%{x} km/h</b><br>%{y:.1f} km<extra></extra>"))
            fig_rng_spd.add_trace(go.Scatter(x=[cur_spd_clamped], y=[result["Estimated Range (km)"]], mode="markers", name="Current Speed", marker=dict(size=12, color=GOLD, line=dict(color="#FFFFFF", width=2)), hovertemplate="<b>Current: %{x} km/h</b><br>%{y:.1f} km<extra></extra>"))
            fig_rng_spd.update_layout(title="Driving Range vs. Speed", xaxis_title="Cruising Speed (km/h)", yaxis_title="Estimated Range (km)")
            show_chart(fig_rng_spd, height=360, show_legend=True)

    with tab2:
        init_soc = float(cfg["initial_soc"])
        rem_soc = float(result["Remaining SOC (%)"])
        dist_km = float(cfg["distance_km"])
        steps = 25
        dists = [dist_km * i / (steps - 1) for i in range(steps)]
        socs = [max(0.0, init_soc - (init_soc - rem_soc) * (i / (steps - 1))) for i in range(steps)]

        fig_soc = go.Figure()
        fig_soc.add_trace(go.Scatter(
            x=dists, y=socs, mode="lines+markers", name="Battery SOC (%)",
            line=dict(color=soc_color(rem_soc, target_soc), width=3), marker=dict(size=5),
            fill="tozeroy", fillcolor="rgba(13, 148, 136, 0.10)" if rem_soc >= target_soc else "rgba(220, 38, 38, 0.10)",
            hovertemplate="<b>%{x:.1f} km</b><br>SOC: %{y:.1f}%<extra></extra>",
        ))
        fig_soc.add_hline(y=10, line_dash="dash", line_color=ROSE, line_width=2, annotation_text="Minimum Safety Reserve (10%)", annotation_position="top right", annotation_font=dict(color=ROSE, size=11.5))
        fig_soc.add_hline(y=target_soc, line_dash="dot", line_color=AMBER, line_width=2, annotation_text=f"Target Arrival SOC ({target_soc:.0f}%)", annotation_position="bottom right", annotation_font=dict(color=AMBER, size=11.5))
        fig_soc.update_layout(title="Battery SOC vs. Distance", xaxis_title="Distance Traveled (km)", yaxis_title="State of Charge (%)", yaxis_range=[0, 105])
        show_chart(fig_soc, height=370, show_legend=True)

    with tab3:
        mode_rows, mode_table = [], []
        for m_name in ["Eco", "Normal", "Sport"]:
            mr = run_vehicle_calculation(vehicle, mode_name=m_name, vehicle_name=selected_vehicle)
            mode_rows.append({"Mode": m_name, "Metric": "Consumption (Wh/km)", "Value": mr["Consumption (Wh/km)"]})
            mode_rows.append({"Mode": m_name, "Metric": "Estimated Range (km)", "Value": mr["Estimated Range (km)"]})
            m_info = get_vehicle_modes(vehicle)[m_name]
            mode_table.append([
                m_name,
                f"{m_info['aux_factor']:.2f}×",
                f"{m_info['efficiency_offset']:+.2f}",
                f"{mr['Consumption (Wh/km)']:.1f}",
                f"{mr['Net Energy Used (kWh)']:.2f}",
                f"{mr['Estimated Range (km)']:.1f}",
                f"{mr['Remaining SOC (%)']:.1f}%",
            ])

        mode_df = pd.DataFrame(mode_rows)
        fig_mode = px.bar(mode_df, x="Mode", y="Value", color="Metric", barmode="group", color_discrete_map={"Consumption (Wh/km)": BLUE, "Estimated Range (km)": TEAL}, text="Value", title=f"Driving Mode Comparison — {selected_vehicle}")
        fig_mode.update_traces(texttemplate="%{text:.1f}", textposition="outside", cliponaxis=False)
        fig_mode.update_layout(xaxis_title="Driving Mode", yaxis_title="Value (Wh/km or km)", yaxis_range=[0, max(mode_df["Value"].max() * 1.24, 1.0)])
        show_chart(fig_mode, height=360, show_legend=True)
        render_html_table(["Mode", "Aux Mult.", "Eff. Offset", "Consumption (Wh/km)", "Net Energy (kWh)", "Range (km)", "Arrival SOC"], mode_table, align_right_cols={1, 2, 3, 4, 5, 6})

    with tab4:
        total_f = result["Total Tractive Force (N)"]
        denom = abs(total_f) if abs(total_f) > 1e-6 else 1.0
        col_t, col_c = st.columns([1, 1.3])
        with col_t:
            rows = [
                ["Rolling Resistance", f"{result['Rolling Resistance (N)']:.2f}", f"{result['Rolling Resistance (N)'] / denom * 100:.1f}%"],
                ["Aerodynamic Drag", f"{result['Aerodynamic Drag (N)']:.2f}", f"{result['Aerodynamic Drag (N)'] / denom * 100:.1f}%"],
                ["Gradient Resistance", f"{result['Gradient Resistance (N)']:.2f}", f"{result['Gradient Resistance (N)'] / denom * 100:.1f}%"],
                ["Total Tractive Force", f"{total_f:.2f}", "100.0%"],
            ]
            render_html_table(["Force Component", "Force (N)", "Share"], rows, align_right_cols={1, 2}, total_last=True)
        with col_c:
            resistance_df = pd.DataFrame({"Parameter": ["Rolling", "Aerodynamic", "Gradient", "Total Tractive"], "Force (N)": [result["Rolling Resistance (N)"], result["Aerodynamic Drag (N)"], result["Gradient Resistance (N)"], total_f]})
            fig = px.bar(resistance_df, x="Parameter", y="Force (N)", color="Parameter", color_discrete_map={"Rolling": BLUE, "Aerodynamic": TEAL, "Gradient": GOLD, "Total Tractive": NAVY}, text="Force (N)", title="Tractive Resistance Forces (N)")
            fig.update_traces(texttemplate="%{text:.1f} N", textposition="outside", cliponaxis=False)
            fig.update_layout(xaxis_title="", yaxis_range=[min(0, resistance_df["Force (N)"].min() * 1.25), max(resistance_df["Force (N)"].max() * 1.24, 1.0)])
            show_chart(fig, height=320, show_legend=False)

    with tab5:
        wheel_kw, bat_kw = result["Wheel Power (kW)"], result["Battery Power (kW)"]
        losses_kw = max(0.0, bat_kw - wheel_kw)
        implied_eff = (wheel_kw / bat_kw * 100.0) if bat_kw > 0 else 0.0
        col_l, col_r = st.columns([1, 1.3])
        with col_l:
            render_html_table(["Power Metric", "Value", "Unit"], [["Wheel Power", f"{wheel_kw:.2f}", "kW"], ["Battery Output Power", f"{bat_kw:.2f}", "kW"], ["Drivetrain & Inverter Loss", f"{losses_kw:.2f}", "kW"], ["Implied Efficiency", f"{implied_eff:.1f}", "%"]], align_right_cols={1})
        with col_r:
            power_df = pd.DataFrame({"Power Type": ["Wheel Power", "Drivetrain Loss", "Battery Power"], "Power (kW)": [wheel_kw, losses_kw, bat_kw]})
            fig = px.bar(power_df, x="Power Type", y="Power (kW)", color="Power Type", color_discrete_map={"Wheel Power": BLUE, "Drivetrain Loss": GOLD, "Battery Power": TEAL}, text="Power (kW)", title="Power Requirements (kW)")
            fig.update_traces(texttemplate="%{text:.2f} kW", textposition="outside", cliponaxis=False)
            fig.update_layout(xaxis_title="", yaxis_range=[0, max(power_df["Power (kW)"].max() * 1.25, 1.0)])
            show_chart(fig, height=320, show_legend=False)

    with tab6:
        trac, acc, aux, rec, net_e = result["Traction Energy (kWh)"], result["Acceleration Energy (kWh)"], result["Auxiliary Energy (kWh)"], result["Recovered Energy (kWh)"], result["Net Energy Used (kWh)"]
        col_t, col_c = st.columns([1, 1.3])
        with col_t:
            render_html_table(["Energy Component", "Energy", "Unit"], [["Traction Energy", f"{trac:.3f}", "kWh"], ["Acceleration Energy", f"{acc:.3f}", "kWh"], ["Auxiliary Energy", f"{aux:.3f}", "kWh"], ["Recovered (Regen)", f"-{rec:.3f}", "kWh"], ["Net Energy Used", f"{net_e:.3f}", "kWh"]], align_right_cols={1}, total_last=True)
        with col_c:
            energy_df = pd.DataFrame({"Energy Component": ["Traction", "Acceleration", "Auxiliary", "Recovered (Regen)", "Net Used"], "Energy (kWh)": [trac, acc, aux, -rec, net_e]})
            fig = px.bar(energy_df, x="Energy Component", y="Energy (kWh)", color="Energy Component", color_discrete_map={"Traction": BLUE, "Acceleration": TEAL, "Auxiliary": GOLD, "Recovered (Regen)": EMERALD, "Net Used": NAVY}, text="Energy (kWh)", title="Journey Energy Breakdown (kWh)")
            fig.update_traces(texttemplate="%{text:.2f} kWh", textposition="outside", cliponaxis=False)
            fig.update_layout(xaxis_title="", yaxis_range=[min(0, energy_df["Energy (kWh)"].min() * 1.35), max(energy_df["Energy (kWh)"].max() * 1.25, 1.0)])
            show_chart(fig, height=320, show_legend=False)


# =========================================================
# 11. PAGE: VEHICLE COMPARISON
# =========================================================

elif page == "Vehicle Comparison":
    render_page_header("Vehicle Comparison", "Side-by-side efficiency, driving range, force breakdown, and specification comparison.")
    names = list(vehicles.keys())
    sel_a, sel_b = st.columns(2)
    with sel_a:
        first_name = st.selectbox("Vehicle A", names, index=0, key="cmp_vehicle_a")
    with sel_b:
        second_name = st.selectbox("Vehicle B", names, index=1 if names[1] != first_name else 0, key="cmp_vehicle_b")

    first, second = vehicles[first_name], vehicles[second_name]
    r1 = run_vehicle_calculation(first, vehicle_name=first_name)
    r2 = run_vehicle_calculation(second, vehicle_name=second_name)

    tab1, tab2 = st.tabs(["Performance Comparison", "Technical Specifications"])
    with tab1:
        ch1, ch2 = st.columns(2)
        with ch1:
            comparison_df = pd.DataFrame({"Vehicle": [first_name, second_name], "Consumption (Wh/km)": [r1["Consumption (Wh/km)"], r2["Consumption (Wh/km)"]]})
            fig_cons = px.bar(comparison_df, x="Vehicle", y="Consumption (Wh/km)", color="Vehicle", color_discrete_map={first_name: BLUE, second_name: TEAL}, text="Consumption (Wh/km)", title="Energy Consumption (Wh/km) · Lower is Better")
            fig_cons.update_traces(texttemplate="%{text:.1f} Wh/km", textposition="outside", cliponaxis=False)
            fig_cons.update_layout(xaxis_title="", yaxis_range=[0, max(comparison_df["Consumption (Wh/km)"].max(), 1.0) * 1.24])
            show_chart(fig_cons, height=310, show_legend=False)
        with ch2:
            range_df = pd.DataFrame({"Vehicle": [first_name, second_name], "Estimated Range (km)": [r1["Estimated Range (km)"], r2["Estimated Range (km)"]]})
            fig_rng = px.bar(range_df, x="Vehicle", y="Estimated Range (km)", color="Vehicle", color_discrete_map={first_name: BLUE, second_name: TEAL}, text="Estimated Range (km)", title="Estimated Driving Range (km) · Higher is Better")
            fig_rng.update_traces(texttemplate="%{text:.1f} km", textposition="outside", cliponaxis=False)
            fig_rng.update_layout(xaxis_title="", yaxis_range=[0, max(range_df["Estimated Range (km)"].max(), 1.0) * 1.24])
            show_chart(fig_rng, height=310, show_legend=False)

    with tab2:
        spec_rows = [
            ("Curb Mass (kg)", first["mass_kg"], second["mass_kg"], ".0f"),
            ("Top Speed Limit (km/h)", get_vehicle_top_speed(first_name, first), get_vehicle_top_speed(second_name, second), ".0f"),
            ("Drag Coefficient (Cd)", first["drag_coefficient"], second["drag_coefficient"], ".3f"),
            ("Frontal Area (m²)", first["frontal_area_m2"], second["frontal_area_m2"], ".2f"),
            ("Usable Battery (kWh)", first["battery_usable_kwh"], second["battery_usable_kwh"], ".1f"),
            ("Benchmark Consumption (Wh/km)", first["consumption_wh_km"], second["consumption_wh_km"], ".0f"),
        ]
        render_html_table(["Parameter", first_name, second_name, "Difference (A − B)"], [[lbl, f"{v1:{fmt}}", f"{v2:{fmt}}", f"{v1-v2:+{fmt}}"] for lbl, v1, v2, fmt in spec_rows], align_right_cols={1, 2, 3})


# =========================================================
# 12. PAGE: ENGINEERING RECOMMENDATIONS
# =========================================================

elif page == "Engineering Recommendations":
    render_page_header("Engineering Recommendations", "Actionable, quantified optimizations evaluated against your target arrival SOC.")

    selected_vehicle = st.selectbox("Select Electric Vehicle", list(vehicles.keys()), key="selected_vehicle")
    vehicle = vehicles[selected_vehicle]
    result = run_vehicle_calculation(vehicle, vehicle_name=selected_vehicle)
    cfg = st.session_state.journey_config
    rem_soc = result["Remaining SOC (%)"]
    target_soc = float(cfg.get("target_soc", 20))
    bat_cap = vehicle["battery_usable_kwh"]

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card("Energy Consumption", f"{result['Consumption (Wh/km)']:.1f}", "Wh/km", f"Mode: {st.session_state.driving_mode}")
    with k2:
        render_kpi_card("Remaining SOC", f"{rem_soc:.1f}", "%", soc_badge(rem_soc, target_soc), progress_pct=rem_soc, progress_color=soc_color(rem_soc, target_soc))
    with k3:
        render_kpi_card("Target Arrival SOC", f"{target_soc:.0f}", "%", f"Trip distance: {cfg['distance_km']:.0f} km")

    if rem_soc < target_soc:
        shortfall_pct = target_soc - rem_soc
        shortfall_kwh = shortfall_pct / 100.0 * bat_cap
        status_cls, status_title, status_msg = (
            "ev-status-red",
            f"Target Arrival SOC Not Met ({rem_soc:.1f}% vs {target_soc:.0f}% Goal)",
            f"With {selected_vehicle} in {st.session_state.driving_mode} mode at {cfg['speed_kmh']} km/h over {cfg['distance_km']:.0f} km, "
            f"you arrive {shortfall_pct:.1f}% ({shortfall_kwh:.1f} kWh) below your {target_soc:.0f}% target. "
            "Reduce speed, switch to Eco mode, or plan a charging stop.",
        )
    elif rem_soc < target_soc + 10:
        status_cls, status_title, status_msg = (
            "ev-status-amber",
            f"Target Met With Tight Buffer ({rem_soc:.1f}% vs {target_soc:.0f}% Goal)",
            f"You meet your {target_soc:.0f}% target SOC, but with less than 10% extra buffer. Headwinds or heavy HVAC usage could drop you below your goal.",
        )
    else:
        status_cls, status_title, status_msg = (
            "ev-status-green",
            f"Target Arrival SOC Comfortably Met ({rem_soc:.1f}% vs {target_soc:.0f}% Goal)",
            f"Projected arrival SOC is {rem_soc:.1f}% ({bat_cap * rem_soc / 100.0:.1f} kWh remaining), beating your {target_soc:.0f}% target by +{rem_soc - target_soc:.1f}%.",
        )

    st.markdown(f'<div class="ev-status-banner {status_cls}"><div><div class="ev-status-title">{status_title}</div><div class="ev-status-text">{status_msg}</div></div></div>', unsafe_allow_html=True)

    section_title("Quantified What-If Recommendations")
    recommendations = []

    if st.session_state.driving_mode != "Eco":
        eco_res = run_vehicle_calculation(vehicle, mode_name="Eco", vehicle_name=selected_vehicle)
        eco_saved = result["Net Energy Used (kWh)"] - eco_res["Net Energy Used (kWh)"]
        recommendations.append(("Switch to Eco Mode", f"Saves {eco_saved:.2f} kWh", "ev-badge-green", f"Switching from {st.session_state.driving_mode} to Eco mode lifts arrival SOC from {rem_soc:.1f}% to {eco_res['Remaining SOC (%)']:.1f}% and saves {eco_saved:.2f} kWh."))

    if cfg["speed_kmh"] > 80:
        eco_speed = max(70, cfg["speed_kmh"] - 20)
        sr_eco = run_vehicle_calculation(vehicle, overrides={"speed_kmh": eco_speed}, vehicle_name=selected_vehicle)
        kwh_saved = result["Net Energy Used (kWh)"] - sr_eco["Net Energy Used (kWh)"]
        recommendations.append((f"Reduce Speed to {eco_speed} km/h", f"Saves {kwh_saved:.2f} kWh", "ev-badge-blue", f"Dropping speed from {cfg['speed_kmh']} to {eco_speed} km/h lowers consumption to {sr_eco['Consumption (Wh/km)']:.1f} Wh/km and improves arrival SOC to {sr_eco['Remaining SOC (%)']:.1f}%."))

    if cfg["auxiliary_power_w"] > 700:
        aux_eco = run_vehicle_calculation(vehicle, overrides={"auxiliary_power_w": 700}, vehicle_name=selected_vehicle)
        aux_saved = result["Net Energy Used (kWh)"] - aux_eco["Net Energy Used (kWh)"]
        recommendations.append(("Optimize HVAC & Auxiliary Load", f"Saves {aux_saved:.2f} kWh", "ev-badge-blue", f"Lowering auxiliary draw from {cfg['auxiliary_power_w']} W to 700 W saves {aux_saved:.2f} kWh. Pre-condition while plugged in."))

    fleet_eval = [(name, run_vehicle_calculation(v, vehicle_name=name)) for name, v in vehicles.items()]
    best_name, best_res = min(fleet_eval, key=lambda x: x[1]["Consumption (Wh/km)"])
    if best_name != selected_vehicle:
        recommendations.append(("Most Efficient EV for This Trip", "Fleet Leader", "ev-badge-green", f"{best_name} achieves {best_res['Consumption (Wh/km)']:.1f} Wh/km and arrives with {best_res['Remaining SOC (%)']:.1f}% SOC."))
    else:
        recommendations.append(("Optimal Vehicle Selected", "Fleet Leader", "ev-badge-green", f"{selected_vehicle} is already the most efficient EV for your current journey settings."))

    for i in range(0, len(recommendations), 2):
        cols = st.columns(2)
        for j in range(2):
            if i + j < len(recommendations):
                title, badge_txt, badge_cls, body = recommendations[i + j]
                with cols[j]:
                    st.markdown(f'<div class="ev-rec-card"><div class="ev-rec-top"><span class="ev-rec-title">{html.escape(title)}</span><span class="ev-badge {badge_cls}">{html.escape(badge_txt)}</span></div><div class="ev-rec-body">{html.escape(body)}</div></div>', unsafe_allow_html=True)


# =========================================================
# 13. PAGE: REFERENCES & SOURCES
# =========================================================

elif page == "References & Sources":
    render_page_header("References & Sources", "External vehicle specification sources, EV databases, and model constants.")
    tab1, tab2 = st.tabs(["Vehicle Sources & Links", "Model Constants & Notes"])

    with tab1:
        section_title("Primary Vehicle Specification References")
        sources = [
            ("BYD Atto 3 — Wikipedia", "General vehicle specifications, battery architecture, dimensions, and drivetrain overview.", "https://en.wikipedia.org/wiki/BYD_Atto_3"),
            ("Tesla Model 3 — Wikipedia", "Aerodynamic drag coefficient, curb weight, battery variants, and historical specs.", "https://en.wikipedia.org/wiki/Tesla_Model_3"),
            ("Tesla Model 3 RWD — EV Database", "Real-world energy consumption, usable battery capacity, range estimates, and charging data.", "https://ev-database.org/car/3403/Tesla-Model-3-RWD"),
            ("BYD Atto 3 Evo AWD Excellence — EV Database", "Usable battery capacity, efficiency ratings, motorway range, and detailed technical specifications.", "http://ev-database.org/uk/car/3475/BYD-ATTO-3-Evo-AWD-Excellence"),
        ]
        for i in range(0, len(sources), 2):
            c_left, c_right = st.columns(2)
            for j, col in enumerate((c_left, c_right)):
                if i + j < len(sources):
                    s_title, s_desc, s_url = sources[i + j]
                    with col:
                        st.markdown(f'<div class="ev-ref-card"><div class="ev-ref-title">{html.escape(s_title)}</div><div class="ev-ref-desc">{html.escape(s_desc)}</div><a class="ev-ref-link" href="{html.escape(s_url)}" target="_blank" rel="noopener noreferrer">&#x1F517; {html.escape(s_url)}</a></div>', unsafe_allow_html=True)

    with tab2:
        render_html_table(
            ["Model Constant", "Value", "Notes"],
            [
                ["Air Density (ρ)", "1.225 kg/m³", "Standard sea-level atmospheric assumption"],
                ["Gravitational Acceleration (g)", "9.81 m/s²", "Standard Earth surface gravity"],
                ["Default Passenger Mass", "75 kg/person", "Configurable on Journey Configuration page"],
                ["Minimum Battery Reserve", "10%", "Safety buffer threshold for arrival SOC alerts"],
            ],
        )


# =========================================================
# 14. FOOTER
# =========================================================

render_footer()