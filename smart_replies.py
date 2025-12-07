import sqlite3
import subprocess

def fetch_emails_from_db():
    """
    Fetch all emails from the database, including those with a replies.
    """
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, sender, subject, date, body, replies FROM emails')
    rows = cursor.fetchall()
    conn.close()

    emails = []
    for row in rows:
        emails.append({
            'id': row[0],
            'sender': row[1],
            'subject': row[2],
            'date': row[3],   # <- ADD THIS
            'body': row[4],
            'replies': row[5]
        })

    return emails


def save_reply_to_db(email_id, reply):
    """
    Save the smart reply to the replies column.
    """
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE emails SET replies = ? WHERE id = ?', (reply, email_id))
    conn.commit()
    conn.close()

def add_replies_column_if_not_exists():
    """
    Add a 'replies' column to the 'emails' table if it doesn't exist.
    """
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(emails)")
    columns = [column[1] for column in cursor.fetchall()]

    if 'replies' not in columns:
        print("Adding 'replies' column to the database...")
        cursor.execute('ALTER TABLE emails ADD COLUMN replies TEXT DEFAULT NULL')

    conn.commit()
    conn.close()

def remove_unwanted_lines(body, unwanted_lines):
    """
    Remove specific unwanted lines (e.g., unsubscribe, signatures).
    """
    lines = body.splitlines()
    cleaned_lines = [line for line in lines if line.strip() not in unwanted_lines]
    return "\n".join(cleaned_lines).strip()

def suggest_smart_replies():
    """
    Generate one smart reply per email and store it.
    """
    add_replies_column_if_not_exists()

    emails = fetch_emails_from_db()
    if not emails:
        print("No emails found that need replies.")
        return

    print(f"Generating smart replies for {len(emails)} emails...")

    unwanted_lines = [
        "Notification settings",
        "Google LLC 1600 Amphitheatre Parkway, Mountain View, CA 94043 USA",
        "This email was sent to you because you indicated that you'd like to receive",
        "Unsubscribe here",
        "Sent by Replit",
        "1001 E Hillsdale Blvd, Suite 400, Foster City, CA 94404",
    ]

    for email in emails:
        email_id = email['id']
        sender = email['sender']
        subject = email['subject']
        body = email['body']
        replies = email['replies']

        if replies:
            print(f"Skipping email {email_id} as it already has a smart reply.")
            continue

        if not body or len(body.split()) < 5:
            print(f"Skipping email {email_id} due to short/empty body.")
            fallback_reply = "Thank you for your email. I will get back to you shortly."
            save_reply_to_db(email_id, fallback_reply)
            continue


        cleaned_body = remove_unwanted_lines(body, unwanted_lines)

        prompt = (
            f"You are replying to an email received by you. Based on the content below, write one appropriate, detailed, and polite reply.\n"
            f"Include thanks or acknowledgment if needed. Clarify any points, respond to questions, or provide next steps.\n\n"
            f"From: {sender}\n"
            f"Subject: {subject}\n"
            f"Body:\n{cleaned_body}\n\n"
            f"Reply:"
        )

        try:
            result = subprocess.run(
                ["ollama", "run", "llama3.2:1b", prompt],
                capture_output=True,
                text=True,
                check=True,
                encoding='utf-8',
                timeout=30
            )

            reply = result.stdout.strip()
            if not reply:
                reply = "Thank you for your message. I will get back to you shortly."
                print(f"Empty reply generated for email {email_id}, using fallback.")

            save_reply_to_db(email_id, reply)
            print(f"Reply saved for email {email_id}.")

        except subprocess.TimeoutExpired:
            print(f"Timeout while generating reply for email {email_id}")
        except subprocess.CalledProcessError as e:
            print(f"LLM execution error for email {email_id}: {e.stderr}")
        except Exception as e:
            print(f"Unexpected error for email {email_id}: {e}")

    print("Smart replies complete.")



if __name__ == "__main__":
    suggest_smart_replies()
