# gmail_setup.py

import os
import base64
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# Define the Gmail API scopes (permissions)
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']  # Read-only access to emails

def authenticate_gmail():
    """
    Authenticate and authorize access to Gmail API.
    Returns a Gmail service object if successful.
    """
    creds = None

    # Check if token.json exists (stores user's access and refresh tokens)
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    # If no valid credentials are available, prompt the user to log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing expired credentials...")
            creds.refresh(Request())
        else:
            print("No valid credentials found. Initiating OAuth flow...")
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)  # Open browser for login

        # Save the credentials for future use
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    # Build the Gmail service object
    service = build('gmail', 'v1', credentials=creds)
    return service


def test_gmail_connection():
    """
    Test the Gmail API connection by fetching the user's email address.
    """
    try:
        service = authenticate_gmail()
        profile = service.users().getProfile(userId='me').execute()
        print(f"Successfully connected to Gmail! Logged in as: {profile['emailAddress']}")
    except Exception as e:
        print(f"Error connecting to Gmail: {e}")


if __name__ == "__main__":
    # Run the test connection function
    test_gmail_connection()