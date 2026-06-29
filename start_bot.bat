@echo off
cd /d "C:\1111\Normativlarim Ne`matullo\music_bot"
call .\venv\Scripts\activate
python bot.py > bot_error.log 2>&1
echo "Tugadi"
