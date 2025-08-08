# complexe_scolaire/wsgi.py

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'complexe_scolaire.settings')

application = get_wsgi_application()