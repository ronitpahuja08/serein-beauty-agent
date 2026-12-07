"""Serein's Streamlit chat interface."""
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name('.env'))

import requests
from PIL import Image
import backend
import catalog
from profiles import validate_profile, ProfileError
from chat_flow import prepare_photo, shopping_reply

st.set_page_config(page_title='Serein', page_icon='✳', layout='centered',
                   initial_sidebar_state='collapsed', menu_items={})
st.markdown("""
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stToolbar"] {display:none;}
.stMainBlockContainer {max-width: 48rem; padding-top: 2.25rem;}
[data-testid="stChatMessage"] {border-radius: 1rem;}
[data-testid="stChatInput"] {padding-bottom: .5rem;}
</style>
""", unsafe_allow_html=True)

@st.cache_resource(show_spinner=False)
def index():
    if backend.openai_provider.enabled() or (os.getenv('GEMINI_API_KEY','').strip() and backend.EMBED_PROVIDER=='gemini'):
        from api.chat import guidance_index
        return guidance_index()
    return backend.build_index()

@st.cache_data
def catalogue():
    return catalog.enrich(backend.read_data('products.json'))

state = st.session_state
state.setdefault('messages', [])
state.setdefault('shopping', {})
state.setdefault('camera_version', 0)
key = os.environ.get('OPENAI_API_KEY' if backend.openai_provider.enabled() else 'GEMINI_API_KEY','').strip()
if backend.openai_provider.enabled():
    backend.EMBED_PROVIDER = 'openai'

if 'profile' not in state:
    st.title('Welcome to Serein')
    st.write('Find skincare products, check ingredients and compare prices.')
    with st.form('onboarding'):
        name = st.text_input('Name (required)', max_chars=40)
        gender = st.selectbox('How do you describe yourself?', ['Prefer not to say','Female','Male','Non-binary','Another identity'])
        age = st.text_input('Age (required, 13–99)', max_chars=2)
        if st.form_submit_button('Start chatting', type='primary'):
            try:
                state.profile = validate_profile({'name':name, 'age':age})
            except ProfileError as exc:
                st.error(str(exc))
            else:
                st.rerun()
    st.stop()

header, controls = st.columns([4,1])
header.title('Serein')
if controls.button('New chat'):
    state.messages = []
    state.shopping = {}
    state.camera_version += 1
    st.rerun()

def show_reply(reply):
    st.markdown(reply['text'])
    if reply.get('sources'):
        with st.expander('Sources'):
            for number, source in enumerate(reply['sources'], 1):
                st.markdown(f"{number}. [{source['title']}]({source['url']})")
                if source.get('text'):
                    st.text(source['text'])
                details = [source.get('publisher',''), source.get('id','')]
                st.caption(' · '.join(value for value in details if value))
                if source.get('matched_by'):
                    st.caption('Retrieved by: '+', '.join(source['matched_by']))

if not state.messages:
    name = state.profile['name']
    if name:
        st.text(f'Hi, {name}. What are you shopping for?')
    else:
        st.write('What are you shopping for?')
    st.caption('Try “I want CeraVe Foaming Cleanser 236 ml” or “Help me choose a face wash”.')

for msg in state.messages:
    with st.chat_message(msg['role']):
        show_reply(msg)
        if msg.get('photo'): st.caption('Photo attached')

with st.popover('Take a photo'):
    camera = st.camera_input('Camera', key=f'camera_{state.camera_version}')
    if camera and st.button('Remove camera photo'):
        state.camera_version += 1
        st.rerun()
    if camera:
        st.caption('Add a message below and send to include this photo.')
if camera:
    st.caption('Camera photo ready to send.')
share_photo = st.checkbox('Allow the AI provider to review a photo on this turn only', value=False,
                          key=f'consent_{len(state.messages)}_{state.camera_version}') if key else False
if key:
    st.caption('The configured AI provider handles sourced answers and can review photos only when you allow it.')

submitted = st.chat_input('Message Serein', accept_file=True, file_type=['jpg','jpeg','png'],
                          max_chars=1000, key='message')
if submitted:
    message = submitted.text.strip()
    upload = submitted.files[0] if submitted.files else camera
    photo = None
    if upload:
        try:
            photo = prepare_photo(upload.getvalue())
        except (ValueError, OSError, Image.DecompressionBombError):
            st.warning('I couldn’t open that photo. Try a clear JPEG or PNG under 5 MB.')
            st.stop()
    if not message and not photo:
        st.stop()
    state.messages.append({'role':'user','text':message or 'Photo attached','photo':bool(photo)})
    if camera:
        state.camera_version += 1
    with st.spinner('Checking sources…'):
        try:
            reply = shopping_reply(message, photo, state.shopping, state.profile,
                                   catalogue(), index, key, share_photo)
        except (requests.RequestException, RuntimeError, ValueError, KeyError, OSError, IndexError):
            reply = {'text':'The answer service is temporarily unavailable. Try again, or ask me to find a named product.', 'sources':[]}
    state.messages.append({'role':'assistant','text':reply['text'],'sources':reply.get('sources',[])})
    st.rerun()
