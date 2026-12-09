# MechaCut — deterministic data transforms (chart, reshape, validate)
# Railway-ready image: binds 0.0.0.0:$PORT, trusts the platform proxy for
# real client IPs (Cloudflare -> Railway -> uvicorn --proxy-headers).
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py chart.py reshape.py repair.py tables.py edits.py dates.py numfmt.py units.py money.py settlementkit.py cliffkit.py payscalekit.py spell.py identity.py checkers.py context.py uax29.py uax29_data.py mdrender.py htmltext.py check.py extract.py rules.py micro.py claimsweep.py edtfkit.py chi2kit.py benfordkit.py spdxkit.py cvsskit.py juliankit.py computuskit.py mayakit.py pep440kit.py archikit.py energykit.py eekit.py fxkit.py serieskit.py vatkit.py meankit.py seatskit.py ttutckit.py roundkit.py traffickit.py standingskit.py geokit.py celestekit.py doikit.py xbrlkit.py rawunitskit.py refskit.py foiakit.py eth.py ethabi.py routing.py payments.py intake.py verdict.py redlines.py cache.py geo.py leakkit.py chainkit.py taxid.py addrkit.py timekit.py holidays.py icskit.py amortize.py creditlaw.py pricelaw.py pdftext.py auditor.py sayings.py rates.py pngkit.py certkit.py urlkit.py reldate.py moneykit.py formatkit.py discountkit.py calckit.py scalekit.py formulakit.py mecha_scientific.py reflectkit.py recurrkit.py shoeskit.py srikit.py tzambkit.py compkit.py weekkit.py bagkit.py damagekit.py crosskit.py displaykit.py lockkit.py anchorkit.py pointskit.py dimkit.py castkit.py bogokit.py unitpricekit.py modelidkit.py poultrykit.py leftoverskit.py ovenschedulekit.py densitykit.py shipdeadkit.py returndeadkit.py pricedroprefundkit.py retentionkit.py guaranteekit.py voucherkit.py soldeskit.py soldesbekit.py soldeslukit.py xmlkit.py sqlkit.py ficheskit.py digitkit.py webkit.py qrkit.py annuaire.py evalkit.py allowkit.py loopkit.py proposekit.py addparsekit.py registry.py retrykit.py omnibuskit.py mcpauditkit.py mcpsurfacekit.py contexttaxkit.py costdiffkit.py tooltrimkit.py overlapkit.py mclistkit.py bigintkit.py failchankit.py toolcallkit.py paymentduekit.py withdrawalkit.py partialkit.py copycheckkit.py basispointskit.py vatnetkit.py provenancekit.py contact.py routeur.py router_annuaire.json bip39_english.txt tipkit.py SKILL.md SKILL-MINI.md integrity.json ./
COPY catalogue_examples.py ./
COPY data/ ./data/
COPY static/ ./static/
COPY docs/proposals/ ./docs/proposals/
COPY docs/launch/ ./docs/launch/
COPY locales/ ./locales/

ENV PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips \"*\""]
