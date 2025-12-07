import sqlite3
import subprocess
import re


def extract_keywords_from_response(response):
    """
    Extracts all keywords wrapped in <...> from the model response.
    """
    return re.findall(r"<(.*?)>", response)


def parse_query_with_qwen(query):
    """
    Use Qwen to parse the natural language query and extract keywords.alos 
    Returns a list of keywords wrapped in < >.
    """
    prompt = f"""
    Extract relevant keywords from the following query, including both exact terms and contextually related keywords.
    - Do NOT explain the output.
    - Only return keywords wrapped in angle brackets like <keyword>.
    - Avoid duplicating words or including unnecessary phrases.
    Query: {query}
    """


    result = subprocess.run(
        ["ollama", "run", "llama3.2:1b", prompt],
        capture_output=True,
        text=True,
        encoding='utf-8',
        check=True
    )

    response = result.stdout.strip()
    print(f"Qwen Response: {response}")

    # Extract keywords from tags like <keyword>
    keywords = extract_keywords_from_response(response)
    print(f"Extracted Keywords: {keywords}")
    return keywords


def search_emails(keywords):
    """
    Search for emails in the SQLite database based on the extracted keywords.
    Returns a list of matching emails.
    """
    conn = sqlite3.connect('database/emails.db')
    cursor = conn.cursor()

    # Build the SQL query dynamically
    conditions = " OR ".join([f"(subject LIKE ? OR body LIKE ? OR sender LIKE ?)" for _ in keywords])
    query = f"SELECT id, sender, subject, date FROM emails WHERE {conditions}"

    # Prepare the parameters for the query
    params = [f"%{keyword}%" for keyword in keywords for _ in range(3)]

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    return [{'id': row[0], 'sender': row[1], 'subject': row[2], 'date': row[3]} for row in rows]


def main():
    """
    Main function to perform natural language search for emails.
    """
    print("Welcome to the Email Search Assistant!")
    query = input("Enter your search query (e.g., 'Find invoices from March'): ")

    try:
        # Parse the query using Qwen
        keywords = parse_query_with_qwen(query)

        if not keywords:
            print("No keywords found in the query. Please try again.")
            return

        print(f"Searching for emails with keywords: {', '.join(keywords)}")

        # Search for emails in the database
        results = search_emails(keywords)

        if not results:
            print("No matching emails found.")
        else:
            print(f"Found {len(results)} matching email(s):")
            for email in results:
                print(f"- ID: {email['id']}, Sender: {email['sender']}, Subject: {email['subject']}, Date: {email['date']}")

    except Exception as e:
        print(f"Error during search: {e}")


if __name__ == "__main__":
    main()
