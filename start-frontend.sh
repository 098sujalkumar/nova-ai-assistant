#!/bin/zsh
set -e
cd "$(dirname "$0")/frontend"
if [ ! -d node_modules ]; then
  npm install
fi
echo "Starting frontend at http://localhost:3000"
npm run dev
