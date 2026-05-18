"""
sheets_service.py
-----------------
Google Sheets integration — writes team registration data to a spreadsheet.

Called immediately when a team submits for review.

TODO (Phase 9 — Google Integration):
  1. Create a Google Cloud project
  2. Enable Google Sheets API
  3. Create a Service Account + download JSON key
  4. Share your target spreadsheet with the service account email
  5. Set GOOGLE_SERVICE_ACCOUNT_JSON and GOOGLE_SHEETS_SHEET_ID in .env
  6. Uncomment the implementation below and install: pip install google-auth google-api-python-client

Sheet columns:
  Team ID | Team Name | Event | Status | Lead Email |
  Member 1 Name | Member 1 Email | Member 1 USN | Member 1 Gender |
  ... (same for members 2-5) |
  Registered At
"""
import os
from app.models.team import Team, TeamMember


def write_team_to_sheets(team: Team, members: list[TeamMember]) -> None:
    """
    Write team registration data to Google Sheets.
    Currently a no-op stub — see TODO above to implement.
    """
    sheet_id = os.getenv("GOOGLE_SHEETS_SHEET_ID")
    creds_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")

    if not sheet_id or not creds_path:
        print(f"[Sheets] Not configured — logging team {team.id} ({team.team_name}) instead.")
        _log_team(team, members)
        return

    # TODO: Implement using google-api-python-client
    # from googleapiclient.discovery import build
    # from google.oauth2 import service_account
    #
    # creds = service_account.Credentials.from_service_account_file(
    #     creds_path, scopes=["https://www.googleapis.com/auth/spreadsheets"]
    # )
    # service = build("sheets", "v4", credentials=creds)
    # sheet = service.spreadsheets()
    #
    # row = _build_row(team, members)
    # sheet.values().append(
    #     spreadsheetId=sheet_id,
    #     range="Sheet1!A1",
    #     valueInputOption="RAW",
    #     body={"values": [row]},
    # ).execute()
    print(f"[Sheets] TODO: write team {team.id} to sheet {sheet_id}")


def _log_team(team: Team, members: list[TeamMember]) -> None:
    print(f"[Sheets] Team: {team.team_name} | Event ID: {team.event_id} | Members: {len(members)}")
    for m in members:
        print(f"  - {m.name} ({m.email}) | {m.gender} | {m.usn}")


def export_event_evaluations(event_name: str) -> dict:
    """
    Append all evaluations for a given event to the configured spreadsheet.

    If Google Sheets isn't configured, returns a `dry_run` payload with the
    rows that would have been written. Always returns a JSON-friendly dict
    so the calling route doesn't care about config state.
    """
    from sqlmodel import Session, select

    from app.core.config import settings
    from app.core.logging import get_logger
    from app.models.evaluation import EvaluationResult
    from app.models.submission import Submission
    from app.utils.database import engine

    log = get_logger(__name__)

    with Session(engine) as session:
        submissions = session.exec(
            select(Submission).where(Submission.event_name == event_name)
        ).all()
        sub_by_id = {s.id: s for s in submissions}
        evals = session.exec(
            select(EvaluationResult).where(EvaluationResult.submission_id.in_(list(sub_by_id.keys())))
        ).all() if sub_by_id else []

    rows: list[list] = [[
        "Submission ID", "Team", "Event", "Final Score", "AI Total",
        "Innovation", "Problem/Solution", "Technical", "Presentation",
        "Feasibility", "Demo", "Needs Review", "Overall Feedback",
    ]]
    for e in evals:
        s = sub_by_id.get(e.submission_id)
        if not s:
            continue
        rows.append([
            s.id, s.team_name, s.event_name, e.final_score, e.ai_total,
            e.override_innovation or e.ai_innovation,
            e.override_problem_solution_fit or e.ai_problem_solution_fit,
            e.override_technical_depth or e.ai_technical_depth,
            e.override_presentation_clarity or e.ai_presentation_clarity,
            e.override_feasibility_impact or e.ai_feasibility_impact,
            e.override_demo_quality or e.ai_demo_quality,
            "YES" if getattr(e, "needs_review", False) else "",
            (e.overall_feedback or "")[:480],
        ])

    sheet_id = settings.GOOGLE_SHEET_ID
    creds_json = settings.GOOGLE_SERVICE_ACCOUNT_JSON
    if not sheet_id or not creds_json:
        log.info("sheets.export.dry_run", event=event_name, row_count=len(rows) - 1)
        return {"status": "dry_run", "event": event_name, "row_count": len(rows) - 1, "preview": rows[:6]}

    try:
        from googleapiclient.discovery import build
        from google.oauth2 import service_account
    except ImportError:
        return {
            "status": "missing_deps",
            "detail": "pip install google-auth google-api-python-client",
        }

    creds = service_account.Credentials.from_service_account_file(
        creds_json, scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )
    service = build("sheets", "v4", credentials=creds)
    service.spreadsheets().values().append(
        spreadsheetId=sheet_id,
        range="Evaluations!A1",
        valueInputOption="RAW",
        body={"values": rows},
    ).execute()
    return {"status": "ok", "event": event_name, "row_count": len(rows) - 1}


def _build_row(team: Team, members: list[TeamMember]) -> list:
    """Build a flat row for Google Sheets."""
    row = [
        team.id, team.team_name, team.event_id, team.status,
    ]
    for i in range(5):
        if i < len(members):
            m = members[i]
            row += [m.name, m.email, m.phone, m.usn, m.branch, m.semester, m.gender]
        else:
            row += ["", "", "", "", "", "", ""]
    row.append(team.created_at.isoformat() if team.created_at else "")
    return row
