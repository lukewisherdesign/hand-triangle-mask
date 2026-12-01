@echo off
setlocal
set "AFIT_BLENDER="
for /f "delims=" %%B in ('where blender.exe 2^>nul') do set "AFIT_BLENDER=%%B"
if not defined AFIT_BLENDER for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender 5.*") do if exist "%%~D\blender.exe" set "AFIT_BLENDER=%%~D\blender.exe"
if not defined AFIT_BLENDER (
 echo Blender 5.3 or newer was not found.
 echo Install it from https://www.blender.org/download/ and try again.
 pause
 exit /b 1
)
if not exist "%~dp0hand_mask_face_fit.blend" (
 echo hand_mask_face_fit.blend is missing from this folder.
 echo It is in the release zip, not in the Git repository. Extract the whole zip first.
 pause
 exit /b 1
)
start "Hand mask face fit viewer" "%AFIT_BLENDER%" "%~dp0hand_mask_face_fit.blend" --python "%~dp0fit_viewer_panel.py"
