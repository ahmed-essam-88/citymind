#!/usr/bin/env bash
# Final zero-cost audit: searches the source for paid/prohibited services and lists external network calls.
cd "$(dirname "$0")/.."
SRC="--include=*.py --include=*.ts --include=*.tsx --include=*.json --include=*.mjs --include=*.js --include=*.yml --exclude-dir=node_modules --exclude-dir=.next --exclude-dir=.git --exclude=package-lock.json"
echo "== 1. Prohibited / paid dependencies (expect no matches) =="
grep -rniE "firebase|firestore|supabase|openai|anthropic|claude|gemini|google-generativeai|stripe|paypal|mapbox|google\.maps|maps\.googleapis|algolia|sendgrid|mailgun|twilio|cloudinary|s3\.amazonaws|aws-sdk|boto3|auth0|clerk|segment|mixpanel|google-analytics|gtag" $SRC . | grep -v "scripts/audit.sh" || echo "none found"
echo; echo "== 2. External hosts referenced in source =="
grep -rnoE "https?://[a-zA-Z0-9./_-]+" $SRC . | grep -vE "localhost|127\.0\.0\.1|example\.(com|org)|w3\.org|schema|scripts/audit.sh|ollama\.com|github\.com|nextjs\.org|overpass-turbo|openstreetmap\.org/copyright|facebook\.github|reactjs|tailwindcss\.com|vercel\.com" | sort -u
echo; echo "== 3. package licences (frontend) =="
(cd frontend && node -e "const p=require('./package.json');console.log(Object.keys({...p.dependencies}).join(', '))")
