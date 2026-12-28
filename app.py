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
