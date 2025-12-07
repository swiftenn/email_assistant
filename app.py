# app.py
from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from fetch_emails import fetch_and_store_emails
from summarize_emails import summarize_emails as summarize_emails_func
from smart_replies import suggest_smart_replies
from detect_urgency import detect_urgency_and_action, add_flags_columns_if_not_exists
from search_emails import parse_query_with_qwen, search_emails
from gmail_setup import authenticate_gmail




app = Flask(__name__)


# Helper function to fetch emails from the database
def get_emails_from_db():
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, sender, subject, date, body, summary, urgency, action_required, replies FROM emails')
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            'id': row[0],
            'sender': row[1],
            'subject': row[2],
            'date': row[3],
            'body': row[4],
            'summary': row[5],
            'urgency': row[6],
            'action_required': row[7],
            'replies': row[8]
        }
        for row in rows
    ]

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/combined', methods=['GET'])
def combined_view():
    emails = get_emails_from_db()
    return render_template('combined.html', emails=emails, message=request.args.get("message"))

@app.route('/generate-replies', methods=['POST'])
def generate_replies():
    try:
        suggest_smart_replies()
        msg = "Smart replies generated successfully!"
    except Exception as e:
        msg = f"Error generating smart replies: {e}"
    return redirect(url_for('combined_view', message=msg))



@app.route('/summarize-emails', methods=['POST'])
def summarize_combined():
    try:
        summarize_emails_func()
        msg = "Emails summarized successfully!"
    except Exception as e:
        msg = f"Error summarizing emails: {e}"
    return redirect(url_for('combined_view', message=msg))


@app.route('/fetch_emails', methods=['GET', 'POST'])
def fetch_emails():
    message = None
    if request.method == 'POST':
        try:
            count = fetch_and_store_emails()  # Fetch and store emails
            message = f"{count} emails fetched successfully!"
        except Exception as e:
            message = f"Error fetching emails: {e}"
    
    emails = get_emails_from_db()
    return render_template('fetch_emails.html', emails=emails, message=message)

@app.route('/summarize_emails', methods=['GET', 'POST'])
def summarize_emails():
    message = None
    if request.method == 'POST':
        try:
            summarize_emails_func()  # Summarize emails using Qwen
            message = "Emails summarized successfully!"
        except Exception as e:
            message = f"Error summarizing emails: {e}"
    
    emails = get_emails_from_db()
    return render_template('summarize_emails.html', emails=emails, message=message)

@app.route('/smart_replies', methods=['GET', 'POST'])
def smart_replies():
    message = None
    if request.method == 'POST':
        try:
            suggest_smart_replies()  # Generate smart replies using Qwen
            message = "Smart replies generated successfully!"
        except Exception as e:
            message = f"Error generating smart replies: {e}"
    
    emails = get_emails_from_db()
    return render_template('smart_replies.html', emails=emails, message=message)

@app.route('/detect_urgency', methods=['GET', 'POST'])
def detect_urgency():
    message = None
    if request.method == 'POST':
        try:
            detect_urgency_and_action()  # Detect urgency and action items using Qwen
            message = "Urgency and action items detected successfully!"
        except Exception as e:
            message = f"Error detecting urgency: {e}"
    
    emails = get_emails_from_db()
    return render_template('detect_urgency.html', emails=emails, message=message)

@app.route('/search_emails', methods=['GET', 'POST'])
def search_emails_route():
    message = None
    results = []
    if request.method == 'POST':
        try:
            query = request.form.get('query')  # Get the user's search query
            keywords = parse_query_with_qwen(query)  # Parse the query with Qwen
            results = search_emails(keywords)  # Search emails in the database
            message = f"Search results for '{query}'"
        except Exception as e:
            message = f"Error searching emails: {e}"
    
    return render_template('search_emails.html', results=results, message=message)


if __name__ == "__main__":
    from fetch_emails import create_database, fetch_and_store_emails

    try:
        print("🔐 Authenticating Gmail...")
        # This will open the Gmail login flow if needed
        create_database()
        fetch_and_store_emails()
        #add_flags_columns_if_not_exists()  # <--- Add this
        #detect_urgency_and_action()  # <--- Add this

        print("✅ Emails fetched and stored.")
    except Exception as e:
        print(f"❌ Failed during startup: {e}")
        exit(1)
    app.run(debug=True)



