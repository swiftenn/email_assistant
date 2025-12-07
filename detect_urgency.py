# detect_urgency.py

import sqlite3
import subprocess
from datetime import datetime
import dateparser
import json


def fetch_emails_from_db():
    """
    Fetch emails from the SQLite database.
    Returns a list of emails with their IDs and bodies.
    """
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, body FROM emails')
    rows = cursor.fetchall()
    conn.close()
    return [{'id': row[0], 'body': row[1]} for row in rows]


def add_flags_columns_if_not_exists():
    """
    Add necessary columns to the 'emails' table if they don't exist.
    """
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(emails)")
    columns = [column[1] for column in cursor.fetchall()]

    if 'urgency' not in columns:
        print("Adding 'urgency' column to the database...")
        cursor.execute('ALTER TABLE emails ADD COLUMN urgency TEXT DEFAULT NULL')

    if 'action_required' not in columns:
        print("Adding 'action_required' column to the database...")
        cursor.execute('ALTER TABLE emails ADD COLUMN action_required TEXT DEFAULT NULL')

    if 'category' not in columns:
        print("Adding 'category' column to the database...")
        cursor.execute('ALTER TABLE emails ADD COLUMN category TEXT DEFAULT NULL')

    if 'keyword_urgency' not in columns:
        print("Adding 'keyword_urgency' column to the database...")
        cursor.execute('ALTER TABLE emails ADD COLUMN keyword_urgency TEXT DEFAULT NULL')

    conn.commit()
    conn.close()


def detect_urgency_and_action():
    """
    Detect urgency, action, due date, and category using LLM, and save to the database.
    """
    add_flags_columns_if_not_exists()
    emails = fetch_emails_from_db()

    if not emails:
        print("No emails found in the database.")
        return

    print(f"Analyzing {len(emails)} emails using AI...")

    for email in emails:
        email_id = email['id']
        body = email['body']

        if not body or len(body.split()) < 5:
            print(f"Skipping email {email_id} due to short/empty body.")
            continue

        try:
            prompt = f"""
You are an assistant that analyzes emails for task management. Analyze the following email:

Email:
\"\"\"{body}\"\"\"

Return the analysis in the following JSON format:
{{
    "due_date": "YYYY-MM-DD or None",
    "urgency": "1-Critical / 2-High / 3-Medium / 4-Low / 5-Planning",
    "action_required": "Suggested action or 'None'",
    "category": "e.g., finance, academic, event, personal, request, system alert, general"
}}
Only output the JSON. Do not include any extra commentary.
"""

            result = subprocess.run(
                ["ollama", "run", "llama3.2:1b", prompt],
                capture_output=True,
                text=True,
                encoding='utf-8',
                check=True
            )

            response = result.stdout.strip()
            print(f"Raw response for email {email_id}:\n{response}")
            print(f"Response for email {email_id}:\n{response}")

            parsed = json.loads(response)

            due_date_str = parsed.get("due_date", None)
            urgency = parsed.get("urgency", "5-Planning")
            action = parsed.get("action_required", "None")
            category = parsed.get("category", "general")

            # Optional: parse due date if needed elsewhere
            due_date = dateparser.parse(due_date_str) if due_date_str and due_date_str.lower() != "none" else None

            print(f"Email {email_id}:\n  Urgency: {urgency}\n  Category: {category}\n  Action: {action}")

            # Save to DB
            conn = sqlite3.connect('database/emails.db')
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE emails
                SET urgency = ?, action_required = ?, category = ?, keyword_urgency = ?
                WHERE id = ?
            ''', (urgency, action, category, urgency, email_id))
            conn.commit()
            conn.close()

        except Exception as e:
            print(f"Error analyzing email {email_id}: {e}")
            print(f"Raw response: {response}")


if __name__ == "__main__":
    detect_urgency_and_action()
    print("Done!")
