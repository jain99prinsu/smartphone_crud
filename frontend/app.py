import os
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))
API_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

# Each group contains (database column, input type).
FIELD_GROUPS = {
    "Basic information": [
        ("brand_name", "text"), ("model", "text"), ("price", "int"), ("rating", "decimal"),
        ("os", "text"), ("has_5g", "bool"), ("has_nfc", "bool"), ("has_ir_blaster", "bool"),
    ],
    "Processor and memory": [
        ("processor_brand", "text"), ("num_cores", "decimal"), ("processor_speed", "decimal"),
        ("ram_capacity", "decimal"), ("internal_memory", "decimal"),
        ("extended_memory_available", "int"), ("extended_upto", "decimal"),
    ],
    "Battery and display": [
        ("battery_capacity", "decimal"), ("fast_charging_available", "int"),
        ("fast_charging", "decimal"), ("screen_size", "decimal"), ("refresh_rate", "int"),
        ("resolution_width", "int"), ("resolution_height", "int"),
    ],
    "Cameras": [
        ("num_rear_cameras", "int"), ("num_front_cameras", "decimal"),
        ("primary_camera_rear", "decimal"), ("primary_camera_front", "decimal"),
    ],
}


def api_request(method, path, **kwargs):
    """Send an HTTP request and show a useful message if it fails."""
    try:
        response = requests.request(method, API_URL + path, timeout=15, **kwargs)
    except requests.exceptions.RequestException:
        st.error("Cannot reach the API. Check that FastAPI is running and the API URL is correct.")
        return False, None
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        st.error(f"API returned {response.status_code}: {detail}")
        return False, None
    if response.status_code == 204:
        return True, None
    return True, response.json()


def phone_form(title, initial, key_prefix):
    """Render all editable fields. Blank inputs are sent as null."""
    st.caption("Blank fields are saved as NULL. Numeric values use the units in your database.")
    values = {}
    with st.form(key_prefix):
        for group, fields in FIELD_GROUPS.items():
            with st.expander(group, expanded=(group == "Basic information")):
                for name, kind in fields:
                    value = initial.get(name)
                    label = name.replace("_", " ").title()
                    if kind == "bool":
                        options = [None, True, False]
                        index = options.index(value) if value in options else 0
                        values[name] = st.selectbox(label, options, index=index,
                            format_func=lambda item: "Unknown" if item is None else ("Yes" if item else "No"),
                            key=f"{key_prefix}_{name}")
                    else:
                        values[name] = st.text_input(label, value="" if value is None else str(value),
                            key=f"{key_prefix}_{name}")
        submitted = st.form_submit_button(title)
    if not submitted:
        return None
    payload = {}
    try:
        for fields in FIELD_GROUPS.values():
            for name, kind in fields:
                value = values[name]
                if kind == "bool":
                    payload[name] = value
                elif value == "":
                    # Preserve an existing empty text string during an edit.
                    payload[name] = "" if kind == "text" and initial.get(name) == "" else None
                elif kind == "int":
                    payload[name] = int(value)
                elif kind == "decimal":
                    if not Decimal(value).is_finite():
                        raise ValueError(name)
                    # Send decimal numbers as strings to preserve their precision.
                    payload[name] = value
                else:
                    payload[name] = value
    except (ValueError, InvalidOperation):
        st.error(f"Enter a valid number for {name.replace('_', ' ')}.")
        return None
    return payload


st.set_page_config(page_title="Smartphone CRUD", layout="wide")
st.title("Smartphone Management")
page = st.sidebar.radio("Choose an operation", ["View", "Add", "Update", "Delete"])
st.sidebar.caption(f"API address: {API_URL}")

if page == "View":
    st.header("View smartphones")
    mode = st.radio("View by", ["List", "ID"], horizontal=True)
    if mode == "List":
        limit = st.number_input("Rows per page", min_value=1, max_value=200, value=50, step=1)
        offset = st.number_input("Rows to skip", min_value=0, value=0, step=1)
        if st.button("Load list"):
            ok, phones = api_request("GET", "/smartphones", params={"limit": limit, "offset": offset})
            if ok:
                if phones:
                    st.dataframe(phones, use_container_width=True)
                else:
                    st.info("No records on this page.")
    else:
        phone_id = st.number_input("Smartphone ID", min_value=1, value=1, step=1)
        if st.button("Find smartphone"):
            ok, phone = api_request("GET", f"/smartphones/{phone_id}")
            if ok:
                st.json(phone)

elif page == "Add":
    st.header("Add a smartphone")
    payload = phone_form("Save new smartphone", {}, "add")
    if payload is not None:
        ok, phone = api_request("POST", "/smartphones", json=payload)
        if ok:
            st.success(f"Created smartphone ID {phone['id']}.")
            st.json(phone)

elif page == "Update":
    st.header("Update a smartphone")
    if "updated_message" in st.session_state:
        st.success(st.session_state.pop("updated_message"))
    phone_id = st.number_input("Smartphone ID", min_value=1, value=1, step=1)
    if st.button("Load for editing"):
        st.session_state.pop("editing_phone", None)
        ok, phone = api_request("GET", f"/smartphones/{phone_id}")
        if ok:
            st.session_state["editing_phone"] = phone
            st.session_state["edit_version"] = st.session_state.get("edit_version", 0) + 1
    phone = st.session_state.get("editing_phone")
    if phone:
        st.info(f"Editing ID {phone['id']}. Saving replaces all editable fields.")
        payload = phone_form("Save changes", phone, f"edit_{st.session_state['edit_version']}")
        if payload is not None:
            ok, updated = api_request("PUT", f"/smartphones/{phone['id']}", json=payload)
            if ok:
                st.session_state["editing_phone"] = updated
                st.session_state["edit_version"] += 1
                st.session_state["updated_message"] = f"Updated smartphone ID {updated['id']}."
                st.rerun()

elif page == "Delete":
    st.header("Delete a smartphone")
    phone_id = st.number_input("Smartphone ID", min_value=1, value=1, step=1)
    if st.button("Preview record"):
        st.session_state.pop("deleting_phone", None)
        ok, phone = api_request("GET", f"/smartphones/{phone_id}")
        if ok:
            st.session_state["deleting_phone"] = phone
            st.session_state["delete_version"] = st.session_state.get("delete_version", 0) + 1
    phone = st.session_state.get("deleting_phone")
    if phone:
        st.json(phone)
        confirmed = st.checkbox(f"Confirm deletion of ID {phone['id']}", key=f"confirm_{st.session_state['delete_version']}")
        if st.button("Delete this record", disabled=not confirmed):
            ok, _ = api_request("DELETE", f"/smartphones/{phone['id']}")
            if ok:
                st.session_state.pop("deleting_phone", None)
                st.success("Record deleted.")
