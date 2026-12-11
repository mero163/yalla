@echo off
cd /d "%~dp0"
echo === Upload this folder to GitHub ===
echo.

gh auth status >nul 2>&1
if errorlevel 1 (
  echo Step 1: log in to GitHub. A browser page will open: https://github.com/login/device
  echo Type the code shown below into that page, then press Authorize.
  gh auth login --web --git-protocol https
  if errorlevel 1 goto fail
)

gh auth setup-git
for /f %%u in ('gh api user -q .login') do set GHUSER=%%u
echo Logged in as %GHUSER%
echo.

git remote get-url origin >nul 2>&1
if errorlevel 1 (
  echo Step 2: create the repository yalla-compiler and upload the files...
  gh repo create yalla-compiler --public --source . --remote origin --push
  if errorlevel 1 goto fail
) else (
  echo Step 2: upload the latest changes...
  git push -u origin main
  if errorlevel 1 goto fail
)
echo.
for /f %%r in ('git remote get-url origin') do set REPO=%%r
echo Done. Your project on GitHub:  %REPO%
echo.
pause
exit /b 0

:fail
echo.
echo Something went wrong. Send a screenshot of this window.
pause
exit /b 1
