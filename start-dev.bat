@echo off
echo ========================================
echo AI-Driven ETL Platform - Development
echo ========================================
echo.

echo Starting Backend...
start cmd /k "cd backend && python main.py"

timeout /t 3 /nobreak > nul

echo Starting Frontend...
start cmd /k "cd frontend && npm run dev"

echo.
echo ========================================
echo Services Starting:
echo - Backend: http://localhost:8000
echo - Frontend: http://localhost:3000
echo ========================================
