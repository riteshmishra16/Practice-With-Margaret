import hashlib
import os

import streamlit as st

from margaret import estimate_cost, get_client, get_feedback, new_session, take_turn

st.set_page_config(page_title="Practice with Margaret")

if not os.getenv("GEMINI_API_KEY"):
    st.error("Set the GEMINI_API_KEY environment variable, then restart the app.")
    st.stop()

client = get_client()

if "state" not in st.session_state:
    st.session_state.state = new_session()
    st.session_state.round = 0

state = st.session_state.state

st.title("Practice with Margaret")
st.write( "Margaret is a fictional 82-year-old with mild memory loss. It's shower time and "
    "she isn't keen. Record what you would say. You can stop at any time."
)

# conversation so far
for who, text in state["history"]:
    if who == "System":
        st.error(text)
    else:
        role = "user" if who == "Student" else "assistant"
        st.chat_message(role).write(f"**{who}:** {text}")

# Play latest reply audio
if state["audio"]:
    st.audio(state["audio"], format="audio/mp3", autoplay=True)
elif state["tts_failed"]:
    st.warning("Voice output failed; read the reply below.")

# Active conversation controls
if not state["paused"] and not state["feedback"]:
    clip = st.audio_input("Speak to Margaret", key=f"mic{st.session_state.round}")
    if clip:
        wav = clip.getvalue()
        clip_hash = hashlib.md5(wav).hexdigest()
        if clip_hash != state["last_hash"]:
            try:
                with st.spinner("Margaret is thinking..."):
                    take_turn(client, state, wav)
                state["last_hash"] = clip_hash
                st.session_state.round += 1
                st.rerun()
            except Exception as e:
                st.error(f"That didn't go through. Please record again. ({e})")

    if state["history"] and st.button("End and get feedback"):
        try:
            with st.spinner("Writing feedback..."):
                get_feedback(client, state)
            st.rerun()
        except Exception as e:
            st.error(f"Feedback failed. Please try again. ({e})")

# Feedback view
if state["feedback"]:
    fb = state["feedback"]
    st.subheader("Your feedback")
    st.markdown(
        f"**Communication:** {fb.communication}\n\n"
        f"**Consent:** {fb.consent}\n\n"
        f"**Dignity:** {fb.dignity}\n\n"
        f"**Try next time:** {fb.one_thing_to_try}"
    )

if st.button("Start again"):
    st.session_state.state = new_session()
    st.session_state.round += 1
    st.rerun()

cost = estimate_cost(state)
st.caption(
    f"Trust {state['trust']}/10 (shown for the demo). "
    f"Tokens: {state['tokens_in']} in, {state['tokens_out']} out. "
    f"Estimated paid-tier cost: ${cost:.4f}"
)
