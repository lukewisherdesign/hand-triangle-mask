@echo off
setlocal
rem Runs the headless checks on viewer\hand_mask_face_fit.blend. Nothing is saved. Takes about two minutes.
set "AFIT_BLENDER="
for /f "delims=" %%B in ('where blender.exe 2^>nul') do set "AFIT_BLENDER=%%B"
if not defined AFIT_BLENDER for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender 5.*") do if exist "%%~D\blender.exe" set "AFIT_BLENDER=%%~D\blender.exe"
if not defined AFIT_BLENDER (
 echo Blender 5.3 or newer was not found.
 pause
 exit /b 1
)
if not exist "%~dp0..\viewer\hand_mask_face_fit.blend" (
 echo viewer\hand_mask_face_fit.blend is missing. It comes from the release zip, not from the Git repository.
 pause
 exit /b 1
)
"%AFIT_BLENDER%" -b "%~dp0..\viewer\hand_mask_face_fit.blend" --python-exit-code 1 --python "%~dp0test_all.py" -- "%~dp0..\viewer\fit_viewer_panel.py" > "%~dp0last_run.log" 2>&1
set "RESULT=%ERRORLEVEL%"
findstr /b /c:"PASS" /c:"FAIL" /c:"===" /c:"Traceback" "%~dp0last_run.log"
echo.
if "%RESULT%"=="0" (echo ALL CHECKS PASSED) else (echo SOME CHECKS FAILED - see tests\last_run.log)
if not "%1"=="nopause" pause
exit /b %RESULT%
