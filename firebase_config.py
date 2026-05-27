import firebase_admin
from firebase_admin import credentials, firestore
import time
import json
import os

import streamlit as st


def init_db():
    """Initialize Firebase Admin SDK. Bullet-proof for Streamlit Cloud."""
    if firebase_admin._apps:
        return  # Already initialized

    cred = None
    project_id = None

    # ── Method 1: TOML section [firebase] (most reliable for Streamlit Cloud) ──
    # User pastes service account fields as a TOML table:
    #   [firebase]
    #   type = "service_account"
    #   project_id = "my-project"
    #   ...
    try:
        if "firebase" in st.secrets:
            sa = dict(st.secrets["firebase"])
            # Recursively convert any AttrDict objects to plain dicts
            for k, v in sa.items():
                if hasattr(v, "to_dict"):
                    sa[k] = dict(v)
            # Fix escaped newlines in private_key (TOML stores literal \\n)
            if "private_key" in sa:
                sa["private_key"] = sa["private_key"].replace("\\n", "\n")
            project_id = sa.get("project_id")
            cred = credentials.Certificate(sa)
    except Exception:
        cred = None

    # ── Method 2: Raw JSON string under firebase_service_account key ──
    # User pastes:
    #   firebase_service_account = '{"type":"service_account",...}'
    if cred is None:
        try:
            if "firebase_service_account" in st.secrets:
                raw = st.secrets["firebase_service_account"]
                sa = json.loads(raw)
                project_id = sa.get("project_id")
                cred = credentials.Certificate(sa)
        except Exception:
            cred = None

    # ── Method 3: Service account JSON file path via env var ──
    if cred is None:
        sa_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        if sa_path and os.path.exists(sa_path):
            try:
                with open(sa_path) as f:
                    sa = json.load(f)
                project_id = sa.get("project_id")
                cred = credentials.Certificate(sa)
            except Exception:
                cred = None

    # ── Method 4: Application Default Credentials (local dev with gcloud) ──
    if cred is None:
        try:
            project_id = os.environ.get("GOOGLE_CLOUD_PROJECT", os.environ.get("GCLOUD_PROJECT"))
            if project_id:
                firebase_admin.initialize_app(options={"projectId": project_id})
            else:
                firebase_admin.initialize_app()
            return
        except Exception as e:
            raise ValueError(
                "Firebase init failed. No credentials found.\n"
                "On Streamlit Cloud, add a [firebase] section to your secrets with your "
                "service account JSON fields.\n"
                f"Original error: {e}"
            )

    # ── Initialize with resolved credential + explicit project ID ──
    opts = {}
    if project_id:
        opts["projectId"] = project_id

    firebase_admin.initialize_app(cred, opts)


def create_room(room_code):
    init_db()
    db = firestore.client()
    db.collection('rooms').document(room_code).set({
        'isActive': True,
        'createdAt': time.time(),
        'participants': []
    })
    return True

def check_room_valid(room_code):
    init_db()
    db = firestore.client()
    doc = db.collection('rooms').document(room_code).get()
    if not doc.exists:
        return False
    data = doc.to_dict()
    return data.get('isActive', False)

def join_room(room_code, username):
    init_db()
    db = firestore.client()
    doc_ref = db.collection('rooms').document(room_code)
    doc = doc_ref.get()
    if not doc.exists:
        return False
    data = doc.to_dict()
    if not data.get('isActive', False):
        return False

    participants = data.get('participants', [])
    if username in participants:
        return True

    if len(participants) >= 2:
        return False

    participants.append(username)
    doc_ref.update({'participants': participants})
    return True


def send_message(room_code, sender, text):
    init_db()
    db = firestore.client()
    db.collection('rooms').document(room_code).collection('messages').add({
        'sender': sender,
        'text': text,
        'timestamp': time.time()
    })
    return True

def get_messages(room_code):
    init_db()
    db = firestore.client()
    docs = db.collection('rooms').document(room_code).collection('messages').order_by('timestamp').stream()
    return [doc.to_dict() for doc in docs]


def kill_room(room_code):
    init_db()
    db = firestore.client()
    doc_ref = db.collection('rooms').document(room_code)

    # 1. Delete all messages (ephemerality guard)
    messages_ref = doc_ref.collection('messages')
    for msg in messages_ref.stream():
        msg.reference.delete()

    # 2. Set room as inactive
    doc_ref.update({'isActive': False})
    return True

def is_room_active(room_code):
    init_db()
    db = firestore.client()
    doc = db.collection('rooms').document(room_code).get()
    if not doc.exists:
        return False
    return doc.to_dict().get('isActive', False)
