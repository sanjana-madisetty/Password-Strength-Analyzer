import string
from pathlib import Path

import joblib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Password Strength Analyzer",
    page_icon="🔐",
    layout="wide"
)

# ---------------- CUSTOM CSS ----------------
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #080D18, #101B30);
        color: #F1F5F9;
    }
    .block-container {
        padding-top: 2rem;
        max-width: 1250px;
    }
    h1 {
        color: #00E5A8 !important;
        font-weight: 800;
    }
    h2, h3 {
        color: #F1F5F9 !important;
    }
    div[data-testid="stMetric"] {
        background: #142238;
        border: 1px solid #263B58;
        padding: 15px;
        border-radius: 12px;
    }
    .stButton button {
        background: linear-gradient(90deg, #00C896, #00A8E8);
        color: #07111F;
        border: none;
        border-radius: 10px;
        font-weight: bold;
        height: 48px;
        width: 100%;
    }
    .stButton button:hover {
        color: white;
        border: 1px solid #00E5A8;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# ---------------- LOAD TRAINED MODEL ----------------
# Keep password_model.pkl in the same folder as app.py.
MODEL_PATH = Path(__file__).resolve().parent / "password_model.pkl"


@st.cache_resource
def load_model_artifact(model_path):
    if not model_path.exists():
        st.error(
            "Model file not found. Place password_model.pkl in the same "
            "folder as app.py, then restart the app."
        )
        st.stop()
    return joblib.load(model_path)


artifact = load_model_artifact(MODEL_PATH)
model = artifact["model"]
feature_columns = artifact["features"]


# ---------------- FEATURE EXTRACTION ----------------
def extract_features(password):
    return {
        "length": len(password),
        "uppercase": sum(char.isupper() for char in password),
        "lowercase": sum(char.islower() for char in password),
        "digits": sum(char.isdigit() for char in password),
        "special_chars": sum(char in string.punctuation for char in password),
        "has_upper": int(any(char.isupper() for char in password)),
        "has_digit": int(any(char.isdigit() for char in password)),
        "has_special": int(any(char in string.punctuation for char in password)),
    }


# ---------------- HEADER ----------------
st.markdown("# 🔐 PASSWORD STRENGTH ANALYZER")
st.markdown("### AI-Powered Password Security Assessment")
st.caption(
    "Machine Learning | Random Forest | Interactive Security Dashboard"
)
st.divider()

st.warning(
    "Use fictional test passwords only. Never enter real account passwords."
)

# ---------------- PASSWORD INPUT ----------------
st.subheader("🔑 Analyze a Sample Password")
password = st.text_input(
    "Enter a fictional sample password",
    type="password",
    placeholder="Enter sample password..."
)

analyze = st.button("⚡ ANALYZE PASSWORD", type="primary")

# ---------------- ANALYSIS ----------------
if analyze:
    if not password:
        st.error("Please enter a sample password.")
        st.session_state.pop("analysis", None)
    else:
        features = extract_features(password)
        input_data = pd.DataFrame(
            [features],
            columns=feature_columns
        )

        prediction = int(model.predict(input_data)[0])
        labels = {0: "Weak", 1: "Medium", 2: "Strong"}
        result = labels[prediction]

        scores = {"Weak": 25, "Medium": 60, "Strong": 100}
        colors = {
            "Weak": "#FF4B4B",
            "Medium": "#FFB020",
            "Strong": "#00E5A8"
        }

        # Store only derived features and the prediction, not the password.
        st.session_state["analysis"] = {
            "features": features,
            "result": result,
            "score": scores[result],
            "color": colors[result],
        }

# ---------------- DISPLAY RESULTS ----------------
if "analysis" in st.session_state:
    data = st.session_state["analysis"]
    features = data["features"]
    result = data["result"]
    score = data["score"]
    result_color = data["color"]

    st.divider()
    st.header("📊 Analysis Dashboard")

    # TOP METRICS
    c1, c2, c3 = st.columns(3)
    c1.metric("Password Length", features["length"])
    c2.metric("ML Prediction", result)

    category_count = sum([
        features["uppercase"] > 0,
        features["lowercase"] > 0,
        features["digits"] > 0,
        features["special_chars"] > 0,
    ])
    c3.metric("Character Types", category_count)

    st.divider()

    # GAUGE AND CHARACTER DISTRIBUTION
    left, right = st.columns(2)

    with left:
        st.subheader("🎯 Strength Gauge")
        gauge = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=score,
                title={"text": f"{result} Password"},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": result_color},
                    "bgcolor": "#142238",
                    "steps": [
                        {"range": [0, 40], "color": "#47202B"},
                        {"range": [40, 70], "color": "#51401E"},
                        {"range": [70, 100], "color": "#123D35"},
                    ],
                },
            )
        )
        gauge.update_layout(
            paper_bgcolor="#101B30",
            font_color="white",
            height=300,
            margin=dict(t=50, b=20, l=20, r=20),
        )
        st.plotly_chart(gauge, use_container_width=True)
        st.caption(
            "Illustrative category-based gauge, not a measured probability "
            "of security."
        )

    with right:
        st.subheader("📈 Character Distribution")
        chart_data = pd.DataFrame({
            "Character Type": [
                "Uppercase",
                "Lowercase",
                "Numbers",
                "Special Characters",
            ],
            "Count": [
                features["uppercase"],
                features["lowercase"],
                features["digits"],
                features["special_chars"],
            ],
        })

        distribution_chart = px.bar(
            chart_data,
            x="Character Type",
            y="Count",
            color="Character Type",
            text="Count",
            color_discrete_sequence=[
                "#00E5A8",
                "#00A8E8",
                "#FFB020",
                "#A78BFA",
            ],
        )
        distribution_chart.update_layout(
            paper_bgcolor="#101B30",
            plot_bgcolor="#101B30",
            font_color="white",
            showlegend=False,
            height=300,
        )
        st.plotly_chart(distribution_chart, use_container_width=True)

    st.divider()

    # SECURITY CHECKLIST
    st.header("🛡️ Security Assessment")
    checks = {
        "At least 12 characters": features["length"] >= 12,
        "Uppercase letters": features["has_upper"] == 1,
        "Lowercase letters": features["lowercase"] > 0,
        "Numbers": features["has_digit"] == 1,
        "Special characters": features["has_special"] == 1,
        "Character variety (3 or more types)": category_count >= 3,
    }

    for check_name, passed in checks.items():
        if passed:
            st.success("✓ " + check_name)
        else:
            st.warning("✗ " + check_name)

    st.divider()

    # RECOMMENDATIONS
    st.header("💡 Security Recommendations")
    suggestions = []

    if features["length"] < 12:
        suggestions.append("Use a longer password or passphrase (12+ characters).")
    if not features["has_upper"]:
        suggestions.append("Consider including uppercase letters.")
    if features["lowercase"] == 0:
        suggestions.append("Consider including lowercase letters.")
    if not features["has_digit"]:
        suggestions.append("Consider including numbers.")
    if not features["has_special"]:
        suggestions.append("Consider including special characters.")
    if not suggestions:
        suggestions.append(
            "Good character variety. Avoid common passwords and password reuse."
        )

    suggestions.append(
        "Avoid personal information, common passwords, and previously exposed passwords."
    )

    for suggestion in suggestions:
        st.info("💡 " + suggestion)

    st.caption(
        "The model predicts categories learned from its training dataset. "
        "This educational result is not a guarantee that a password is secure."
    )

# ---------------- FOOTER ----------------
st.divider()
st.markdown(
    "<center>🔐 Password Strength Analyzer | "
    "Developed using Python, Scikit-learn, Plotly and Streamlit</center>",
    unsafe_allow_html=True,
)
