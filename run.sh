mkdir -p output &&
docker run --rm --env-file .env -e PYTHONUNBUFFERED=1 -v "$(pwd):/app" stock-bot 2>&1 | tee output/bot.log