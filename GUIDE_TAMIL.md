# CharityCheck — படிகள் (ஒரு நேரத்தில் ஒன்று)

## 1. Zip-ஐ D:\ -ல் extract செய்யுங்கள் (D:\CharityCheck வர வேண்டும்)

## 2. Studio-வில் deploy
studio.genlayer.com → D:\CharityCheck\contract\charity_check.py load → fresh_seconds = 2592000 → Deploy. Address-ஐ copy செய்யுங்கள்.

## 3. Studio tests (quote குறிகள் இல்லாமல் type செய்யுங்கள்)
A. check → register: NZ, number: CC10769 . பிறகு get_record (NZ, CC10769) → NOT_ACTIVE, Deregistered
B. check → SCOT, SC008783 . get_record → VERIFIED
C. name_matches → SCOT, SC008783, North East Mountain Trust → MATCH
D. name_matches → SCOT, SC008783, North East Trust → MISMATCH
E. check → SCOT, SC999999 → error வர வேண்டும்; get_total இன்னும் 2
F. check → AU, 50169561394 . get_record → VERIFIED, Registered
ஒவ்வொன்றுக்கும் screenshot → D:\CharityCheck\evidence
A அல்லது B-ல் error வந்தால் நிறுத்தி, அந்த transaction log screenshot-ஐ Claude-க்கு அனுப்புங்கள்.

## 4. Website-ல் address (PowerShell; 0x... இடத்தில் உங்கள் address)
Set-Content D:\CharityCheck\charitycheck-site\config.js 'window.CONTRACT_ADDRESS = "0x...";'

## 5. Vercel
cd D:\CharityCheck\charitycheck-site
vercel --prod --yes

## 6. Website test
Connect wallet → Scotland, SC008783, North East Mountain Trust → Check the register now.

## 7. GitHub
github.com/new -ல் GHILLI27 கணக்கில் charitycheck என்ற Public repo (empty) உருவாக்குங்கள். பிறகு:
powershell -ExecutionPolicy Bypass -File D:\CharityCheck\publish.ps1

## 8. Portal-ல் submit
