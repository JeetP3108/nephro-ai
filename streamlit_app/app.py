"""NephroAI Streamlit experimentation playground.

This client talks to FastAPI over HTTP only. It never loads model weights,
opens the database, or writes uploaded images to disk.
"""

from __future__ import annotations

import base64

import plotly.graph_objects as go
import streamlit as st
from nephroai_streamlit.api_client import NephroAIClient
from nephroai_streamlit.config import RESEARCH_DISCLAIMER, get_api_base_url
from nephroai_streamlit.errors import ApiError
from nephroai_streamlit.schemas import (
    FEEDBACK_CATEGORIES,
    FEEDBACK_CATEGORY_LABELS,
    FeedbackCreate,
    ModelVersionResponse,
    PredictionResponse,
    ReadyResponse,
)
from nephroai_streamlit.synthetic import SYNTHETIC_SAMPLES, create_synthetic_png_bytes
from nephroai_streamlit.transforms import (
    format_latency,
    format_percent,
    history_rows,
    is_demo_mode,
    probability_chart_rows,
    review_status_label,
    session_comparison_rows,
)
from nephroai_streamlit.validation import validate_image_bytes

NAVY = "#18354A"
STEEL = "#426C94"
CANVAS = "#F5F7FA"
PII_WARNING = (
    "Do not include patient names, medical record numbers, dates of birth, "
    "contact details, or other personally identifiable information."
)


def _inject_css() -> None:
    st.markdown(
        f"""
        <style>
        .stApp {{
            background: {CANVAS};
            color: {NAVY};
        }}
        header[data-testid="stHeader"] {{
            background: {CANVAS};
        }}
        .nephro-header {{
            background: {NAVY};
            color: #F8FAFC;
            padding: 1.1rem 1.25rem;
            border-radius: 10px;
            margin-bottom: 0.85rem;
        }}
        .nephro-header h1 {{
            margin: 0;
            font-size: 1.35rem;
            font-weight: 650;
            letter-spacing: -0.02em;
        }}
        .nephro-header p {{
            margin: 0.25rem 0 0;
            color: #D6E4EF;
            font-size: 0.9rem;
        }}
        .badge-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.4rem;
            margin: 0.35rem 0 0.85rem;
        }}
        .badge {{
            display: inline-block;
            border: 1px solid #D5DEE6;
            background: #FFFFFF;
            color: {NAVY};
            border-radius: 999px;
            padding: 0.18rem 0.65rem;
            font-size: 0.78rem;
            font-weight: 600;
        }}
        .badge-demo {{
            background: #F4E8D4;
            border-color: #E0C48A;
            color: #8A5A12;
        }}
        .badge-ready {{
            background: #E5F3EC;
            border-color: #B7D7C6;
            color: #1F6B4A;
        }}
        .badge-down {{
            background: #F8E8E8;
            border-color: #E2B6B6;
            color: #9B2C2C;
        }}
        div[data-testid="stMetric"] {{
            background: #FFFFFF;
            border: 1px solid #D5DEE6;
            border-radius: 8px;
            padding: 0.6rem 0.75rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _decode_png(payload: str) -> bytes:
    return base64.b64decode(payload)


def _client() -> NephroAIClient:
    return NephroAIClient(get_api_base_url())


def _load_runtime() -> tuple[ReadyResponse | None, list[ModelVersionResponse], str | None]:
    try:
        with _client() as client:
            ready = client.ready()
            models = client.list_models()
        return ready, models, None
    except ApiError as exc:
        return None, [], exc.message


def _probability_figure(probabilities: dict[str, float]) -> go.Figure:
    rows = probability_chart_rows(probabilities)
    figure = go.Figure(
        data=[
            go.Bar(
                x=[row["label"] for row in rows],
                y=[row["probability"] for row in rows],
                marker_color=STEEL,
                text=[format_percent(row["probability"], 1) for row in rows],
                textposition="outside",
            )
        ]
    )
    figure.update_layout(
        title="Class probabilities",
        yaxis=dict(range=[0, 1.05], title="Probability"),
        xaxis_title="Class",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color=NAVY, family="Inter, sans-serif"),
        margin=dict(l=40, r=20, t=50, b=40),
        height=320,
    )
    return figure


def _render_header(ready: ReadyResponse | None, error: str | None) -> None:
    st.markdown(
        """
        <div class="nephro-header">
          <h1>NephroAI Experimentation Playground</h1>
          <p>Research-only Streamlit client. FastAPI is the single source of truth.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    badges = ['<div class="badge-row">']
    if error:
        badges.append('<span class="badge badge-down">API unreachable</span>')
    elif ready and ready.status == "ready":
        badges.append('<span class="badge badge-ready">API ready</span>')
    else:
        badges.append('<span class="badge badge-down">API not ready</span>')
    if ready and is_demo_mode(adapter_mode=ready.adapter_mode):
        badges.append('<span class="badge badge-demo">Demo Mode</span>')
    badges.append('<span class="badge">Research only</span>')
    badges.append("</div>")
    st.markdown("".join(badges), unsafe_allow_html=True)
    st.warning(RESEARCH_DISCLAIMER)
    if ready and is_demo_mode(adapter_mode=ready.adapter_mode):
        st.info(
            "Demo Mode is active. Outputs are labeled `mode: demo` and must not be "
            "treated as trained-model accuracy or clinical findings."
        )
    if error:
        st.error(
            f"{error} Start FastAPI at `{get_api_base_url()}` and reload this page."
        )


def _store_image(payload: bytes, filename: str, media_type: str, *, synthetic: bool) -> None:
    check = validate_image_bytes(payload, declared_type=media_type)
    if not check.ok:
        st.session_state["local_error"] = check.message
        return
    st.session_state["image_bytes"] = payload
    st.session_state["image_name"] = filename
    st.session_state["image_type"] = check.media_type
    st.session_state["synthetic"] = synthetic
    st.session_state["local_error"] = None
    st.session_state["result"] = None


def _run_prediction(models: list[ModelVersionResponse]) -> None:
    payload = st.session_state.get("image_bytes")
    if not payload:
        st.session_state["local_error"] = "Select an image or load a synthetic sample first."
        return
    model_id = st.session_state.get("model_id")
    threshold = float(st.session_state.get("threshold", 0.5))
    include_gradcam = bool(st.session_state.get("include_gradcam", False))
    try:
        with _client() as client:
            result = client.predict(
                payload,
                filename=st.session_state.get("image_name") or "upload.png",
                content_type=st.session_state.get("image_type") or "image/png",
                model_id=model_id,
                threshold=threshold,
                include_gradcam=include_gradcam,
            )
    except ApiError as exc:
        st.session_state["predict_error"] = exc.message
        return
    st.session_state["predict_error"] = None
    st.session_state["result"] = result
    history: list[PredictionResponse] = st.session_state.setdefault("session_predictions", [])
    history.append(result)
    _ = models


def main() -> None:
    st.set_page_config(
        page_title="NephroAI Playground",
        page_icon="🔬",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    _inject_css()

    st.session_state.setdefault("session_predictions", [])
    st.session_state.setdefault("threshold", 0.5)

    ready, models, runtime_error = _load_runtime()
    _render_header(ready, runtime_error)

    left, right = st.columns((1, 1.1), gap="large")
    with left:
        st.subheader("Inference request")
        st.caption(
            "Images stay in memory for this request only. The API stores metadata, not pixels."
        )
        uploaded = st.file_uploader(
            "Upload a JPEG, PNG, or WebP image",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=False,
        )
        if uploaded is not None:
            payload = uploaded.getvalue()
            digest = payload.hex()[:32]
            if st.session_state.get("upload_digest") != digest:
                st.session_state["upload_digest"] = digest
                _store_image(
                    payload,
                    uploaded.name,
                    uploaded.type or "application/octet-stream",
                    synthetic=False,
                )

        st.markdown("**Synthetic research test patterns**")
        st.caption(
            "Generated in memory so reviewers can run predictions without a CT scan. "
            "These are not clinical images."
        )
        sample_cols = st.columns(len(SYNTHETIC_SAMPLES))
        for column, sample in zip(sample_cols, SYNTHETIC_SAMPLES, strict=True):
            if column.button(sample.label, use_container_width=True, key=f"sample-{sample.id}"):
                _store_image(
                    create_synthetic_png_bytes(sample.id),
                    f"synthetic-{sample.id}.png",
                    "image/png",
                    synthetic=True,
                )

        if models:
            labels = {
                str(model.id): f"{model.name} {model.version} · {model.mode}"
                for model in models
            }
            selected = st.selectbox(
                "Model version",
                options=list(labels.keys()),
                format_func=lambda value: labels[value],
            )
            st.session_state["model_id"] = selected
        else:
            st.selectbox("Model version", options=["Unavailable"], disabled=True)

        threshold = st.slider(
            "Research review confidence threshold",
            min_value=0.0,
            max_value=1.0,
            value=float(st.session_state.get("threshold", 0.5)),
            step=0.01,
            help="Predictions below this threshold are flagged for research review.",
        )
        st.session_state["threshold"] = threshold
        include_gradcam = st.checkbox(
            "Request Grad-CAM heatmap",
            value=bool(st.session_state.get("include_gradcam", False)),
            help=(
                "FastAPI computes overlays in memory when a convolutional checkpoint is loaded. "
                "Demo Mode never fabricates a heatmap."
            ),
        )
        st.session_state["include_gradcam"] = include_gradcam

        if st.session_state.get("image_bytes"):
            st.image(
                st.session_state["image_bytes"],
                caption=(
                    "Synthetic research sample. Not a CT scan."
                    if st.session_state.get("synthetic")
                    else "In-memory preview of the selected research image."
                ),
                use_container_width=True,
            )

        if st.session_state.get("local_error"):
            st.error(st.session_state["local_error"])
        if st.session_state.get("predict_error"):
            st.error(st.session_state["predict_error"])

        run_disabled = runtime_error is not None or not st.session_state.get("image_bytes")
        if st.button("Run prediction", type="primary", disabled=run_disabled):
            _run_prediction(models)
            st.rerun()

    with right:
        st.subheader("Prediction result")
        result: PredictionResponse | None = st.session_state.get("result")
        if result is None:
            st.info("Run a prediction to inspect class probabilities, review status, and latency.")
        else:
            demo_active = is_demo_mode(
                adapter_mode=ready.adapter_mode if ready else None,
                prediction_mode=result.mode,
            )
            if demo_active:
                st.markdown(
                    '<span class="badge badge-demo">Demo Mode</span>',
                    unsafe_allow_html=True,
                )
            metric_cols = st.columns(3)
            metric_cols[0].metric("Predicted label", result.predicted_label)
            metric_cols[1].metric("Confidence", format_percent(result.confidence, 2))
            metric_cols[2].metric("Latency", format_latency(result.latency_ms))
            st.write(f"**Review status:** {review_status_label(result.review_status)}")
            st.write(f"**Threshold:** {result.threshold:.2f}")
            st.write(f"**Mode:** `{result.mode}` · research_only=`{result.research_only}`")
            st.plotly_chart(_probability_figure(result.probabilities), use_container_width=True)
            if result.include_gradcam:
                st.markdown("**Grad-CAM**")
                if result.gradcam is not None:
                    overlay_col, heatmap_col = st.columns(2)
                    overlay_col.image(
                        _decode_png(result.gradcam.overlay_png_base64),
                        caption=(
                            f"Overlay · {result.gradcam.target_layer} · "
                            f"{result.gradcam.target_class}"
                        ),
                        use_container_width=True,
                    )
                    heatmap_col.image(
                        _decode_png(result.gradcam.heatmap_png_base64),
                        caption="Heatmap",
                        use_container_width=True,
                    )
                else:
                    st.warning(
                        result.gradcam_notice
                        or (
                            "Grad-CAM requires a loaded convolutional checkpoint and is never "
                            "fabricated in Demo Mode."
                        )
                    )
            st.caption(result.disclaimer)
            st.caption(f"Prediction ID `{result.id}` · SHA-256 `{result.image_sha256}`")

            st.markdown("**Researcher feedback**")
            st.caption(PII_WARNING)
            with st.form("feedback-form"):
                category = st.selectbox(
                    "Category",
                    options=list(FEEDBACK_CATEGORIES),
                    format_func=lambda value: FEEDBACK_CATEGORY_LABELS[value],
                )
                comment = st.text_area("Comment", max_chars=2000)
                submitted = st.form_submit_button("Submit feedback")
            if submitted:
                if not comment.strip():
                    st.error("Enter a comment before submitting feedback.")
                else:
                    try:
                        with _client() as client:
                            client.create_feedback(
                                FeedbackCreate(
                                    prediction_id=result.id,
                                    category=category,
                                    comment=comment.strip(),
                                )
                            )
                        st.success("Feedback stored by FastAPI.")
                    except ApiError as exc:
                        st.error(exc.message)

    st.divider()
    st.subheader("Session comparison")
    session_predictions: list[PredictionResponse] = st.session_state.get("session_predictions", [])
    if session_predictions:
        st.dataframe(
            session_comparison_rows(session_predictions),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.caption("Predictions run in this Streamlit session will appear here.")

    st.subheader("Recent backend history")
    st.caption("Loaded from GET /api/v1/predictions. Metadata only; raw images are not retained.")
    if runtime_error:
        st.error(runtime_error)
    else:
        try:
            with _client() as client:
                page = client.list_predictions(page=1, page_size=20)
            if page.items:
                st.dataframe(history_rows(page.items), use_container_width=True, hide_index=True)
            else:
                st.info("No stored predictions yet. Run a synthetic sample to populate history.")
        except ApiError as exc:
            st.error(exc.message)


main()
