import streamlit as st
import requests

API = "http://127.0.0.1:8000"

st.title("Resume Agent Demo UI")

msg = st.text_input("Message")

if st.button("Send"):
    r = requests.post(API + "/chat", json={"message": msg}).json()
    st.write(r["reply"])

st.divider()

data = st.text_area("Resume data")

if st.button("Generate"):
    r = requests.post(API + "/generate", json={"data": data}).json()
    st.write(r["resume"])
