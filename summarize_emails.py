import sqlite3
import subprocess

def fetch_emails_from_db():
    """
    Fetch emails from the SQLite database that have not been summarized yet.
    Returns a list of emails with their IDs, sender, subject, and body.
    """
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()

    # Fetch emails where summary is NULL (not yet summarized)
    cursor.execute('SELECT id, sender, subject, body FROM emails WHERE summary IS NULL')
    rows = cursor.fetchall()

    conn.close()

    return [{'id': row[0], 'sender': row[1], 'subject': row[2], 'body': row[3]} for row in rows]

def save_summary_to_db(email_id, summary):
    """
    Save the summary back to the SQLite database.
    """
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()

    cursor.execute('''
        UPDATE emails
        SET summary = ?
        WHERE id = ?
    ''', (summary, email_id))

    conn.commit()
    conn.close()

def add_summary_column_if_not_exists():
    """
    Add a 'summary' column to the 'emails' table if it doesn't exist.
    """
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(emails)")
    columns = [column[1] for column in cursor.fetchall()]

    if 'summary' not in columns:
        print("Adding 'summary' column to the database...")
        cursor.execute('ALTER TABLE emails ADD COLUMN summary TEXT DEFAULT NULL')

    conn.commit()
    conn.close()

def summarize_emails():
    """
    Summarize emails using Qwen and store the summaries in the database.
    """
    # Add the 'summary' column if it doesn't exist
    add_summary_column_if_not_exists()

    # Fetch emails from the database
    emails = fetch_emails_from_db()

    if not emails:
        print("No emails found in the database.")
        return

    print(f"Summarizing {len(emails)} emails...")

    for email in emails:
        email_id = email['id']
        sender = email['sender']
        subject = email['subject']
        body = email['body']

        

        # Skip empty or very short emails
        if not body or len(body.split()) < 5:
            print(f"Skipping email {email_id} due to short/empty body.")
            summary="Email body is too short or empty."
            save_summary_to_db(email_id, summary)

            continue
        unwanted_lines = [
            "Notification settings",
            "Google LLC 1600 Amphitheatre Parkway, Mountain View, CA 94043 USA",
            "This email was sent to you because you indicated that you'd like to receive",
            "email notifications from Google Classroom. If you don't want to receive",
            "emails like this, you can unsubscribe or change your settings"
            "Sent by Replit",
            "1001 E Hillsdale Blvd, Suite 400, Foster City, CA 94404",
            "Unsubscribe here"        ]


        # Generate summary using Qwen
        try:
            cleaned_body = remove_unwanted_lines(email['body'], unwanted_lines)
            prompt = f"""
            Summarize the following email in 3 to 5 sentences .Mention the sender and give a detailed summary.
            Only return the summary text without anything before and after it.
            Ignore footers, unsubscribe links, or auto-generated text.Simply give the complete summary text in the reply, nothing besides that.
            Email:
            sender: {sender}. subject: {subject}. body: {cleaned_body}
            Summary:
            """

            # Run Qwen locally to get the summary
            result = subprocess.run(
                ["ollama", "run", "llama3.2:1b", prompt],
                capture_output=True,
                encoding='utf-8',
                errors='replace',
                check=True
            )

            # Extract the summary from Qwen's response
            summary = result.stdout.strip()

            # print(f"Summary for email {email_id}: {summary}")

            # Save summary to database
            save_summary_to_db(email_id, summary)

        except Exception as e:
            print(f"Error summarizing email {email_id}: {e}")

def remove_unwanted_lines(body, unwanted_lines):
    """
    Remove specific lines from the email body that match any in the unwanted_lines list.
    Does not remove the entire content after a line — just the exact lines you specify.
    """
    lines = body.splitlines()
    cleaned_lines = [line for line in lines if line.strip() not in unwanted_lines]
    return "\n".join(cleaned_lines).strip()


if __name__ == "__main__":
    # Summarize emails
    summarize_emails()

    print("Done!")
