import os
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

class GMailer:
    SCOPES = ['https://www.googleapis.com/auth/gmail.send']
    TEST_EMAIL = "acaprojects1415@gmail.com"

    def __init__(self, credentials_path):
        """Initialize the GMailer service."""
        self.service = self._authenticate(credentials_path)

    def _authenticate(self, credentials_path):
        """Authenticate and build the Gmail API service."""
        creds = None
        token_path = os.path.join(credentials_path, 'tokens.json')

        # Check if token file exists
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, self.SCOPES)

        # If no valid credentials, let the user authenticate
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    os.path.join(credentials_path, 'credentials.json'),
                    self.SCOPES
                )
                creds = flow.run_local_server(port=8888)

            # Save the credentials for future use
            with open(token_path, 'w') as token_file:
                token_file.write(creds.to_json())

        return build('gmail', 'v1', credentials=creds)

    def send_mail(self, subject, message, recipient):
        """Send an email using the Gmail API."""
        try:
            email_message = self._create_email_message(subject, message, recipient)
            result = self.service.users().messages().send(
                userId="me", body=email_message).execute()
            print(f"Message sent successfully. Message ID: {result['id']}")
        except HttpError as error:
            print(f"An error occurred: {error}")
            raise

    def _create_email_message(self, subject, message, recipient):
        """Create a MIME email message."""
        mime_message = MIMEMultipart()
        mime_message['to'] = recipient
        mime_message['from'] = self.TEST_EMAIL
        mime_message['subject'] = subject
        mime_message.attach(MIMEText(message, 'plain'))

        raw = base64.urlsafe_b64encode(mime_message.as_bytes()).decode()
        return {'raw': raw}
