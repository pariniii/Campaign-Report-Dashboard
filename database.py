import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = "flower1234$$"
DB_NAME = "campaign_report"
TABLE_NAME = "sheet1"

_CONN_STR = (
    f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASSWORD)}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
)


def _get_engine():
    return create_engine(
        _CONN_STR,
        pool_recycle=3600,
        pool_pre_ping=True
    )


def test_connection():
    try:
        engine = _get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


@st.cache_data(ttl=30)
def load_data():
    engine = _get_engine()

    df = pd.read_sql(
        f"SELECT * FROM {TABLE_NAME}",
        engine
    )

    df["ScheduleDate"] = pd.to_datetime(
        df["ScheduleDate"],
        errors="coerce"
    )

    df["Month"] = df["ScheduleDate"].dt.strftime("%B")

    return df


def get_kpis(df):
    return {
        "Total Sent": int(df["Sent"].sum()),
        "Total Delivered": int(df["DeliveredCount"].sum()),
        "Total Landed": int(df["LandedCount"].sum()),
        "Total Booked": int(df["BookedCount"].sum()),
        "Total Booked Value": float(df["BookedValue"].sum())
    }