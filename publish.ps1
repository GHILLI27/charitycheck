Set-Location $PSScriptRoot
git init
git add .
git commit -m "CharityCheck"
git branch -M main
git remote add origin https://github.com/GHILLI27/charitycheck.git
git push -u origin main
