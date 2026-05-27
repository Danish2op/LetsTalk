import firebase_admin
from firebase_admin import credentials, firestore
import time

import streamlit as st

import json

def init_db():
    if not firebase_admin._apps:
        # 1. Check for raw JSON string (highly robust against TOML parsing issues)
        if "firebase_service_account" in st.secrets:
            try:
                creds_data = json.loads(st.secrets["firebase_service_account"])
                creds = credentials.Certificate(creds_data)
                firebase_admin.initialize_app(creds)
                return
            except Exception as e:
                raise ValueError(f"Failed to initialize firebase with JSON string: {e}")
        
        # 2. Check for TOML dict structure
        if "firebase" in st.secrets:
            try:
                creds_dict = dict(st.secrets["firebase"])
                if "private_key" in creds_dict:
                    creds_dict["private_key"] = creds_dict["private_key"].replace("\\n", "\n")
                creds = credentials.Certificate(creds_dict)
                firebase_admin.initialize_app(creds)
                return
            except Exception as e:
                raise ValueError(f"Failed to initialize firebase with secrets dict: {e}")
        
        # 3. Fallback to Application Default Credentials
        try:
            firebase_admin.initialize_app()
        except Exception as e:
            raise ValueError(f"Failed to initialize firebase with default credentials: {e}")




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

