#!/usr/bin/env bash
set -euo pipefail
EXPECTED="$1"
for i in $(seq 1 20); do
  if BODY=$(curl -fsS http://localhost:8000/health 2>/dev/null); then
    if echo "$BODY" | grep -q "\"version\":\"${EXPECTED}\""; then
      echo "Test de fumée réussi (tentative ${i}) : ${BODY}"
      exit 0
    fi
    echo "Version inattendue : ${BODY}"
    exit 1
  fi
  echo "Tentative ${i}/20 : l'application ne répond pas encore"
  sleep 2
done
echo "L'application ne répond pas"
exit 1
