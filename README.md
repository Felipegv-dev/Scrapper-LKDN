# Scrapper-LKDN

API REST para extraer datos públicos de perfiles de empresas en LinkedIn utilizando la Voyager API.

## Requisitos

- Python 3.10+
- Cookie `li_at` de una sesión activa de LinkedIn

## Instalación

```bash
pip install -r requirements.txt
```

## Configuración

Crear un archivo `.env` en la raíz del proyecto:

```
LINKEDIN_COOKIE=tu_cookie_li_at_aqui
```

Para obtener la cookie `li_at`:
1. Iniciá sesión en LinkedIn desde el navegador
2. Abrí las DevTools (F12) > Application > Cookies > `linkedin.com`
3. Copiá el valor de la cookie `li_at`

## Uso

Iniciar el servidor:

```bash
uvicorn main:app --reload
```

### Endpoint

**POST** `/scrape-company`

```json
{
  "url": "https://www.linkedin.com/company/google/"
}
```

### Respuesta

```json
{
  "name": "Google",
  "description": "...",
  "industry": "Technology, Information and Internet",
  "website": "https://about.google/",
  "headquarters": "Mountain View, California, US",
  "employee_count_range": "10001+",
  "staff_count": 182000,
  "founded_year": 1998,
  "specialities": ["search", "ads", "..."],
  "logo_url": "https://...",
  "cover_image_url": "https://...",
  "follower_count": 33000000,
  "company_type": "Public Company",
  "universal_name": "google",
  "url": "https://www.linkedin.com/company/google/"
}
```

### Códigos de error

| Código | Descripción |
|--------|-------------|
| 400    | URL inválida o error de conexión |
| 401    | Cookie `li_at` inválida o expirada |
| 404    | Empresa no encontrada |
| 500    | Error interno del servidor |

## Documentación interactiva

Con el servidor corriendo, accedé a la documentación Swagger en:

```
http://localhost:8000/docs
```
