# syntax=docker/dockerfile:1
# Image OCI de développement MiniShop. Compatible Docker et Podman/Buildah.
# L'application n'a aucune dépendance Composer à embarquer à l'exécution.
FROM php:8.3-apache-bookworm

LABEL org.opencontainers.image.title="MiniShop" \
      org.opencontainers.image.description="Maquette e-commerce PHP/MariaDB de la SAE S302" \
      org.opencontainers.image.source="https://github.com/jojo8356/SAE-302"

# Extensions nécessaires au pilote SQL par défaut et à l'application.
# --no-install-recommends et la suppression des listes APT limitent la taille
# de l'image sans ajouter d'outils de développement inutiles au runtime.
# libicu-dev est requis par intl ; libonig-dev fournit Oniguruma à mbstring.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libicu-dev libonig-dev \
    && docker-php-ext-install -j"$(nproc)" intl mbstring pdo_mysql \
    && a2enmod headers rewrite \
    && rm -rf /var/lib/apt/lists/*

# Apache n'expose que public/. Les sources PHP, SQL et données restent hors du
# DocumentRoot, conformément à l'architecture du projet.
COPY docker/apache-vhost.conf /etc/apache2/sites-available/000-default.conf

WORKDIR /var/www/html
COPY --chown=www-data:www-data app/ ./app/
COPY --chown=www-data:www-data data/ ./data/
COPY --chown=www-data:www-data public/ ./public/

# Les journaux applicatifs sont persistés dans un volume nommé par compose.
# Le script d'entrée réapplique le propriétaire après le montage du volume,
# avec Docker comme avec Podman rootless.
RUN mkdir -p /var/www/html/var/log \
    && chown -R www-data:www-data /var/www/html/var
COPY docker/entrypoint.sh /usr/local/bin/minishop-entrypoint
RUN chmod 0755 /usr/local/bin/minishop-entrypoint

EXPOSE 80

ENTRYPOINT ["/usr/local/bin/minishop-entrypoint"]
CMD ["apache2-foreground"]
