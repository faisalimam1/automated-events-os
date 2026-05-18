from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.models.content_models import EventInput, ContentOutput
from app.services.flyer_service import generate_flyer

router = APIRouter()


class FlyerRequest(BaseModel):
    event: EventInput
    content: ContentOutput


@router.post("/generate-flyer", response_class=HTMLResponse)
def generate_flyer_endpoint(request: FlyerRequest):
    """
    Generate an HTML event flyer.

    Accepts event details + AI-generated content.
    Returns a rendered HTML flyer and saves it to data/flyers/.
    """
    try:
        html, saved_path = generate_flyer(request.event, request.content)
        return HTMLResponse(content=html, status_code=200)
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Flyer generation failed: {str(e)}")
