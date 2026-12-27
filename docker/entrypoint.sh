#!/bin/sh
# Le volume nommé masque le répertoire créé à la construction. L'image officielle
# PHP/Apache démarre cet entrypoint en root puis Apache sert sous www-data ; on
# rétablit donc le droit d'écriture des journaux après chaque montage de volume.
set -eu

mkdir -p /var/www/html/var/log
chown -R www-data:www-data /var/www/html/var

exec docker-php-entrypoint "$@"
