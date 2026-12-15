from .base import *  # noqa

DEBUG = True
SECRET_KEY = SECRET_KEY or "clave-solo-para-desarrollo-local-no-usar-en-produccion"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", "testserver"]
