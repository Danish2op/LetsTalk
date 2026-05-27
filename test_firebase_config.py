import pytest
from unittest.mock import MagicMock, patch
import firebase_config

@patch('firebase_config.firestore')
def test_create_room(mock_firestore):
    # Setup mock firestore client
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    # Mock collection and document
    mock_coll = MagicMock()
    mock_doc = MagicMock()
    mock_client.collection.return_value = mock_coll
    mock_coll.document.return_value = mock_doc
    
    # Call create_room
    room_code = "TEST1234"
    result = firebase_config.create_room(room_code)
    
    # Verify set was called with correct data
    mock_client.collection.assert_called_with('rooms')
    mock_coll.document.assert_called_with(room_code)
    mock_doc.set.assert_called_once()
    args, kwargs = mock_doc.set.call_args
    data = args[0]
    assert data['isActive'] is True
    assert 'createdAt' in data
    assert data['participants'] == []
    assert result is True

@patch('firebase_config.firestore')
def test_check_room_valid_active(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    # Mock document get
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.to_dict.return_value = {'isActive': True}
    
    mock_client.collection.return_value.document.return_value.get.return_value = mock_doc_snapshot
    
    result = firebase_config.check_room_valid("TEST1234")
    assert result is True

@patch('firebase_config.firestore')
def test_check_room_valid_inactive(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.to_dict.return_value = {'isActive': False}
    
    mock_client.collection.return_value.document.return_value.get.return_value = mock_doc_snapshot
    
    result = firebase_config.check_room_valid("TEST1234")
    assert result is False

@patch('firebase_config.firestore')
def test_check_room_valid_not_exist(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = False
    
    mock_client.collection.return_value.document.return_value.get.return_value = mock_doc_snapshot
    
    result = firebase_config.check_room_valid("TEST1234")
    assert result is False

@patch('firebase_config.firestore')
def test_join_room_success(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.to_dict.return_value = {'isActive': True, 'participants': ['Alice']}
    
    mock_doc_ref = MagicMock()
    mock_doc_ref.get.return_value = mock_doc_snapshot
    mock_client.collection.return_value.document.return_value = mock_doc_ref
    
    result = firebase_config.join_room("TEST1234", "Bob")
    assert result is True
    # Verify update was called to add Bob
    mock_doc_ref.update.assert_called_once_with({'participants': ['Alice', 'Bob']})

@patch('firebase_config.firestore')
def test_join_room_inactive(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.to_dict.return_value = {'isActive': False, 'participants': []}
    
    mock_doc_ref = MagicMock()
    mock_doc_ref.get.return_value = mock_doc_snapshot
    mock_client.collection.return_value.document.return_value = mock_doc_ref
    
    result = firebase_config.join_room("TEST1234", "Alice")
    assert result is False
    mock_doc_ref.update.assert_not_called()

@patch('firebase_config.firestore')
def test_join_room_reentry(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.to_dict.return_value = {'isActive': True, 'participants': ['Alice']}
    
    mock_doc_ref = MagicMock()
    mock_doc_ref.get.return_value = mock_doc_snapshot
    mock_client.collection.return_value.document.return_value = mock_doc_ref
    
    result = firebase_config.join_room("TEST1234", "Alice")
    assert result is True
    # Should not update participants list since Alice is already in it
    mock_doc_ref.update.assert_not_called()

@patch('firebase_config.firestore')
def test_join_room_full(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.to_dict.return_value = {'isActive': True, 'participants': ['Alice', 'Bob']}
    
    mock_doc_ref = MagicMock()
    mock_doc_ref.get.return_value = mock_doc_snapshot
    mock_client.collection.return_value.document.return_value = mock_doc_ref
    
    result = firebase_config.join_room("TEST1234", "Charlie")
    assert result is False
    mock_doc_ref.update.assert_not_called()

@patch('firebase_config.firestore')
def test_send_message(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    mock_messages_coll = MagicMock()
    mock_client.collection.return_value.document.return_value.collection.return_value = mock_messages_coll
    
    result = firebase_config.send_message("TEST1234", "Alice", "Hello World")
    assert result is True
    
    mock_messages_coll.add.assert_called_once()
    args, kwargs = mock_messages_coll.add.call_args
    data = args[0]
    assert data['sender'] == "Alice"
    assert data['text'] == "Hello World"
    assert 'timestamp' in data

@patch('firebase_config.firestore')
def test_get_messages(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    # Mocking chain: db.collection('rooms').document(room_code).collection('messages').order_by('timestamp').stream()
    mock_query = MagicMock()
    mock_stream = MagicMock()
    
    mock_doc_snapshot1 = MagicMock()
    mock_doc_snapshot1.to_dict.return_value = {'sender': 'Alice', 'text': 'Hi', 'timestamp': 100}
    mock_doc_snapshot2 = MagicMock()
    mock_doc_snapshot2.to_dict.return_value = {'sender': 'Bob', 'text': 'Hello', 'timestamp': 101}
    
    mock_stream.__iter__.return_value = [mock_doc_snapshot1, mock_doc_snapshot2]
    mock_query.stream.return_value = mock_stream
    
    # Setup chain
    mock_client.collection.return_value.document.return_value.collection.return_value.order_by.return_value = mock_query
    
    messages = firebase_config.get_messages("TEST1234")
    assert len(messages) == 2
    assert messages[0]['sender'] == 'Alice'
    assert messages[0]['text'] == 'Hi'
    assert messages[1]['sender'] == 'Bob'
    assert messages[1]['text'] == 'Hello'

@patch('firebase_config.firestore')
def test_kill_room(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    # Mock room document reference
    mock_doc_ref = MagicMock()
    mock_client.collection.return_value.document.return_value = mock_doc_ref
    
    # Mock message stream (2 messages to delete)
    mock_msg_doc1 = MagicMock()
    mock_msg_doc1.reference = MagicMock()
    mock_msg_doc2 = MagicMock()
    mock_msg_doc2.reference = MagicMock()
    
    mock_messages_coll = MagicMock()
    mock_messages_coll.stream.return_value = [mock_msg_doc1, mock_msg_doc2]
    mock_doc_ref.collection.return_value = mock_messages_coll
    
    result = firebase_config.kill_room("TEST1234")
    assert result is True
    
    # Verify update called to flip isActive flag
    mock_doc_ref.update.assert_called_once_with({'isActive': False})
    
    # Verify delete called on message docs
    mock_msg_doc1.reference.delete.assert_called_once()
    mock_msg_doc2.reference.delete.assert_called_once()

@patch('firebase_config.firestore')
def test_is_room_active(mock_firestore):
    mock_client = MagicMock()
    mock_firestore.client.return_value = mock_client
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.to_dict.return_value = {'isActive': True}
    
    mock_client.collection.return_value.document.return_value.get.return_value = mock_doc_snapshot
    
    assert firebase_config.is_room_active("TEST1234") is True



