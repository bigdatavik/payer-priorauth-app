import streamlit as st
import pandas as pd
from databricks import sql
from databricks.sdk.core import Config

# Streamlit Setup
st.set_page_config(layout="wide")
st.title("🔎 Prior Authorization Review & Status Update")

# Databricks SQL Connection Helper
cfg = Config()  # Uses .databrickscfg, env vars, or browser auth/session if available

@st.cache_resource
def get_connection():
    return sql.connect(
        server_hostname=cfg.host,
        http_path=f"/sql/1.0/warehouses/{cfg.warehouse_id}",
        credentials_provider=lambda: cfg.authenticate()
    )

# Table name
table_name = "demo.parsed_prior_auths"

conn = get_connection()
query = f"SELECT * FROM {table_name}"
df = pd.read_sql(query, conn)

sort_by = st.selectbox("Sort by", df.columns, index=0)
filtered_df = df.sort_values(by=sort_by).reset_index(drop=True)
st.dataframe(filtered_df, use_container_width=True)

st.markdown("### Update Status for a Prior Authorization")

options = (
    filtered_df[['member_id', 'date_requested']]
    .astype(str)
    .apply(lambda row: f"{row['member_id']} | {row['date_requested']}", axis=1)
    .tolist()
)
selection = st.selectbox("Select request (member_id | date_requested)", options)

if selection:
    member_id, date_requested = selection.split(" | ")
    row = filtered_df[(filtered_df['member_id'] == member_id) & (filtered_df['date_requested'] == date_requested)].iloc[0]
    st.write(f"**Patient:** {row['patient']}")
    st.write(f"**Diagnosis:** {row['diagnosis']}")
    st.write(f"**Provider:** {row['provider']}")
    st.write(f"**Procedure:** {row['procedure']}")
    st.write(f"**CPT Code:** {row['cpt_code']}")
    st.write(f"**DOB:** {row['dob']}")
    st.write(f"**Notes:** {row['notes']}")
    st.write(f"**Current status:** {row['status']}")
    new_status = st.selectbox("New status", ["APPROVED", "PENDING", "DENIED", "UNDER REVIEW"], index=0)
    if st.button("Update Status"):
        with conn.cursor() as cursor:
            cursor.execute(f"""
                UPDATE {table_name}
                SET status = '{new_status}'
                WHERE member_id = '{member_id}' AND date_requested = '{date_requested}'
            """)
            conn.commit()
        st.success(f"Updated status for member_id {member_id} on {date_requested} to '{new_status}'")
        st.experimental_rerun()

conn.close()
