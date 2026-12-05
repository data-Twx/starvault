FROM python:3.12-slim-bookworm
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/data
RUN apt-get update && apt-get install -y --no-install-recommends apache2 apache2-dev gcc cron supervisor curl sqlite3 tzdata && rm -rf /var/lib/apt/lists/*
WORKDIR /srv/starvault
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir mod_wsgi && mod_wsgi-express module-config > /etc/apache2/mods-available/wsgi.load && a2enmod wsgi headers deflate expires rewrite remoteip
COPY app/ /srv/starvault/app/
COPY web/ /var/www/starvault/
COPY docker/apache/starvault.conf /etc/apache2/sites-available/starvault.conf
COPY docker/supervisord.conf /etc/supervisor/conf.d/starvault.conf
COPY docker/crontab /etc/cron.d/starvault
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod 755 /entrypoint.sh && chmod 0644 /etc/cron.d/starvault && a2dissite 000-default && a2ensite starvault
EXPOSE 80
ENTRYPOINT ["/entrypoint.sh"]
CMD ["/usr/bin/supervisord", "-n"]
