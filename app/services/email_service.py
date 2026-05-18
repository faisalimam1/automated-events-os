"""
email_service.py
----------------
Automated email notifications for all team/submission lifecycle events.

Triggered by:
  1. send_team_registered_email   → team submits for review
  2. send_team_status_email       → admin approves/rejects
  3. send_admin_feedback_email    → admin sends comment
  4. send_submission_received_email → project submitted
  5. send_results_email           → admin announces results (called manually)

All functions degrade gracefully — SMTP failure never crashes the pipeline.
Configure SMTP in .env (see .env.example).
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from app.models.team import Team, TeamMember

load_dotenv()


def _send(to_emails: list[str], subject: str, body: str) -> None:
    """Send email to multiple recipients. Fails silently if SMTP not configured."""
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")

    if not smtp_user or not smtp_password:
        print(f"[Email] (SMTP not configured)")
        print(f"[Email] TO: {', '.join(to_emails)}")
        print(f"[Email] SUBJECT: {subject}")
        return

    try:
        msg = MIMEMultipart()
        msg["From"] = smtp_user
        msg["To"] = ", ".join(to_emails)
        msg["Subject"] = f"[Girl Geeks 2026] {subject}"
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, to_emails, msg.as_string())
        print(f"[Email] Sent '{subject}' to {len(to_emails)} recipient(s)")
    except Exception as e:
        print(f"[Email] Failed: {e}")


def send_team_registered_email(team: Team, members: list[TeamMember]) -> None:
    emails = [m.email for m in members]
    body = f"""Hi Team {team.team_name}!

Your team registration for Girl Geeks 2026 has been received and is pending admin review.

Team: {team.team_name}
Members: {len(members)}
Status: Pending Review

You will receive another email once your registration is approved.
Keep an eye on your dashboard for updates.

Good luck!
Girl Geeks Team"""
    _send(emails, f"Team Registration Received — {team.team_name}", body)


def send_team_status_email(team: Team, members: list[TeamMember], status: str, feedback: str | None) -> None:
    emails = [m.email for m in members]
    if status == "approved":
        body = f"""Hi Team {team.team_name}!

Great news — your team registration has been APPROVED! 🎉

You can now log in to your dashboard and submit your project.

{f'Admin note: {feedback}' if feedback else ''}

Girl Geeks Team"""
        _send(emails, f"Team Approved — {team.team_name}", body)
    else:
        body = f"""Hi Team {team.team_name},

Unfortunately your team registration was not approved.

{f'Reason: {feedback}' if feedback else 'Please contact the organizers for more information.'}

You may contact us to resolve this.

Girl Geeks Team"""
        _send(emails, f"Team Registration Update — {team.team_name}", body)


def send_admin_feedback_email(team: Team, members: list[TeamMember], feedback: str) -> None:
    emails = [m.email for m in members]
    body = f"""Hi Team {team.team_name},

You have received feedback from the Girl Geeks admin:

"{feedback}"

Please log in to your dashboard to review and take action.

Girl Geeks Team"""
    _send(emails, f"Feedback from Admin — {team.team_name}", body)


def send_submission_received_email(team_name: str, emails: list[str], submission_id: int) -> None:
    body = f"""Hi Team {team_name}!

Your project submission (ID: #{submission_id}) has been received successfully.

Our AI evaluation system will process your submission automatically.
You can track the status on your dashboard.

Girl Geeks Team"""
    _send(emails, f"Submission Received — {team_name}", body)


def send_password_reset_email(to_email: str, token: str) -> None:
    from app.core.config import settings
    link = f"{settings.APP_BASE_URL}/reset-password?token={token}"
    body = f"""You requested a password reset for your Girl Geeks account.

Open this link within {settings.PASSWORD_RESET_TTL_MINUTES} minutes to set a new password:

{link}

If you didn't request this, you can ignore this email — nothing will change.

Girl Geeks Team"""
    _send([to_email], "Password Reset", body)


def send_verify_email(to_email: str, token: str) -> None:
    from app.core.config import settings
    link = f"{settings.APP_BASE_URL}/verify-email?token={token}"
    body = f"""Welcome to Girl Geeks!

Please confirm your email address by opening this link within {settings.EMAIL_VERIFY_TTL_HOURS} hours:

{link}

Girl Geeks Team"""
    _send([to_email], "Confirm your email", body)


def send_mentor_invite_email(to_email: str, team_name: str, project_title: str | None) -> None:
    body = f"""You've been matched as a potential mentor for team "{team_name}".

Project: {project_title or '(no title yet)'}

Open your dashboard to claim or decline this match.

Girl Geeks Team"""
    _send([to_email], f"Mentor match — {team_name}", body)


def send_participant_feedback_email(team_name: str, emails: list[str], summary: str, dashboard_link: str) -> None:
    body = f"""Hi Team {team_name},

Your evaluation is ready! Here is a quick summary:

{summary}

For the full per-criterion breakdown and judge notes, open your dashboard:
{dashboard_link}

We hope this helps you grow.

Girl Geeks Team"""
    _send(emails, f"Your Girl Geeks Evaluation — {team_name}", body)


def send_results_email(team_name: str, emails: list[str], score: float, message: str) -> None:
    body = f"""Hi Team {team_name},

The Girl Geeks 2026 results have been announced!

Your Score: {score}/100

{message}

Thank you for participating. We hope to see you at Girl Geeks 2027!

Girl Geeks Team"""
    _send(emails, f"Girl Geeks 2026 Results — {team_name}", body)
