@echo off
rem Called by engine_bridge.py, which sets the environment variables.
"%ENGINE_PYTHON%" "%~dp0run_pipeline.py"
exit /b %errorlevel%
