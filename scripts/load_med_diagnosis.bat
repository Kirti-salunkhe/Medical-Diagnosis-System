@echo off
REM load_med_diagnosis.bat - Seeds SQLite and loads Neo4j
REM Usage: load_med_diagnosis.bat [--reseed]

cd /d %~dp0\..\backend

echo === Step 1: Seed SQLite clinical warehouse ===
python use_cases\med_diagnosis\ingestion\seed.py
if %errorlevel% neq 0 (echo FAILED: seed.py && exit /b 1)

echo === Step 2: Harvest schema to harvested.json ===
python use_cases\med_diagnosis\ingestion\harvest.py
if %errorlevel% neq 0 (echo FAILED: harvest.py && exit /b 1)

echo === Step 3: Load Neo4j knowledge graph ===
if "%1"=="--reseed" (
  python use_cases\med_diagnosis\ingestion\load.py --reseed
) else (
  python use_cases\med_diagnosis\ingestion\load.py
)

echo === Done! ===
