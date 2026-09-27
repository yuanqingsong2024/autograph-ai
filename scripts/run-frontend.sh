#!/bin/bash
cd /Volumes/software/new-code/autograph.ai/frontend || exit 1
exec npm run dev -- --host 0.0.0.0 --port 8455
