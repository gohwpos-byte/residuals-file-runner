

import io
import zipfile
from pathlib import Path

import streamlit as st

from controllers.step1_controller import run_step1_controller
from controllers.step2_controller import run_step2_controller
from utils.validation import STEP1_SPECS, STEP2_SPECS, validate_required_uploads


st.set_page_config(
    page_title="Residuals File Runner",
    page_icon="🪻",
    layout="wide",
)

st.markdown(
    """
<style>
.stApp { background: linear-gradient(180deg, #120d22 0%, #0f1022 100%); }
.block-container { max-width: 1450px; padding-top: 1.2rem; padding-bottom: 2rem; }

h1, h2, h3, label, p, span, div { color: #f7f4ff; }

.caption {
    color: #d8ccff;
    font-style: italic;
    margin-top: -0.5rem;
    margin-bottom: 0.6rem;
}

.helper {
    color: #cfc6eb;
    margin-bottom: 1rem;
}

.stButton > button {
    border-radius: 10px;
    border: none;
    background: #7c5cff;
    color: white;
    padding: 0.55rem 1rem;
}

.stDownloadButton > button {
    border-radius: 10px;
    background: #b9a7ff;
    color: #1b1337;
    border: none;
}

.download-card {
    background: rgba(155, 135, 245, 0.12);
    border: 1px solid rgba(155, 135, 245, 0.28);
    border-radius: 16px;
    padding: 1rem;
    margin-top: 1rem;
}

.section-divider {
    border-top: 1px solid rgba(255,255,255,0.12);
    margin: 1rem 0 1.25rem;
}

.success-box {
    background: rgba(38, 153, 84, 0.25);
    border: 1px solid rgba(61, 201, 114, 0.35);
    color: #d9ffe6;
    border-radius: 12px;
    padding: 0.8rem 1rem;
    margin: 1rem 0;
}

.smallnote {
    color: #c9c1e1;
    font-size: 0.92rem;
}

.tab-hint {
    color: #bfb7d9;
    font-size: 0.9rem;
}

.file-ok {
    color: #caffd2;
    font-size: 0.9rem;
}

.file-missing {
    color: #ffd3d3;
    font-size: 0.9rem;
}
</style>
""",
    unsafe_allow_html=True,
)


# -----------------------------
# Session state
# -----------------------------
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "step1"

if "step1_outputs" not in st.session_state:
    st.session_state.step1_outputs = []

if "step2_outputs" not in st.session_state:
    st.session_state.step2_outputs = []

if "step1_completed" not in st.session_state:
    st.session_state.step1_completed = False


# -----------------------------
# Small helpers
# -----------------------------
def get_spec_label(spec):
    return getattr(spec, "label", getattr(spec, "display_name", spec.key))


def get_spec_extensions(spec):
    return list(getattr(spec, "accepted_types", getattr(spec, "extensions", [])))


def normalize_outputs(outputs):
    """
    Supports either:
    - list[Path | str]
    - dict[name -> Path | str]
    Returns: list[Path]
    """
    if not outputs:
        return []

    if isinstance(outputs, dict):
        return [Path(path) for path in outputs.values()]

    return [Path(path) for path in outputs]


def render_upload_grid(specs, prefix):
    cols = st.columns(2)
    uploaded = {}

    for i, spec in enumerate(specs):
        label = get_spec_label(spec)
        extensions = get_spec_extensions(spec)

        with cols[i % 2]:
            st.markdown(f'<div class="smallnote">{label}</div>', unsafe_allow_html=True)
            uploaded[spec.key] = st.file_uploader(
                label,
                type=extensions,
                key=f"{prefix}_{spec.key}",
                label_visibility="collapsed",
                help=getattr(spec, "help_text", None),
            )

            if uploaded[spec.key] is not None:
                st.markdown(
                    f'<div class="file-ok">✓ Uploaded: {uploaded[spec.key].name}</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="file-missing">✗ Missing</div>',
                    unsafe_allow_html=True,
                )

    return uploaded


def render_downloads(outputs, zip_name):
    outputs = normalize_outputs(outputs)

    if not outputs:
        return

    st.markdown('<div class="download-card">', unsafe_allow_html=True)
    cols = st.columns(2)
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, path in enumerate(outputs):
            path = Path(path)
            name = path.name

            with cols[idx % 2]:
                if not path.exists():
                    st.error(f"Output file not found: {name}")
                    continue

                with open(path, "rb") as f:
                    file_bytes = f.read()

                zf.writestr(name, file_bytes)

                st.download_button(
                    label=f"Download {name}",
                    data=file_bytes,
                    file_name=name,
                    mime="application/octet-stream",
                    use_container_width=True,
                    key=f"dl_{zip_name}_{idx}",
                )

    zip_buffer.seek(0)
    st.download_button(
        label="Download all as ZIP",
        data=zip_buffer.getvalue(),
        file_name=zip_name,
        mime="application/zip",
        use_container_width=True,
        key=f"zip_{zip_name}",
    )

    st.markdown("</div>", unsafe_allow_html=True)


# -----------------------------
# Header
# -----------------------------
st.title("Residuals File Runner")
st.markdown('<div class="caption">“I will handle your chaos.”</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="helper">Process residual raw files through Step 1 and Step 2 on a single page. Upload the required files, run the matching step, and download the generated outputs below.</div>',
    unsafe_allow_html=True,
)


# -----------------------------
# Tabs
# -----------------------------
tab1, tab2 = st.columns(2)

with tab1:
    if st.button("First Level Output (Step 1)", use_container_width=True):
        st.session_state.active_tab = "step1"

with tab2:
    if st.button("Second Level Output (Step 2)", use_container_width=True):
        st.session_state.active_tab = "step2"

st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)


# -----------------------------
# Step 1
# -----------------------------
if st.session_state.active_tab == "step1":
    st.header("Step 1 Inputs")
    uploaded = render_upload_grid(STEP1_SPECS, "step1")

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    st.header("Month / Year")

    c1, c2 = st.columns(2)
    with c1:
        month = st.selectbox(
            "Month",
            [
                "January", "February", "March", "April", "May", "June",
                "July", "August", "September", "October", "November", "December",
            ],
            index=2,
        )
    with c2:
        year = st.number_input("Year", min_value=2020, max_value=2100, value=2026, step=1)

    if st.button("Run Step 1"):
        errors = validate_required_uploads(uploaded, STEP1_SPECS)

        if errors:
            st.error("Step 1 cannot run until all files are uploaded correctly.")
            for err in errors:
                st.write(f"• {err}")
        else:
            try:
                outputs = run_step1_controller(uploaded, month, int(year))
                st.session_state.step1_outputs = outputs
                st.session_state.step1_completed = True
                st.markdown(
                    '<div class="success-box">Step 1 completed. Download outputs below.</div>',
                    unsafe_allow_html=True,
                )
            except Exception as e:
                st.session_state.step1_completed = False
                st.error(f"Step 1 failed: {e}")
                raise

    if st.session_state.step1_outputs:
        st.header("Step 1 Outputs")
        render_downloads(st.session_state.step1_outputs, "step1_outputs.zip")


# -----------------------------
# Step 2
# -----------------------------
if st.session_state.active_tab == "step2":
    st.header("Step 2 Inputs")
    st.markdown(
        '<div class="tab-hint">Step 2 normally happens after Step 1. This page still allows Step 2 when the required Step 2 files are uploaded.</div>',
        unsafe_allow_html=True,
    )

    uploaded = render_upload_grid(STEP2_SPECS, "step2")
    can_run = st.session_state.step1_completed or all(uploaded.values())

    if st.button("Run Step 2", disabled=not can_run):
        errors = validate_required_uploads(uploaded, STEP2_SPECS)

        if errors:
            st.error("Step 2 cannot run until both files are uploaded correctly.")
            for err in errors:
                st.write(f"• {err}")
        else:
            try:
                outputs = run_step2_controller(uploaded)
                st.session_state.step2_outputs = outputs
                st.markdown(
                    '<div class="success-box">Step 2 completed. Download outputs below.</div>',
                    unsafe_allow_html=True,
                )
            except Exception as e:
                st.error(f"Step 2 failed: {e}")
                raise

    if not can_run:
        st.info("Upload the Step 2 files to enable the run button.")

    if st.session_state.step2_outputs:
        st.header("Step 2 Outputs")
        render_downloads(st.session_state.step2_outputs, "step2_outputs.zip")
