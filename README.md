# JobTrack 2.0 – Smart Job Application Tracking System

**JobTrack 2.0** is a web-based job application tracking system developed using Python and Flask. It helps users organize their job applications, monitor application statuses, schedule interviews, and review recruitment-related emails through optional Gmail integration.

The application uses SQLite for data storage and provides a simple interface for managing the job search process.

## Features

- **User Authentication:** Register and log in securely with password hashing.
- **Dashboard:** View total applications, application status summaries, recent applications, and upcoming interviews.
- **Job Application Management:** Add, edit, delete, and manage job applications.
- **Application Status Tracking:** Track statuses such as Applied, Assessment, Interview, Selected, and Rejected.
- **Search and Filter:** Find applications by company, job role, and application status.
- **Interview Management:** Schedule interviews and maintain interview details.
- **Status History:** Maintain a record of application status changes.
- **CSV Export:** Export application records for future reference.
- **Gmail Integration:** Connect Gmail using Google OAuth 2.0 with read-only access.
- **Email Status Detection:** Identify possible recruitment updates using predefined keywords.
- **Manual Email Review:** Review detected email suggestions before making changes to application records.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| HTML5 | Webpage structure |
| CSS3 | Styling |
| Bootstrap 5 | Responsive interface |
| Gmail API | Email integration |
| Google OAuth 2.0 | Gmail authentication |

## Project Structure

```text
JobTrack/
│
├── app.py
├── database.py
├── gmail_service.py
├── email_parser.py
├── requirements.txt
├── .env.example
├── README.md
├── CODE_EXPLANATION.md
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── register.html
│   ├── login.html
│   ├── dashboard.html
│   ├── applications.html
│   ├── application_form.html
│   ├── interviews.html
│   ├── gmail_settings.html
│   └── review_emails.html
│
└── static/
    └── style.css
```

## Installation and Setup

### Prerequisites

- Python 3.11
- Visual Studio Code
- Git (optional)

### Step 1: Clone the repository

```bash
git clone https://github.com/shreyadhane20/JobTrack.git
```

### Step 2: Open the project folder

```bash
cd JobTrack
```

### Step 3: Create a virtual environment

```bash
py -3.11 -m venv .venv
```

### Step 4: Activate the virtual environment

For Windows PowerShell:

```bash
.venv\Scripts\Activate
```

### Step 5: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Configure environment variables

Copy `.env.example` and rename the copy to `.env`.

Add your configuration:

```env
SECRET_KEY=your-long-random-secret-key
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
```

Gmail credentials are optional if you only want to use the manual job-tracking features.

### Step 7: Run the application

```bash
python app.py
```

### Step 8: Open in your browser

```text
http://127.0.0.1:5000
```

Register an account and start managing your job applications.

## Gmail API Configuration

Gmail integration is optional.

To enable it:

1. Create a project in Google Cloud Console.
2. Enable the Gmail API.
3. Configure the OAuth consent screen.
4. Create an OAuth 2.0 Client ID for a Web Application.
5. Add this authorized redirect URI:

```text
http://127.0.0.1:5000/gmail/callback
```

6. Add your Google Client ID and Client Secret to `.env`.
7. Restart the Flask application.
8. Log in and connect your Gmail account from Gmail Settings.

The application requests Gmail read-only permission. Recruitment-related emails are analyzed using predefined keywords, and detected updates are presented for manual review.

## Database

JobTrack uses SQLite and automatically creates its database (`jobtrack.db`) when the application initializes.

The database contains tables for:

- Users
- Applications
- Interviews
- Status History
- Processed Emails
- Gmail Accounts

## Security and Limitations

This project is currently a local learning MVP and is not production-ready.

- Set a strong Flask secret key.
- Never upload `.env`, database files, or OAuth tokens to GitHub.
- Gmail OAuth tokens are currently stored in SQLite without encryption.
- CSRF protection and additional production security measures should be implemented before deployment.
- Email status detection uses keyword matching and may not always identify the correct status.
- All detected email updates require manual review.
- Google may require additional verification for public applications using Gmail restricted scopes.

**Important:** Run this application locally. Do not expose the Flask development server publicly.

## Future Enhancements

- Automated job application reminders.
- Advanced application analytics and visual reports.
- Improved email classification.
- Resume and job description management.
- Interview preparation and tracking.
- Secure encrypted OAuth token storage.
- Deployment with production-grade security.

## Author

**Shreya Dhane**

B.Sc. Artificial Intelligence and Machine Learning

GitHub: [shreyadhane20](https://github.com/shreyadhane20)

---

*JobTrack 2.0 – Organize your applications. Track your progress. Manage your career.*
