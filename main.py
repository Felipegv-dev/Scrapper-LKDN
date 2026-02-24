import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl

from scraper import scrape_company

load_dotenv()

app = FastAPI(title="LinkedIn Company Scraper", version="1.0.0")

LINKEDIN_COOKIE = os.getenv("LINKEDIN_COOKIE", "")


class ScrapeRequest(BaseModel):
    url: HttpUrl

    model_config = {"json_schema_extra": {"examples": [{"url": "https://www.linkedin.com/company/google/"}]}}


class CompanyResponse(BaseModel):
    name: str | None = None
    description: str | None = None
    industry: str | None = None
    website: str | None = None
    headquarters: str | None = None
    employee_count_range: str | None = None
    staff_count: int | None = None
    founded_year: int | None = None
    specialities: list[str] = []
    logo_url: str | None = None
    cover_image_url: str | None = None
    follower_count: int | None = None
    company_type: str | None = None
    universal_name: str | None = None
    url: str | None = None


@app.post("/scrape-company", response_model=CompanyResponse)
def scrape_company_endpoint(body: ScrapeRequest):
    if not LINKEDIN_COOKIE or LINKEDIN_COOKIE == "tu_cookie_li_at_aqui":
        raise HTTPException(status_code=500, detail="Cookie li_at no configurada. Editá el archivo .env.")

    url = str(body.url)
    if "linkedin.com/company/" not in url:
        raise HTTPException(status_code=400, detail="La URL debe ser un perfil de empresa de LinkedIn.")

    try:
        data = scrape_company(url, LINKEDIN_COOKIE)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al scrapear: {e}")

    return data
