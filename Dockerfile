# MechaCut — deterministic data transforms (chart, reshape, validate)
# Railway-ready image: binds 0.0.0.0:$PORT, trusts the platform proxy for
# real client IPs (Cloudflare -> Railway -> uvicorn --proxy-headers).
# gate-interpreter-patch: 3.13.18
# Pinned by index digest (lot 5 §6): the production build record on
# Davincc77/klickd-ai#650 comment 7666705811 (Railway build log, deploy
# 41d54193-8923-4964-9c3d-7f759f1c2b53, 2026-12-10, FROM line verbatim
# "docker.io/library/python:3.13-slim@sha256:168d3a5d10f2…") and
# re-read 2026-12-13 from the Docker Hub registry API
# (GET /v2/library/python/manifests/3.13.18-slim,
#  docker-content-digest = sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7,
#  OCI image index — the multi-arch index digest, not the amd64
#  manifest). Spec §4.1 line 196: the digest is the pin, the tag is
#  not; the patch follows the build record, which contradicts the
#  spec's 3.13.12 probe (discrepancy reported in the lot-5 PR).
FROM python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

WORKDIR /app
COPY requirements.txt requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock

COPY main.py chart.py reshape.py repair.py tables.py edits.py dates.py numfmt.py units.py money.py settlementkit.py cliffkit.py payscalekit.py spell.py identity.py checkers.py context.py uax29.py uax29_data.py mdrender.py htmltext.py check.py extract.py rules.py micro.py claimsweep.py edtfkit.py chi2kit.py benfordkit.py spdxkit.py cvsskit.py juliankit.py computuskit.py mayakit.py pep440kit.py archikit.py energykit.py eekit.py fxkit.py serieskit.py vatkit.py meankit.py seatskit.py ttutckit.py roundkit.py traffickit.py standingskit.py geokit.py celestekit.py doikit.py xbrlkit.py rawunitskit.py refskit.py foiakit.py eth.py ethabi.py routing.py payments.py intake.py verdict.py redlines.py cache.py geo.py leakkit.py chainkit.py taxid.py addrkit.py timekit.py holidays.py icskit.py amortize.py creditlaw.py pricelaw.py pdftext.py auditor.py sayings.py rates.py pngkit.py certkit.py urlkit.py reldate.py moneykit.py formatkit.py discountkit.py calckit.py scalekit.py formulakit.py mecha_scientific.py reflectkit.py recurrkit.py shoeskit.py srikit.py tzambkit.py compkit.py weekkit.py bagkit.py damagekit.py crosskit.py displaykit.py lockkit.py anchorkit.py pointskit.py dimkit.py castkit.py bogokit.py unitpricekit.py modelidkit.py poultrykit.py leftoverskit.py ovenschedulekit.py densitykit.py shipdeadkit.py returndeadkit.py pricedroprefundkit.py retentionkit.py guaranteekit.py voucherkit.py soldeskit.py soldesbekit.py soldeslukit.py xmlkit.py sqlkit.py ficheskit.py digitkit.py webkit.py qrkit.py annuaire.py evalkit.py allowkit.py loopkit.py proposekit.py addparsekit.py registry.py retrykit.py omnibuskit.py mcpauditkit.py mcpsurfacekit.py contexttaxkit.py costdiffkit.py tooltrimkit.py overlapkit.py mclistkit.py bigintkit.py failchankit.py toolcallkit.py paymentduekit.py withdrawalkit.py partialkit.py copycheckkit.py basispointskit.py vatnetkit.py provenancekit.py mcpcompactkit.py contact.py routeur.py router_annuaire.json bip39_english.txt tipkit.py SKILL.md SKILL-MINI.md integrity.json ./
COPY catalogue_examples.py ./
COPY data/ ./data/
COPY static/ ./static/
COPY docs/proposals/ ./docs/proposals/
COPY docs/launch/ ./docs/launch/
COPY locales/ ./locales/

# lot 7 — the gate in the image (spec 43953ae8 §4.5 mechanism 6,
# line 362). The runner reads these paths relative to /app; they are
# copied at the same relative paths so the image's files hash the
# same bytes as the tree. Nothing else about the service changes:
# the COPY list above, the ENV, the EXPOSE and the CMD are the base
# ones, verbatim.
COPY docs/gate/ ./docs/gate/
COPY .github/workflows/catalogue-examples.yml .github/workflows/catalogue-examples.yml
COPY Dockerfile ./Dockerfile
COPY scripts/gate.py scripts/gate_canary.py scripts/gate_promotion_check.py scripts/gate_canary_green_b.py ./scripts/

# The baked gate hash (§4): computed at build time, from the tree
# being built, by the runner's own gate_version rule — never typed
# by hand, never committed. It lives outside the hashed set
# (/app/gate_baked_version), so baking it cannot move the hash it
# stores (§4 point 3).
RUN python3 -c "import sys; from pathlib import Path; \
sys.path.insert(0, 'scripts'); import gate; \
sys.stdout.write(gate.gate_version(Path('.')) + '\n')" \
> ./gate_baked_version

ENV PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips \"*\""]
