from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa

DEBUG = False
if not SECRET_KEY or len(SECRET_KEY) < 40:
    raise ImproperlyConfigured("Defina SECRET_KEY (mínimo 40 caracteres) en las variables de entorno.")
if not env("DATABASE_URL"):
    raise ImproperlyConfigured("Defina DATABASE_URL (PostgreSQL de Neon) en las variables de entorno.")

# Render define RENDER_EXTERNAL_HOSTNAME automáticamente
_render_host = env("RENDER_EXTERNAL_HOSTNAME")
if _render_host:
    ALLOWED_HOSTS.append(_render_host)
    CSRF_TRUSTED_ORIGINS = [f"https://{_render_host}"] + env_list("CSRF_TRUSTED_ORIGINS")
else:
    CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env("SECURE_SSL_REDIRECT", "1") == "1"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(env("SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

STORAGES["staticfiles"] = {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}

# Archivos multimedia en Cloudinary (opcional). Sin CLOUDINARY_URL se usa el disco local,
# que en Render Free es efímero (se pierde en cada despliegue).
if env("CLOUDINARY_URL"):
    INSTALLED_APPS += ["cloudinary_storage", "cloudinary"]
    STORAGES["default"] = {"BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage"}
