# PDF Organizador Inteligente

Proyecto web para cargar lotes de PDFs **antes del login**, validarlos, clasificarlos y organizarlos automáticamente por año/tipo.

## Flujo principal

1. En la portada (`/`) el usuario sube múltiples PDFs sin autenticarse.
2. El sistema analiza cada archivo y lo organiza en `static/organized/<año>/<tipo>/`.
3. Con login básico, el usuario entra al dashboard para revisar histórico, resumen y filtros.

## Funcionalidades

- Carga masiva de PDFs en la pantalla inicial.
- Login básico configurable vía variables de entorno.
- Validación y análisis automático:
  - firma `%PDF-`,
  - hash SHA256,
  - lectura de texto y páginas,
  - detección de año, tipo y procedencia,
  - observaciones automáticas.
- Persistencia local en SQLite (`data/app.db`).
- Dashboard con métricas por año y tipo + filtros.
- Tarjetas con título resumido y mini preview de PDF.
- UI/UX moderna, limpia y responsive.

## Requisitos

- Python 3.10+

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# incluye cryptography para PDFs cifrados (AES)
```

## Variables de entorno

- `APP_SECRET_KEY` (default: `dev-secret-key`)
- `APP_USERNAME` (default: `admin`)
- `APP_PASSWORD` (default: `admin123`)

## Ejecución

```bash
python app.py
```

## Tests

```bash
pytest -q
```
