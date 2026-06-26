#!/bin/bash
set -e

LICENSE_KEY="${1:-$MMDB_LICENSE_KEY}"

if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

if [ -z "$LICENSE_KEY" ]; then
    LICENSE_KEY="$MMDB_LICENSE_KEY"
fi

if [ -z "$LICENSE_KEY" ]; then
    echo "Usage: $0 <maxmind-license-key>"
    echo "Or set MMDB_LICENSE_KEY in .env"
    exit 1
fi

echo "Downloading GeoLite2-City database..."
curl -sL -o GeoLite2-City.tar.gz \
    "https://download.maxmind.com/app/geoip_download?edition_id=GeoLite2-City&license_key=$LICENSE_KEY&suffix=tar.gz"

tar -xzf GeoLite2-City.tar.gz
mv GeoLite2-City_*/GeoLite2-City.mmdb .
rm -rf GeoLite2-City_* GeoLite2-City.tar.gz

echo "Done: GeoLite2-City.mmdb"
