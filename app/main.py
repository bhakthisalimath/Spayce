from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from app.theme import apply_dark_theme
from app.ui import (
    render_alerts,
    render_hero,
    render_kpis,
    render_operator_actions,
    render_recommendations,
    render_trend_charts,
    render_video_header,
    render_zone_predictions,
    render_zone_table,
)
from core.config import VIDEO_EXTENSIONS
from core.export import build_session_pdf
from core.utils import save_uploaded_file
from core.video_processor import init_live_state, live_state_snapshot, process_live_frame, process_video_file
from core.zones import build_zones_from_normalized, default_zone_templates

try:
    from core.recommendations import build_operator_actions
except ImportError:
    build_operator_actions = None


def _sample_video_options() -> list[Path]:
    sample_dir = ROOT_DIR / "data" / "sample_videos"
    if not sample_dir.exists():
        return []
    paths: list[Path] = []
    for ext in VIDEO_EXTENSIONS:
        paths.extend(sample_dir.glob(f"*.{ext}"))
    return sorted(paths)


def _sidebar_controls() -> dict[str, Any]:
    st.sidebar.markdown("### Controls")
    max_capacity = st.sidebar.slider("Zone capacity limit", min_value=3, max_value=100, value=10, step=1)
    whole_frame_zone = st.sidebar.toggle("Whole frame as single zone", value=True)
    enable_zones = st.sidebar.toggle("Show zones", value=True)
    show_heatmap = st.sidebar.toggle("Heatmap overlay", value=True)
    show_boxes = st.sidebar.toggle("Detail mode", value=False)
    show_trends = st.sidebar.toggle("Trend charts", value=True)

    with st.sidebar.expander("Advanced", expanded=False):
        confidence = st.slider("Detection confidence", min_value=0.01, max_value=0.99, value=0.35, step=0.05)
        sample_stride = st.slider("Frame stride", min_value=1, max_value=15, value=5, step=1)
        enable_multi_camera = st.toggle("Multi-camera mock", value=False)
        live_speed = st.select_slider("Playback speed", options=["1x", "2x", "4x"], value="1x")

    return {
        "show_heatmap": show_heatmap,
        "enable_zones": enable_zones,
        "show_trends": show_trends,
        "enable_multi_camera": enable_multi_camera,
        "confidence": confidence,
        "max_capacity": max_capacity,
        "show_boxes": show_boxes,
        "sample_stride": sample_stride,
        "live_speed": live_speed,
        "whole_frame_zone": whole_frame_zone,
    }


def _zone_editor_from_frame(video_key: str, frame_bgr, initial_zones: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    state_key = f"zone_editor_{video_key}"
    if state_key not in st.session_state:
        st.session_state[state_key] = [dict(z) for z in (initial_zones or default_zone_templates())]
    zones = st.session_state[state_key]

    st.subheader("Zone Editor (Paused Live Stream)")
    for idx, zone in enumerate(zones):
        with st.expander(f"{zone['type'].upper()} - {zone['name']}", expanded=(idx == 0)):
            new_name = st.text_input("Zone label", value=zone["name"], key=f"{video_key}_{idx}_name")
            zone_type = st.selectbox(
                "Zone type",
                options=["exit", "entry", "bottleneck"],
                index=["exit", "entry", "bottleneck"].index(zone["type"]),
                key=f"{video_key}_{idx}_type",
            )
            x1, y1, x2, y2 = zone["rect"]
            x_range = st.slider("X range (normalized)", 0.0, 1.0, (float(x1), float(x2)), 0.01, key=f"{video_key}_{idx}_x")
            y_range = st.slider("Y range (normalized)", 0.0, 1.0, (float(y1), float(y2)), 0.01, key=f"{video_key}_{idx}_y")
            zones[idx] = {
                "name": new_name.strip() or zone["name"],
                "type": zone_type,
                "rect": (min(x_range), min(y_range), max(x_range), max(y_range)),
            }

    st.session_state[state_key] = zones
    h, w = frame_bgr.shape[:2]
    preview = frame_bgr.copy()
    for zone in zones:
        x1n, y1n, x2n, y2n = zone["rect"]
        x1, y1, x2, y2 = int(x1n * w), int(y1n * h), int(x2n * w), int(y2n * h)
        color = (0, 220, 255) if zone["type"] == "exit" else (0, 255, 120) if zone["type"] == "entry" else (160, 160, 255)
        cv2.rectangle(preview, (x1, y1), (x2, y2), color, 2)
        cv2.putText(preview, zone["name"], (x1, max(15, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
    st.image(cv2.cvtColor(preview, cv2.COLOR_BGR2RGB), channels="RGB", use_container_width=True)
    return zones


def _latest_people_count(session: dict[str, Any]) -> int:
    timeline_df = session.get("timeline_df")
    if timeline_df is not None and not timeline_df.empty and "people_count" in timeline_df.columns:
        return int(timeline_df["people_count"].iloc[-1])
    return int(session.get("summary", {}).get("peak_people_count", 0))


def main() -> None:
    st.set_page_config(page_title="Spayce", layout="wide", initial_sidebar_state="expanded")
    apply_dark_theme()
    render_hero()

    controls = _sidebar_controls()
    live_speed = controls["live_speed"]
    live_render_stride = {"1x": 1, "2x": 2, "4x": 4}.get(live_speed, 1)

    st.markdown("### Source")
    source_mode = st.radio("Source", options=["Uploaded Video", "Live Stream"], horizontal=True, label_visibility="collapsed")

    normalized_zones = None
    if controls.get("whole_frame_zone", True):
        from core.config import DEFAULT_GRID_ZONES

        normalized_zones = DEFAULT_GRID_ZONES

    session = st.session_state.get("last_session")
    if source_mode == "Uploaded Video":
        uploaded_video = st.file_uploader("Upload crowd video", type=VIDEO_EXTENSIONS)
        sample_videos = _sample_video_options()
        selected_sample_name = st.selectbox("Or choose a bundled sample video", options=["None"] + [p.name for p in sample_videos], index=0)
        selected_sample_path = None
        if selected_sample_name != "None":
            selected_sample_path = next((p for p in sample_videos if p.name == selected_sample_name), None)

        if uploaded_video is None and selected_sample_path is None:
            st.info("Upload a crowd video or select a sample to begin analysis.")
            render_kpis({"latest_current_risk": 0.0, "latest_predicted_risk": 0.0, "risk_level": "—", "busiest_zone": "—"}, 0)
            return

        if uploaded_video is not None:
            upload_signature = f"{uploaded_video.name}:{uploaded_video.size}"
            cached_signature = st.session_state.get("uploaded_video_signature")
            cached_path = st.session_state.get("uploaded_video_path")
            if cached_signature != upload_signature or not cached_path:
                saved_path = save_uploaded_file(uploaded_video, ROOT_DIR / "data" / "sample_videos")
                st.session_state["uploaded_video_signature"] = upload_signature
                st.session_state["uploaded_video_path"] = str(saved_path)
                input_path = saved_path
            else:
                input_path = Path(cached_path)
        else:
            input_path = selected_sample_path
            st.session_state.pop("uploaded_video_signature", None)
            st.session_state.pop("uploaded_video_path", None)

        if st.button("Process Session", type="primary", use_container_width=True):
            st.session_state["last_session"] = None
            with st.spinner("Analyzing crowd dynamics..."):
                processor_args = {
                    "input_path": input_path,
                    "root_dir": ROOT_DIR,
                    "show_heatmap": controls["show_heatmap"],
                    "enable_zones": controls["enable_zones"],
                    "show_trends": controls["show_trends"],
                    "enable_multi_camera": controls["enable_multi_camera"],
                    "confidence": controls["confidence"],
                    "show_boxes": controls["show_boxes"],
                    "max_capacity": controls["max_capacity"],
                    "sample_stride": controls["sample_stride"],
                    "normalized_zones": normalized_zones,
                }
                live_frame = st.empty()
                progress_text = st.empty()
                progress_bar = st.progress(0)

                def _frame_callback(frame_bgr, frame_idx: int, total_frames: int, current_risk: float, predicted_risk: float, people_count: int) -> None:
                    if frame_idx % live_render_stride != 0:
                        return
                    frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
                    live_frame.image(frame_rgb, channels="RGB", use_container_width=True)
                    if total_frames > 0:
                        progress_bar.progress(min(frame_idx / total_frames, 1.0))
                    progress_text.caption(f"Frame {frame_idx}/{max(total_frames, frame_idx)} | People: {people_count} | Risk: {current_risk:.2f}")

                try:
                    session = process_video_file(**processor_args, frame_callback=_frame_callback)
                except TypeError as exc:
                    if "frame_callback" in str(exc):
                        session = process_video_file(**processor_args)
                    else:
                        raise
                progress_bar.progress(1.0)
                progress_text.caption("Processing complete.")
            st.session_state["last_session"] = session
    else:
        stream_source = st.text_input("Live stream URL or page URL", value="https://www.skylinewebcams.com/en/webcam/italia/lazio/roma/fontana-di-trevi.html")
        live_key = f"live:{stream_source.strip()}"
        st.session_state.setdefault("live_running", False)
        st.session_state.setdefault("live_paused", True)

        c1, c2, c3 = st.columns(3)
        if c1.button("Start Live Analysis", type="primary"):
            live_zones = st.session_state.get(f"zone_editor_{live_key}")
            st.session_state["live_state"] = init_live_state(stream_source, ROOT_DIR, controls, live_zones)
            st.session_state["live_running"] = True
            st.session_state["live_paused"] = False
        if c2.button("Pause"):
            st.session_state["live_paused"] = True
        if c3.button("Resume"):
            st.session_state["live_paused"] = False

        if st.session_state.get("live_running") and st.session_state.get("live_state") is not None:
            state = st.session_state["live_state"]
            frame_holder = st.empty()
            if not st.session_state["live_paused"]:
                payload = process_live_frame(state, controls)
                if payload is not None:
                    frame_rgb = cv2.cvtColor(payload["frame_bgr"], cv2.COLOR_BGR2RGB)
                    frame_holder.image(frame_rgb, channels="RGB", use_container_width=True)
                    st.caption(f"Live Frame {payload['frame_idx']} | People: {payload['people_count']} | Risk: {payload['current_risk']:.2f}")
                st.session_state["last_session"] = live_state_snapshot(state)
                time.sleep(0.04 if live_speed == "1x" else 0.02 if live_speed == "2x" else 0.01)
                st.rerun()
            else:
                st.info("Live analysis paused.")
                last_frame = state.get("last_frame_bgr")
                if controls["enable_zones"] and last_frame is not None:
                    edited = _zone_editor_from_frame(live_key, last_frame)
                    st.session_state[f"zone_editor_{live_key}"] = edited
                    state["zones"] = build_zones_from_normalized(edited, int(last_frame.shape[1]), int(last_frame.shape[0]))
        session = st.session_state.get("last_session")

    if session is None:
        return

    st.markdown("---")
    summary = session["summary"]
    render_kpis(summary, _latest_people_count(session))

    render_video_header()
    processed_path = session.get("processed_video_path")
    if processed_path and os.path.exists(str(processed_path)):
        st.video(str(processed_path))
    else:
        st.info("Processed replay is unavailable for this run.")

    st.markdown("### Insight Panels")
    a_col, b_col, c_col = st.columns(3, gap="large")
    with a_col:
        render_alerts(session.get("alerts", []))
    with b_col:
        zone_preds = summary.get("zone_predictions", {})
        zone_data = session.get("peak_zone_snapshots", session.get("zone_snapshots", []))
        if build_operator_actions is not None and zone_data:
            actions = build_operator_actions(zone_data, zone_preds, controls.get("max_capacity", 10))
            render_operator_actions(actions)
        else:
            render_operator_actions([])
    with c_col:
        render_recommendations(session.get("recommendations", []))

    zc, pc = st.columns([1.05, 1.15], gap="large")
    with zc:
        zone_display = session.get("peak_zone_snapshots", session.get("zone_snapshots", []))
        render_zone_table(zone_display)
    with pc:
        zone_preds = summary.get("zone_predictions", {})
        render_zone_predictions(zone_preds)

    if controls["show_trends"]:
        render_trend_charts(session.get("timeline_df"))

    st.markdown("### Export & Report")
    report_bytes = build_session_pdf(session)
    st.download_button(
        "Download PDF Report",
        data=report_bytes,
        file_name=f"{summary['session_id']}_report.pdf",
        mime="application/pdf",
        use_container_width=True,
    )


if __name__ == "__main__":
    main()
