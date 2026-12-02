@echo off
if "%1"=="run" (
    if "%2"=="dev" (
        echo Starting Flask Development Server...
        python app.py
        exit /b %ERRORLEVEL%
    )
    if "%2"=="test" (
        python test_app.py
        exit /b %ERRORLEVEL%
    )
)
python app.py
