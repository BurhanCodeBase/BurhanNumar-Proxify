#!/usr/bin/env bash
# Re-imports every SARIF report in a directory into DefectDojo.
# "reimport" keeps one test per scanner and closes findings that are fixed,
# so the DefectDojo view always reflects the latest pipeline run.
#
# Usage: DD_URL=... DD_API_KEY=... ./scripts/defectdojo_import.sh <reports-dir>
set -euo pipefail
shopt -s globstar nullglob

: "${DD_URL:?DD_URL is required}"
: "${DD_API_KEY:?DD_API_KEY is required}"
REPORT_DIR="${1:?usage: $0 <reports-dir>}"
PRODUCT="${DD_PRODUCT:-secure-cicd-pipeline}"
PRODUCT_TYPE="${DD_PRODUCT_TYPE:-Demo}"
ENGAGEMENT="${DD_ENGAGEMENT:-CI/CD}"

reports=("$REPORT_DIR"/**/*.sarif)
if [[ ${#reports[@]} -eq 0 ]]; then
  echo "No SARIF reports found in $REPORT_DIR"
  exit 0
fi

for report in "${reports[@]}"; do
  title="$(basename "$report" .sarif)"
  echo "Importing $title ..."
  curl -sS --fail-with-body -X POST "${DD_URL%/}/api/v2/reimport-scan/" \
    -H "Authorization: Token ${DD_API_KEY}" \
    --form-string "scan_type=SARIF" \
    -F "file=@${report}" \
    --form-string "test_title=${title}" \
    --form-string "product_name=${PRODUCT}" \
    --form-string "product_type_name=${PRODUCT_TYPE}" \
    --form-string "engagement_name=${ENGAGEMENT}" \
    --form-string "auto_create_context=true" \
    --form-string "close_old_findings=true" \
    --form-string "deduplication_on_engagement=true" \
    --form-string "minimum_severity=Info" \
    -o /dev/null
done
echo "Imported ${#reports[@]} report(s)."
