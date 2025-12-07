# fetch_emails.py
import os
import sqlite3
import base64
from datetime import datetime
from gmail_setup import authenticate_gmail

def create_database():
    """Create an SQLite database and table to store email data."""
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id TEXT UNIQUE,
            sender TEXT,
            subject TEXT,
            date TEXT,
            body TEXT,
            summary TEXT DEFAULT NULL,
            urgency TEXT DEFAULT NULL,
            action_required TEXT DEFAULT NULL,
            replies TEXT DEFAULT NULL
        )
    ''')
    conn.commit()
    conn.close()

def save_emails_to_db(emails):
    """Save fetched emails to the SQLite database."""
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()
    count = 0
    for email in emails:
        try:
            cursor.execute('''
                INSERT OR IGNORE INTO emails (email_id, sender, subject, date, body)
                VALUES (?, ?, ?, ?, ?)
            ''', (email['email_id'], email['sender'], email['subject'], email['date'], email['body']))
            count += 1  # Increment count for each email successfully saved
        except Exception as e:
            print(f"Error saving email: {e}")
    conn.commit()
    conn.close()
    return count  # Return the count for use in the Flask app

def fetch_emails_from_db():
    """Fetch emails from the SQLite database."""
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, sender, subject, date, body FROM emails')
    rows = cursor.fetchall()
    conn.close()
    return [{'id': row[0], 'sender': row[1], 'subject': row[2], 'date': row[3], 'body': row[4]} for row in rows]

def fetch_emails_from_gmail(service):
    """Fetch emails from Gmail using the Gmail API."""
    results = service.users().messages().list(userId='me', maxResults=5).execute()
    messages = results.get('messages', [])

    emails = []
    for msg in messages:
        msg_id = msg['id']
        email_data = service.users().messages().get(userId='me', id=msg_id, format='full').execute()

        # Extract relevant fields
        payload = email_data['payload']
        headers = payload['headers']
        sender = [header['value'] for header in headers if header['name'] == 'From'][0]
        subject = [header['value'] for header in headers if header['name'] == 'Subject'][0]
        date = [header['value'] for header in headers if header['name'] == 'Date'][0]

        # Extract email body
        body = get_email_body(payload)

        # Store email details
        emails.append({
            'email_id': msg_id,
            'sender': sender,
            'subject': subject,
            'date': date,
            'body': body
        })

    return emails

from bs4 import BeautifulSoup

def get_email_body(payload):
    """Extract email body from payload with fallback to HTML."""
    body = ""

    # Check for text/plain or text/html parts
    if 'parts' in payload:
        parts = payload['parts']
        for part in parts:
            if part['mimeType'] == 'text/plain':
                body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                break
            elif part['mimeType'] == 'text/html':
                # If no plain text, fallback to HTML and convert to plain text
                html_body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                body = BeautifulSoup(html_body, 'html.parser').get_text()
                break
    elif 'body' in payload and 'data' in payload['body']:
        data = payload['body']['data']
        body = base64.urlsafe_b64decode(data).decode('utf-8')

    # If still empty, use the snippet as a fallback
    if not body:
        body = payload.get('snippet', '')

    return body


def fetch_and_store_emails():
    """Fetch emails from Gmail and store them in the SQLite database."""
    service = authenticate_gmail()
    emails = fetch_emails_from_gmail(service)
    count = save_emails_to_db(emails)  # Get the count of emails saved
    print(f"Fetched and stored {count} emails successfully.")
    return count  # Return the count for use in the Flask app