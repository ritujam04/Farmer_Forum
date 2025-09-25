import streamlit as st
import numpy as np
import requests
from supabase import create_client, Client

# ---------- CONFIG ----------
SUPABASE_URL = "https://wxlhbigzassvjribednu.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Ind4bGhiaWd6YXNzdmpyaWJlZG51Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTg2OTcwMzMsImV4cCI6MjA3NDI3MzAzM30.qRuPSTbAZDoWf5Xi9S_Gfj4sDgU_rKGsntfC5ZP42Bc"
LOCATIONIQ_KEY = "pk.f4fe45d86d54ab31f7c6b69f04637b84"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------- UTILITIES ----------
def compute_centroid(points):
    points = np.array(points)
    if not np.all(points[0] == points[-1]):
        points = np.vstack((points, points[0]))
    x = points[:, 0]; y = points[:, 1]
    A = 0.5 * np.sum(x[:-1] * y[1:] - x[1:] * y[:-1])
    if A == 0:
        raise ValueError("Polygon has zero area")
    cx = (1 / (6 * A)) * np.sum((x[:-1] + x[1:]) * (x[:-1] * y[1:] - x[1:] * y[:-1]))
    cy = (1 / (6 * A)) * np.sum((y[:-1] + y[1:]) * (x[:-1] * y[1:] - x[1:] * y[:-1]))
    return cx, cy  # lon, lat

def safe_nav(page_name):
    """Set session page and attempt to refresh view safely."""
    st.session_state["page"] = page_name
    # try to rerun (some streamlit versions support)
    try:
        st.experimental_rerun()
    except Exception:
        # fallback - stop execution so Streamlit will render updated session state
        st.stop()

# ---------- PAGE CONFIG & THEME/CSS ----------
st.set_page_config(page_title="FarmMatrix - Krishi Samvad", layout="wide")

wa_css = """
<style>
/* Force full width main content and remove big default padding */
[data-testid="stAppViewContainer"] {
  padding: 8px 14px !important;
}
.block-container {
  max-width: 100% !important;
  padding: 8px 12px !important;
}

/* Topbar */
.wa-topbar {
  background: #075E54;
  color: #fff;
  padding: 10px 16px;
  border-radius: 8px;
  display:flex;
  gap:12px;
  align-items:center;
  margin-bottom:12px;
}
.wa-topbar .logo {
  width:44px;height:44px;border-radius:50%;background:#25D366;display:flex;align-items:center;justify-content:center;font-weight:800;color:white;
}
.wa-topbar .title { font-size:18px; font-weight:700; }
.wa-topbar .subtitle { font-size:12px; opacity:0.9; }

/* Sidebar card */
.wa-sidebar {
  background: #f8f9fa;
  border-radius:8px;
  padding:12px;
  height: calc(100vh - 170px);
  overflow:auto;
  box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}

/* Chat area */
.wa-chat {
  background: linear-gradient(0deg, rgba(255,255,255,0.9), rgba(255,255,255,0.9));
  border-radius:8px;
  padding:14px;
  height: calc(100vh - 170px);
  overflow:auto;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}

/* Group card */
.wa-group { background: #fff; padding:10px; border-radius:8px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center; }
.wa-group small { color:#6c757d; }

/* Messages */
.wa-message { display:flex; gap:10px; margin-bottom:12px; align-items:flex-end; }
.avatar { width:36px;height:36px;border-radius:50%;background:#dfe6e4;display:flex;align-items:center;justify-content:center;font-weight:700;color:#075E54; }
.wa-bubble { max-width:82%; padding:10px 12px; border-radius:14px; font-size:14px; }
.wa-bubble.incoming { background:#ffffff; border-top-left-radius:4px; }
.wa-bubble.outgoing { background:#dcf8c6; margin-left:auto; border-top-right-radius:4px; }
.wa-meta { font-size:11px;color:#6c757d;margin-top:4px; }

/* Small badges */
.wa-badge { display:inline-block; background:#e9f6f3; color:#075E54; padding:6px 8px; border-radius:12px; font-weight:600; font-size:13px; }

/* Buttons style */
.stButton>button { background-color:#128C7E; color:white; border-radius:6px; padding:6px 10px; border:none; }
.stSelectbox>div>div>div>div { background: #ffffff; border-radius:6px; }
.stTextArea>div>textarea { min-height:72px; }

/* Responsive tweak: make left sidebar smaller visual weight */
.left-compact { max-width: 320px; }

/* Reduce form control sizes on the redirected pages */
.small-input .stNumberInput, .small-input input, .small-input .stTextArea textarea { font-size:13px; padding:6px; }
</style>
"""
st.markdown(wa_css, unsafe_allow_html=True)

# ---------- TOPBAR ----------
st.markdown(
    """
    <div class="wa-topbar">
      <div class="logo">F</div>
      <div>
        <div class="title">FarmMatrix</div>
        <div class="subtitle">Krishi Samvad — Community Chat</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------- SESSION DEFAULTS & NAV ----------
if "page" not in st.session_state:
    st.session_state["page"] = "home"
if "user_id" not in st.session_state:
    st.session_state["user_id"] = None
if "coords" not in st.session_state:
    st.session_state["coords"] = None
if "location" not in st.session_state:
    st.session_state["location"] = None
if "selected_group_id" not in st.session_state:
    st.session_state["selected_group_id"] = None

# ---------- PAGE: HOME ----------
if st.session_state["page"] == "home":
    st.markdown("### Enter your user ID and field coordinates")
    with st.form("home_form"):
        user_id_input = st.number_input("User ID", min_value=1, value=1, key="home_user_id_small")
        coords_input = st.text_area(
            "Polygon coordinates (lon lat, ...)",
            "74.581488 20.867980,74.582397 20.867810,74.582354 20.867252,74.581376 20.867414,74.581488 20.867980",
            key="home_coords"
        )
        submitted = st.form_submit_button("Submit and Continue")
    if submitted:
        try:
            pairs = [p.strip().split() for p in coords_input.split(",") if p.strip()]
            points = [(float(lon), float(lat)) for lon, lat in pairs]

            lon, lat = compute_centroid(points)
            st.success(f"Centroid computed: Longitude {lon:.6f}, Latitude {lat:.6f}")

            polygon_wkt = f"POLYGON(({', '.join([f'{p[0]} {p[1]}' for p in points])}))"
            supabase.table("fields").insert({
                "user_id": user_id_input,
                "polygon_coordinates": polygon_wkt
            }).execute()

            # reverse geocode
            api_url = "https://us1.locationiq.com/v1/reverse"
            params = {"key": LOCATIONIQ_KEY, "lat": lat, "lon": lon, "format": "json", "addressdetails": 1}
            response = requests.get(api_url, params=params, timeout=10)
            data = response.json()

            if "address" in data:
                village = data["address"].get("village", "Unknown")
                taluka = data["address"].get("county", "Unknown")
                district = data["address"].get("state_district", "Unknown")
                st.info(f"Village: {village}, Taluka: {taluka}, District: {district}")

                supabase.table("user_locations").upsert({
                    "user_id": user_id_input,
                    "village": village,
                    "taluka": taluka,
                    "district": district
                }).execute()

                # persist
                st.session_state["user_id"] = user_id_input
                st.session_state["coords"] = coords_input
                st.session_state["location"] = {"village": village, "taluka": taluka, "district": district}

                safe_nav("groups")
            else:
                st.error("Reverse geocode returned unexpected result.")
        except Exception as e:
            st.error(f"Error: {e}")

# ---------- PAGE: GROUPS ----------
elif st.session_state["page"] == "groups":
    # guard
    if not st.session_state.get("location") or not st.session_state.get("user_id"):
        st.warning("No submitted location or user ID found. Please submit on the home page first.")
        if st.button("Go to Home", key="groups_go_home"):
            safe_nav("home")
    else:
        # left narrow, right wide
        left_col, right_col = st.columns([2.6, 9.4])

        with left_col:
            st.markdown('<div class="wa-sidebar left-compact">', unsafe_allow_html=True)
            # small ID badge
            st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;"><div class="wa-badge">ID: {st.session_state["user_id"]}</div><div style="font-size:12px;color:#6c757d">Logged in</div></div>', unsafe_allow_html=True)

            st.markdown("<div style='font-weight:700;margin-bottom:8px'>Available Groups</div>", unsafe_allow_html=True)

            location = st.session_state["location"]
            group_types = []
            if location.get("village") and location["village"] != "Unknown":
                group_types.append(("village", location["village"]))
            if location.get("taluka") and location["taluka"] != "Unknown":
                group_types.append(("taluka", location["taluka"]))
            if location.get("district") and location["district"] != "Unknown":
                group_types.append(("district", location["district"]))

            # Render each group
            for g_type, g_name in group_types:
                # ensure group exists
                group_q = supabase.table("groups").select("group_id").eq("group_type", g_type).eq("group_name", g_name).execute()
                if group_q.data:
                    group_id = group_q.data[0]["group_id"]
                else:
                    group_insert = supabase.table("groups").insert({"group_type": g_type, "group_name": g_name}).execute()
                    # safe read
                    group_id = group_insert.data[0]["group_id"] if getattr(group_insert, "data", None) else None

                # membership check
                member_q = supabase.table("group_members").select("user_id").eq("group_id", group_id).eq("user_id", st.session_state["user_id"]).execute()
                is_member = bool(member_q.data)

                st.markdown(f'<div class="wa-group"><div><strong>{g_type.capitalize()} Group</strong><br/><small>{g_name}</small></div><div style="display:flex;gap:6px;align-items:center;">', unsafe_allow_html=True)
                if is_member:
                    if st.button(f"Open Chat", key=f"open_{group_id}"):
                        st.session_state["selected_group_id"] = group_id
                        safe_nav("chat")
                    if st.button(f"Leave", key=f"leave_{group_id}"):
                        supabase.table("group_members").delete().eq("group_id", group_id).eq("user_id", st.session_state["user_id"]).execute()
                        st.session_state["selected_group_id"] = None
                        st.success("Left group.")
                        # stay on groups view (requirements said redirect to all groups after leaving)
                        safe_nav("groups")
                else:
                    if st.button("Join", key=f"join_{group_id}"):
                        supabase.table("group_members").insert({"group_id": group_id, "user_id": st.session_state["user_id"]}).execute()
                        st.session_state["selected_group_id"] = group_id
                        st.success("Joined successfully.")
                        safe_nav("chat")
                st.markdown("</div></div>", unsafe_allow_html=True)

            # Joined groups quick access
            st.markdown("<hr/>", unsafe_allow_html=True)
            st.markdown("**Joined Groups**")
            joined_q = supabase.table("group_members").select("group_id").eq("user_id", st.session_state["user_id"]).execute()
            joined_ids = [r["group_id"] for r in (joined_q.data or [])]
            if joined_ids:
                groups_q = supabase.table("groups").select("*").in_("group_id", joined_ids).execute()
                joined_map = {g["group_id"]: f"{g['group_type'].capitalize()}: {g['group_name']}" for g in (groups_q.data or [])}
                selected = st.selectbox("Open joined group", options=list(joined_map.keys()), format_func=lambda x: joined_map[x], key="joined_select")
                if st.button("Open Selected", key="open_selected_group"):
                    st.session_state["selected_group_id"] = selected
                    safe_nav("chat")
            else:
                st.write("You haven't joined any groups yet.")

            st.markdown("</div>", unsafe_allow_html=True)

        with right_col:
            st.markdown('<div class="wa-chat">', unsafe_allow_html=True)
            st.markdown("<div style='font-weight:700;margin-bottom:8px'>Groups — Overview</div>", unsafe_allow_html=True)
            st.markdown("<div class='wa-muted'>Click <strong>Join</strong> on any available group to open its chat. Use the Joined Groups selector to quickly open a chat.</div><br/>", unsafe_allow_html=True)
            # show simple location info
            loc = st.session_state["location"]
            st.markdown(f"**Location:** {loc.get('village','Unknown')}, {loc.get('taluka','Unknown')}, {loc.get('district','Unknown')}")
            st.markdown('</div>', unsafe_allow_html=True)

# ---------- PAGE: CHAT ----------
elif st.session_state["page"] == "chat":
    selected = st.session_state.get("selected_group_id")
    if not selected:
        st.warning("No group selected. Redirecting to groups.")
        if st.button("Go to groups", key="chat_go_groups"):
            safe_nav("groups")
    else:
        left_col, right_col = st.columns([2.6, 9.4])
        with left_col:
            st.markdown('<div class="wa-sidebar left-compact">', unsafe_allow_html=True)
            st.markdown(f'<div class="wa-badge">ID: {st.session_state["user_id"]}</div><br/>', unsafe_allow_html=True)

            group_q = supabase.table("groups").select("*").eq("group_id", selected).execute()
            if group_q.data:
                g = group_q.data[0]
                st.markdown(f"**{g['group_type'].capitalize()} Group**")
                st.markdown(f"<small>{g['group_name']}</small>", unsafe_allow_html=True)
            else:
                st.markdown("Group not found.", unsafe_allow_html=True)

            if st.button("Back to all groups", key="chat_back_groups"):
                safe_nav("groups")

            if st.button("Leave group and go to groups", key=f"chat_leave_{selected}"):
                supabase.table("group_members").delete().eq("group_id", selected).eq("user_id", st.session_state["user_id"]).execute()
                st.session_state["selected_group_id"] = None
                st.success("Left the group.")
                safe_nav("groups")

            st.markdown("</div>", unsafe_allow_html=True)

        with right_col:
            st.markdown('<div class="wa-chat">', unsafe_allow_html=True)
            st.markdown("<div style='font-weight:700;margin-bottom:8px'>Krishi Samvad</div>", unsafe_allow_html=True)

            # Fetch messages
            messages = supabase.table("messages").select("*, users(name)").eq("group_id", selected).order("timestamp", desc=False).execute()
            msgs = messages.data or []

            # Render messages
            for msg in msgs:
                try:
                    sid = msg.get("user_id")
                    name = msg.get("users", {}).get("name", "User")
                    text = msg.get("message_text", "")
                    ts = msg.get("timestamp", "")
                    ts_display = ts[:19] if ts else ""
                    initials = "".join([part[0].upper() for part in (name.split() or ["U"])][:2])

                    if sid == st.session_state["user_id"]:
                        st.markdown(f"""
                        <div style="display:flex;flex-direction:column;align-items:flex-end;margin-bottom:10px;">
                          <div class="wa-bubble outgoing"><div style="font-weight:600;margin-bottom:4px;">{text}</div><div class="wa-meta">{name} {('• ' + ts_display) if ts_display else ''}</div></div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div class="wa-message">
                          <div class="avatar">{initials}</div>
                          <div>
                            <div class="wa-bubble incoming">{text}</div>
                            <div class="wa-meta">{name} {('• ' + ts_display) if ts_display else ''}</div>
                          </div>
                        </div>
                        """, unsafe_allow_html=True)
                except Exception:
                    st.write(f"{msg.get('users', {}).get('name','User')}: {msg.get('message_text','')}")

            # Chat input
            chat_input = st.chat_input("Write a message", key="chat_input_field")
            if chat_input:
                supabase.table("messages").insert({
                    "group_id": selected,
                    "user_id": st.session_state["user_id"],
                    "message_text": chat_input
                }).execute()
                # refresh chat safely
                safe_nav("chat")

            # View members
            if st.button("View group members", key="chat_view_members"):
                members = supabase.table("group_members").select("*, users(name, phone)").eq("group_id", selected).execute()
                if members.data:
                    with st.expander("Group Members"):
                        for m in members.data:
                            st.write(f"- {m['users']['name']} ({m['users'].get('phone','-')})")
                else:
                    st.write("No other members yet.")

            st.markdown('</div>', unsafe_allow_html=True)

# ---------- END ----------
