import re
import requests


VOYAGER_API_BASE = "https://www.linkedin.com/voyager/api"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/vnd.linkedin.normalized+json+2.1",
    "Accept-Language": "en-US,en;q=0.9",
    "x-li-lang": "en_US",
    "x-restli-protocol-version": "2.0.0",
    "x-li-page-instance": "urn:li:page:d_flagship3_company",
    "x-li-track": '{"clientVersion":"1.13.8","mpVersion":"1.13.8","osName":"web","timezoneOffset":-3,"deviceFormFactor":"DESKTOP","mpName":"voyager-web"}',
}


def extract_company_slug(url: str) -> str:
    """Extract the company universal name from a LinkedIn company URL."""
    match = re.search(r"linkedin\.com/company/([^/?#]+)", url)
    if not match:
        raise ValueError(f"URL invalida de LinkedIn company: {url}")
    return match.group(1).strip("/")


def scrape_company(url: str, cookie: str) -> dict:
    """Scrape company profile data from LinkedIn using the Voyager API."""
    slug = extract_company_slug(url)

    session = requests.Session()
    session.max_redirects = 3
    session.cookies.set("li_at", cookie, domain=".linkedin.com")
    session.headers["User-Agent"] = HEADERS["User-Agent"]

    # Get JSESSIONID with minimal headers (API headers cause redirect loops)
    session.get("https://www.linkedin.com/", allow_redirects=False)
    csrf_token = session.cookies.get("JSESSIONID", "")
    csrf_token = csrf_token.strip('"')

    # Now set full API headers
    session.headers.update(HEADERS)

    if not csrf_token:
        raise PermissionError("No se pudo obtener CSRF token. Cookie li_at invalida o expirada.")

    session.headers["csrf-token"] = csrf_token

    # Try multiple API endpoints (LinkedIn changes them over time)
    endpoints = [
        f"{VOYAGER_API_BASE}/organization/companies?decorationId=com.linkedin.voyager.deco.organization.web.WebFullCompanyMain-12&q=universalName&universalName={slug}",
        f"{VOYAGER_API_BASE}/organization/companies?decorationId=com.linkedin.voyager.deco.organization.web.WebFullCompanyMain-40&q=universalName&universalName={slug}",
        f"{VOYAGER_API_BASE}/organization/companies?q=universalName&universalName={slug}",
    ]

    resp = None
    for api_url in endpoints:
        resp = session.get(api_url, allow_redirects=False)
        if resp.status_code == 200:
            break

    if resp.status_code == 401:
        raise PermissionError("Cookie li_at invalida o expirada.")
    if resp.status_code == 404:
        raise LookupError(f"Empresa no encontrada: {slug}")
    if resp.status_code in (301, 302, 303, 307, 308):
        raise PermissionError(
            "LinkedIn está redirigiendo las peticiones. "
            "Tu cookie li_at puede estar expirada. Obtené una nueva desde el navegador."
        )
    if resp.status_code == 403:
        raise PermissionError(
            "LinkedIn bloqueó la petición (403 Forbidden). "
            "Tu cookie li_at puede estar expirada o LinkedIn detectó uso automatizado. "
            "Intentá obtener una cookie nueva desde el navegador."
        )
    resp.raise_for_status()

    data = resp.json()
    return _parse_company_data(data, slug)


def _parse_company_data(data: dict, slug: str) -> dict:
    """Parse the Voyager API response into a clean company dict."""
    included = data.get("included", [])

    # Find the main company object by universalName
    company = None
    for item in included:
        if item.get("universalName", "").lower() == slug.lower():
            company = item
            break

    if not company:
        raise LookupError(f"No se encontraron datos para la empresa: {slug}")

    # Build a lookup of all included items by entityUrn for resolving references
    urn_lookup = {item.get("entityUrn"): item for item in included if "entityUrn" in item}

    # Extract logo URL
    logo_url = _extract_image_url(company.get("logo", {}))
    # Extract cover image URL
    cover_url = _extract_image_url(company.get("backgroundCoverImage", {}))

    # Headquarters
    headquarters = company.get("headquarter", {})
    location_parts = []
    if headquarters:
        for field in ["city", "geographicArea", "country"]:
            val = headquarters.get(field, "")
            if val:
                location_parts.append(val)

    # Employee range
    staff_range = company.get("staffCountRange", {})
    staff_start = staff_range.get("start")
    staff_end = staff_range.get("end")
    if staff_start and staff_end:
        employee_range = f"{staff_start}-{staff_end}"
    elif staff_start:
        employee_range = f"{staff_start}+"
    else:
        employee_range = None

    # Industry - resolve from *companyIndustries reference
    industry = None
    industry_urns = company.get("*companyIndustries", [])
    for urn in industry_urns:
        resolved = urn_lookup.get(urn, {})
        industry = resolved.get("localizedName")
        if industry:
            break

    # Follower count - resolve from *followingInfo reference
    follower_count = None
    following_urn = company.get("*followingInfo")
    if following_urn:
        following = urn_lookup.get(following_urn, {})
        follower_count = following.get("followerCount")
    # Fallback: search included for FollowingInfo matching the company
    if follower_count is None:
        company_urn = company.get("entityUrn", "")
        for item in included:
            if "FollowingInfo" in item.get("$type", "") and company_urn in item.get("entityUrn", ""):
                follower_count = item.get("followerCount")
                break

    # Company type
    comp_type = company.get("companyType", {})
    company_type = comp_type.get("localizedName") if isinstance(comp_type, dict) else None

    # Website
    website = company.get("companyPageUrl")
    if not website:
        cta = company.get("callToAction", {})
        website = cta.get("url") if isinstance(cta, dict) else None

    # Founded year
    founded = company.get("foundedOn", {})
    founded_year = founded.get("year") if isinstance(founded, dict) else None

    return {
        "name": company.get("name"),
        "description": company.get("description"),
        "industry": industry,
        "website": website,
        "headquarters": ", ".join(location_parts) if location_parts else None,
        "employee_count_range": employee_range,
        "staff_count": company.get("staffCount"),
        "founded_year": founded_year,
        "specialities": company.get("specialities", []),
        "logo_url": logo_url,
        "cover_image_url": cover_url,
        "follower_count": follower_count,
        "company_type": company_type,
        "universal_name": company.get("universalName", slug),
        "url": f"https://www.linkedin.com/company/{slug}/",
    }


def _extract_image_url(image_data: dict) -> str | None:
    """Extract the highest-resolution image URL from LinkedIn image data."""
    if not image_data:
        return None
    # Try vectorImage format
    vector = image_data.get("image", {}).get("com.linkedin.common.VectorImage", {})
    if not vector:
        vector = image_data.get("com.linkedin.common.VectorImage", {})
    if vector:
        root_url = vector.get("rootUrl", "")
        artifacts = vector.get("artifacts", [])
        if artifacts and root_url:
            # Get the largest artifact
            largest = max(artifacts, key=lambda a: a.get("width", 0))
            return root_url + largest.get("fileIdentifyingUrlPathSegment", "")
    # Try direct URL
    return image_data.get("url")
