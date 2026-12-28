# =========================================================
# 8. PAGE: VEHICLE CONFIGURATION
# =========================================================

elif page == "Vehicle Configuration":
    render_page_header("Vehicle Configuration", "Inspect physical, aerodynamic, battery, top speed, and drivetrain parameters for each EV.")
    st.session_state.saved_vehicle = st.selectbox("Select Electric Vehicle", v_list, index=v_list.index(st.session_state.saved_vehicle))
    selected_vehicle = st.session_state.saved_vehicle
    vehicle = vehicles[selected_vehicle]
    top_spd = get_vehicle_top_speed(selected_vehicle, vehicle)

    img_path = get_vehicle_image(selected_vehicle)
    if img_path:
        with st.container(border=True):
            _, mid, _ = st.columns([1, 2, 1])
            with mid:
                st.image(img_path, caption=selected_vehicle, use_container_width=True)

    c1, c2, c3, c4 = st.columns(4)
    with c1: render_kpi_card("Curb Mass", f"{vehicle['mass_kg']:,}", "kg", "Unladen vehicle weight")
    with c2: render_kpi_card("Usable Battery", f"{vehicle['battery_usable_kwh']:.1f}", "kWh", "Net pack capacity")
    with c3: render_kpi_card("Drag Coefficient", f"{vehicle['drag_coefficient']:.3f}", "Cd", f"Frontal area {vehicle['frontal_area_m2']} m²")
    with c4: render_kpi_card("Top Speed Limit", f"{top_spd}", "km/h", "Configured speed cap")

    left, right = st.columns([1.25, 1])
    with left:
        section_title("Full Technical Specifications")
        rows = [
            ["Curb Mass", f"{vehicle['mass_kg']:,}", "kg"],
            ["Drag Coefficient (Cd)", f"{vehicle['drag_coefficient']:.3f}", "—"],
            ["Frontal Area (A)", f"{vehicle['frontal_area_m2']:.2f}", "m²"],
            ["Rolling Resistance (Crr)", f"{vehicle['rolling_resistance']:.4f}", "—"],
            ["Usable Battery Capacity", f"{vehicle['battery_usable_kwh']:.1f}", "kWh"],
            ["Top Speed Limit", f"{top_spd}", "km/h"],
            ["Benchmark Consumption", f"{vehicle['consumption_wh_km']}", "Wh/km"],
        ]
        render_html_table(["Engineering Parameter", "Value", "Unit"], rows, align_right_cols={1})
    with right:
        section_title("Benchmark Efficiency vs Fleet")
        fleet_df = pd.DataFrame([{"Vehicle": name, "Benchmark (Wh/km)": v["consumption_wh_km"], "Highlight": "Selected" if name == selected_vehicle else "Other"} for name, v in vehicles.items()])
        fig_fleet = px.bar(fleet_df, x="Vehicle", y="Benchmark (Wh/km)", color="Highlight", color_discrete_map={"Selected": BLUE, "Other": "#94A3B8"}, text="Benchmark (Wh/km)", title="Rated Consumption Benchmark (Lower is Better)")
        fig_fleet.update_traces(texttemplate="%{text:.0f} Wh/km", textposition="outside", cliponaxis=False)
        fig_fleet.update_layout(xaxis_title="", yaxis_range=[0, fleet_df["Benchmark (Wh/km)"].max() * 1.25])
        show_chart(fig_fleet, height=360, show_legend=False)


# =========================================================
# 9. PAGE: JOURNEY CONFIGURATION (100% PERSISTENT)
# =========================================================

elif page == "Journey Configuration":
    render_page_header(
        "Journey Configuration",
        "Select vehicle, driving mode, target arrival SOC, and route parameters in one complete view.",
    )

    v_col, m_col = st.columns([1.4, 1.6])
