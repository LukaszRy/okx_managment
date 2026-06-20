#!/bin/bash
# Backup PostgreSQL database daily

BACKUP_DIR="/backups"
DB_USER="okx_user"
DB_NAME="okx_tracker"
DB_HOST="postgres"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/okx_tracker_$TIMESTAMP.sql"

mkdir -p $BACKUP_DIR

pg_dump -h $DB_HOST -U $DB_USER -d $DB_NAME > $BACKUP_FILE

echo "Backup completed: $BACKUP_FILE"

# Keep only last 7 backups
find $BACKUP_DIR -name "okx_tracker_*.sql" -mtime +7 -delete
