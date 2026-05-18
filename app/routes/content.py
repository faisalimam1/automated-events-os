from fastapi import APIRouter, HTTPException
from app.models.content_models import EventInput, ContentOutput
from app.services.content_agent import generate_event_content

router = APIRouter()


@router.post("/generate-content", response_model=ContentOutput)
def generate_content(event: EventInput):
    """
    Generate AI-powered event content.

    Accepts event details and returns structured marketing content:
    description, email, social post, agenda, and hashtags.
    """
    try:
        result = generate_event_content(event)
        return result
    except EnvironmentError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")
