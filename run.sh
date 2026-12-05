sleep 1 && curl -s -o /dev/null -w "HTML:%{http_code}\n" http://127.0.0.1:3000 && curl -s -X POST -H "Content-Type: application/json" -d '{}' -w "\nAPI:%{http_code}\n" http://127.0.0.1:3000/api/chat/stream
PYTHONPATH=. python3 -m pip install --quiet jsonschema==4.23.0 && PYTHONPATH=. make gate
