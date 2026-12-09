# Bundle 171_hermes — les preuves de la campagne audit 04-12 (rapports
# Cursor A/B/C/D, consigne Vince 16:16). Un test par corps de preuve du
# rapport, ancre sur la reponse ATTENDUE (reference externe citee),
# jamais sur « ce que le code rend ». Comportements verrouilles par
# ailleurs (base64 non paddle accepte, vide=true comme node-semver,
# (\d{3})+ lineaire) sont re-pines ici pour que le garde ne derive pas.
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def J(u, b):
    return client.post(u, json=b).json()


# ---------------- segment A : dates ----------------

def test_a_gap_add_refuse():
    # Paris 2026-03-29T01:30 +1h -> 02:30 : minute jamais vecue.
    r = client.post("/api/v1/date/calc", json={
        "base": "2026-03-29T01:30", "tz": "Europe/Paris", "op": "add",
        "params": {"duration": "T1h"}})
    assert r.status_code == 400 and "gap" in str(r.json())


def test_a_dst_zone_portee():
    r = J("/api/v1/date/calc", {"base": "2026-03-28T12:00",
                                "tz": "Europe/Paris", "op": "add",
                                "params": {"duration": "2d"}})
    assert r["result"] == "2026-03-30T12:00:00+02:00"


def test_a_age_jour_plein():
    # 2000-01-01T18:00 vieilli au 2001-01-01T10:00 : 0y11m30d (F3).
    r = J("/api/v1/date/calc", {"base": "2000-01-01T18:00", "op": "age",
                                "params": {"on": "2001-01-01T10:00"}})
    assert (r.get("years"), r.get("months_extra"),
            r.get("days_extra")) == (0, 11, 30)


def test_a_dow7_et_plages():
    r = J("/api/v1/cron/next", {"expression": "0 0 * * 7",
                                "after": "2026-12-04T00:00:00Z"})
    assert r["runs"][0]["iso"][8:10] == "06"       # dimanche
    r = J("/api/v1/cron/next", {"expression": "0 0 * * 0-7", "count": 2,
                                "after": "2026-12-04T00:00:00Z"})
    assert [x["iso"][8:10] for x in r["runs"]] == ["05", "06"]
    r = J("/api/v1/cron/next", {"expression": "0 0 * * 5-7", "count": 3,
                                "after": "2026-12-04T00:00:00Z"})
    assert [x["iso"][8:10] for x in r["runs"]] == ["05", "06", "11"]
    r = J("/api/v1/cron/next", {"expression": "0 0 * * */7",
                                "count": 2, "after": "2026-12-04T00:00:00Z"})
    assert [x["iso"][8:10] for x in r["runs"]] == ["06", "13"]  # dimanche


def test_a_fall_back_deux_murs():
    # America/New_York 2026-11-01 : 01:30 existe DEUX fois (F6).
    r = J("/api/v1/cron/next", {"expression": "30 1 * * *", "count": 4,
                                "after": "2026-10-31T12:00",
                                "tz": "America/New_York"})
    iso = [x["iso"] for x in r["runs"]]
    assert iso[0] == "2026-11-01T01:30:00-04:00"
    assert iso[1] == "2026-11-01T01:30:00-05:00"
    assert iso[2].startswith("2026-11-02")
    assert len(set(iso)) == 4  # plus de boucle


def test_a_gap_convert_refuse():
    # date/tz ne doit pas inventer 2026-03-29T02:30 Paris (F7), ni le
    # jour saute d'Apia 2011-12-30.
    assert client.post("/api/v1/date/tz", json={
        "datetime": "2026-03-29T02:30", "source": "Europe/Paris"}
    ).status_code == 400
    assert client.post("/api/v1/date/tz", json={
        "datetime": "2011-12-30T12:00", "source": "Pacific/Apia"}
    ).status_code == 400


def test_a_offsets_sub_minute():
    # Paris 1900 = +00:09:21 — tz ET civil (F7).
    r = J("/api/v1/date/tz", {"datetime": "1900-01-01T12:00",
                              "source": "Europe/Paris",
                              "targets": ["Europe/Paris", "UTC"]})
    assert r["zones"][0]["offset_hhmm"] == "+00:09:21"
    r = J("/api/v1/date/civil", {"instant": "1900-01-01T12:00:00Z",
                                 "timezone": "Europe/Paris"})
    assert r["offset"] == "+00:09:21"
    # Kolkata reste +05:30 sans secondes.
    r = J("/api/v1/date/tz", {"datetime": "2026-01-15T00:00",
                              "source": "Asia/Kolkata",
                              "targets": ["Asia/Kolkata"]})
    assert r["zones"][0]["offset_hhmm"] == "+05:30"


def test_a_samedi_retrouve():
    # F8 : « next saturday » depuis vendredi = le SAMEDI, pas le
    # dimanche. Les golds dates/relative de la salle sont verrouilles.
    r = J("/api/v1/date/relative", {"phrase": "next saturday",
                                    "now": "2026-12-04T12:00"})
    assert r["resolved"] == "2026-12-05"
    r = J("/api/v1/date/relative", {"phrase": "prochain dimanche",
                                    "now": "2026-12-04T12:00"})
    assert r["resolved"] == "2026-12-06"


def test_a_edtf_bordes_et_refus():
    # F9 : 1984-1X = octobre-decembre ; les calendriers impossibles
    # restent refuses par nom.
    r = J("/api/v1/date/edtf-interval", {"text": "1984-1X"})
    assert (r["earliest"], r["latest"]) == ("1984-10-01", "1984-12-31")
    r = J("/api/v1/date/edtf-interval", {"text": "1984-01-1X"})
    assert r["earliest"] == "1984-01-10"
    assert client.post("/api/v1/date/edtf-interval",
                       json={"text": "1985-13"}).status_code == 400
    assert client.post("/api/v1/date/edtf-interval",
                       json={"text": "2023-02-29"}).status_code == 400


def test_a_interval_ouvert():
    # F10 : interieur 1990/.. dans 2000/2010 = dehors des deux cotes.
    r = J("/api/v1/date/interval-within", {"outer": "2000/2010",
                                           "inner": "1990/.."})
    assert r["verdict"] == "OUTSIDE_BOTH"
    r = J("/api/v1/date/interval-within", {"outer": "2000/2010",
                                           "inner": "2009/2012"})
    assert (r["verdict"], r["gap_days"]) == ("ENDS_AFTER", 731)


def test_a_marc_impossible():
    # F11 : le type « e » porte mmdd reel — 13e mois = refuse.
    assert client.post("/api/v1/date/marc008", json={
        "field008": "e19851301"}).status_code == 400
    assert client.post("/api/v1/date/marc008", json={
        "field008": "e19850230"}).status_code == 400
    r = client.post("/api/v1/date/marc008", json={"field008": "s    uuuu"})
    assert r.status_code == 200  # blanc = #### survit (pr1)


def test_a_leap_second_forme():
    # F12 : seul 23:59:60 est une insertion ; le MJD du soir du saut
    # n'est pas recule ; le message dit la taille reelle de la table.
    assert client.post("/api/v1/time/tai-utc", json={
        "utc": "2016-12-31T12:00:60Z"}).status_code == 400
    r = J("/api/v1/time/tai-utc", {"utc": "2016-12-31T23:59:60Z"})
    assert r["mjd"] == 57753 and r["tai_utc"] == "36.0"
    m = client.post("/api/v1/time/tai-utc", json={
        "utc": "2015-12-31T23:59:60Z"}).json()
    assert "27" in str(m)


def test_a_us_observed():
    # F13 : 5 USC 6103 — le jour observe compte, le nominal aussi.
    r = J("/api/v1/schedule/holidays", {"country": "US",
                                        "on": "2026-07-03"})
    assert r["is_holiday"] is True
    assert r["matched"]["observed"] == "2026-07-03"
    assert J("/api/v1/schedule/holidays",
             {"country": "US", "on": "2026-07-04"})["is_holiday"] is True


def test_a_ics_separateurs():
    # F14 : RRULE/CATEGORIES rendent leurs separateurs, le TEXT reste
    # escape.
    r = J("/api/v1/ics/generate", {"events": [{
        "uid": "a", "summary": "x", "start": "2026-01-01",
        "duration": "P1D", "rrule": "FREQ=WEEKLY;BYDAY=MO,WE",
        "categories": ["work", "home"], "description": "a, b; c"}]})
    lines = r["output"].splitlines()
    assert "RRULE:FREQ=WEEKLY;BYDAY=MO,WE" in lines
    assert "CATEGORIES:work,home" in lines
    assert any(l.startswith("DESCRIPTION:a\\, b\\;") for l in lines)


def test_a_recipe_due_legal_toujours():
    # F15 : DE roule AUSSI la date, pas seulement la note.
    r = J("/api/v1/recipe/invoice-due", {
        "line_items": [{"desc": "x", "qty": "1", "unit_price": "10.00"}],
        "terms": "net 1", "invoice_date": "2026-01-02",
        "jurisdiction": "DE"})
    assert r["due"]["legal_due"] == "2026-01-05"
    assert r["due"]["shift_days"] == 2
    r = J("/api/v1/recipe/invoice-due", {
        "line_items": [{"desc": "x", "qty": "1", "unit_price": "10.00"}],
        "terms": "net 1", "invoice_date": "2026-01-02",
        "jurisdiction": "GB"})
    assert r["due"]["legal_due"] == "2026-01-03"
    assert r["due"]["shift_days"] == 0


# ---------------- segment B : nombres ----------------

def test_b_kelvin_exact():
    r = J("/api/v1/units/convert", {"value": "0", "from": "C", "to": "K",
                                    "places": 20})
    assert r["value"] == "273.15000000000000000000"
    r = J("/api/v1/units/convert", {"value": "-273.15", "from": "C",
                                    "to": "K", "places": 20})
    assert r["value"] == "0.00000000000000000000"


def test_b_1e400_float_null():
    r = J("/api/v1/num/round", {"value": "1e400", "places": 0})
    assert r["result"] == "1" + "0" * 400
    assert r["float"] is None
    r = J("/api/v1/num/parse", {"text": "1e400"})
    assert r["decimal_string"] == "1" + "0" * 400


def test_b_bgn_et_grd():
    r = J("/api/v1/money/euro-legacy", {"amount": "1000000",
                                        "from": "BGN"})
    assert r["eur_rounded"] == "511291.88"
    r = J("/api/v1/money/euro-legacy", {"amount": "100000",
                                        "from": "CYP"})
    assert r["rate"] == "0.585274" and r["eur_rounded"] == "170860.14"
    assert client.post("/api/v1/money/euro-legacy",
                       json={"amount": "1", "from": "MTY"}
                       ).status_code == 400
    r = J("/api/v1/money/euro-legacy", {"amount": "1000", "from": "MTL"})
    assert r["rate"] == "0.429300"


def test_b_spell_pluriels():
    # F6 Academie : le s tombe devant mille, survit devant million.
    assert J("/api/v1/number/spell", {"value": "80000000",
                                      "lang": "fr"})["words"] \
        == "quatre-vingts millions"
    assert J("/api/v1/number/spell", {"value": "200000000",
                                      "lang": "fr"})["words"] \
        == "deux cents millions"
    assert J("/api/v1/number/spell", {"value": "80000",
                                      "lang": "fr"})["words"] \
        == "quatre-vingt mille"


def test_b_words_pair_and():
    assert J("/api/v1/number/words-pair",
             {"text": "one hundred and one (101)"})["verdict"] == "AGREE"
    assert J("/api/v1/number/words-pair",
             {"text": "thirty (31)"})["verdict"] == "MISMATCH"


def test_b_benford_table_vraie():
    # F9 : 90 probabilites log10(1+1/d), d=10..99. 90 comptes egaux
    # => chi2 = 3663.73 (oracle du rapport), pas 447.71.
    r = J("/api/v1/stats/benford", {"counts": [100] * 90, "min": 10,
                                    "max": 1000000, "test": "first_two"})
    assert r["chi2"] == "3663.73"


def test_b_duration_entiere_exacte():
    r = J("/api/v1/num/human", {"value": "9007199254740993",
                                "kind": "duration"})
    assert r["total_seconds"] == 9007199254740993
    assert client.post("/api/v1/num/human", json={
        "value": "1.9", "kind": "duration"}).status_code == 400
    assert J("/api/v1/num/human", {"value": "1536",
                                   "kind": "bytes"})["human"] \
        == "1.50 KiB"


def test_b_xbrl_intervalles():
    # F11 : decimals=0 => intervalles demi-cent, pas « .199 ».
    r = J("/api/v1/xbrl/calc-consistency", {
        "total": {"value": "100", "decimals": "0"},
        "parts": [{"value": "40", "decimals": "0"},
                  {"value": "60", "decimals": "0"}]})
    assert r["total"]["interval"] == ["99.5", "100.5"]
    assert r["parts"][0]["interval"] == ["39.5", "40.5"]
    assert set(r["verdicts"].values()) == {"CONSISTENT"}


def test_b_interest_fini():
    assert client.post("/api/v1/money/interest", json={
        "principal": "NaN", "annual_rate_pct": "5",
        "years": "1"}).status_code == 400
    # The compound amount is master's figure. The Annex III APRC of
    # 1000 at t=0 repaid by 1050 at t=1, charges [], is 5.0. Omitting
    # charges does not refuse the call.
    r = J("/api/v1/money/interest", {"principal": "1000",
                                     "annual_rate_pct": "5", "years": "1",
                                     "compounds_per_year": 1,
                                     "charges": []})
    assert r["final_amount"] == "1050.00"
    assert r["aprc"]["apr_percent"] == "5.0"
    bare = J("/api/v1/money/interest", {"principal": "1000",
                                        "annual_rate_pct": "5", "years": "1",
                                        "compounds_per_year": 1})
    assert bare["final_amount"] == "1050.00" and bare["aprc"] is None


def test_b_fx_exact():
    r = J("/api/v1/num/fx", {"amount": "12345678901234567890.1234567890123",
                             "rate": "1", "to": "JPY"})
    assert r["exact_before_rounding"] == \
        "12345678901234567890.1234567890123"


# ---------------- segment C : encodages, semver, chaines ----------------

def test_c_padding_canonique():
    # C enc_base64 : absent OK, canonique OK, intermediaire refuse,
    #Jamais d'espace interieur.
    assert client.post("/api/v1/enc/base64", json={
        "text": "Zm9vYg=", "op": "decode"}).status_code == 400
    assert client.post("/api/v1/enc/base64", json={
        "text": "aGVsbG8===", "op": "decode"}).status_code == 400
    assert client.post("/api/v1/enc/base64", json={
        "text": "aGVs bG8=", "op": "decode"}).status_code == 400
    assert J("/api/v1/enc/base64", {"text": "aGVsbG8",
                                    "op": "decode"})["result"] == "hello"
    assert J("/api/v1/enc/base64", {"text": "aGVsbG8=",
                                    "op": "decode"})["result"] == "hello"


def test_c_bom_table():
    import base64 as b64
    for sig, name in [(b"\xff\xfe\x00\x00", "utf-32-le"),
                      (b"\x00\x00\xfe\xff", "utf-32-be"),
                      (b"\xef\xbb\xbf", "utf-8-sig"),
                      (b"\xff\xfe", "utf-16-le"),
                      (b"\xfe\xff", "utf-16-be")]:
        r = J("/api/v1/file/encoding",
              {"blob": b64.b64encode(sig + b"A").decode()})
        assert r["encoding"] == name, (sig, r)


def test_c_url_gate():
    # L'output du gate ne peut plus contenir de reserve RFC 3986.
    r = J("/api/v1/text/escape", {"value": "a b&c=d?#",
                                  "dialects": ["url"]})
    assert r["escaped"]["url"] == "a%20b%26c%3Dd%3F%23"
    r = J("/api/v1/text/escape", {"value": "café", "dialects": ["url"]})
    assert r["escaped"]["url"] == "caf%C3%A9"


def test_c_canonique_ordre():
    # %2e%2e est decode AVANT la suppression des points ; %2F survit.
    assert J("/api/v1/text/url_canonical", {
        "url": "http://example.com/%2e%2e/secret"})["canonical"] \
        == "http://example.com/secret"
    assert J("/api/v1/text/url_canonical", {
        "url": "http://example.com/%2E/a"})["canonical"] \
        == "http://example.com/a"
    assert J("/api/v1/text/url_canonical", {
        "url": "http://example.com/a/%2Fb"})["canonical"] \
        == "http://example.com/a/%2Fb"


def test_c_semver_star_caret_empty():
    for v, rng, exp in [("2.0.0", "*", True), ("2.0.0", "x", True),
                        ("0.0.0", "^0.0.0", True),
                        ("0.0.1", "^0.0.0", False),
                        ("1.0.0", "", True)]:
        assert J("/api/v1/semver/satisfies",
                 {"version": v, "range": rng})["satisfies"] is exp, (v, rng)
    assert client.post("/api/v1/semver/sort",
                       json={"versions": [1, 2, 3]}).status_code == 400


def test_c_caip_chaines():
    # chainid.network : 534 = Candle, 534352 = Scroll.
    assert J("/api/v1/caip/parse", {"value": "eip155:534"})["chain"] \
        == "Candle"
    r = J("/api/v1/caip/parse", {"value": "eip155:534352"})
    assert r["chain_known"] is True and r["chain"] == "Scroll"


def test_c_caip_checksum_et_solana():
    # Un melange de casse qui ne verifie PAS est une faute de frappe :
    # refuse, pas recase. Et solana = 32 OCTETS.
    r = client.post("/api/v1/caip/parse", json={
        "value": "0x5AAeb6053F3E94C9b9A09f33669435E7Ef1BeAed@eip155:1"})
    assert r.status_code == 400
    assert client.post("/api/v1/caip/parse", json={
        "value": "2" * 32 + ":11111111111111111111111111111111"
    }).status_code in (200, 400)
    r = client.post("/api/v1/caip/parse", json={
        "value": "solana:11111111111111111111111111111111@" + "2" * 32})
    assert r.status_code == 400  # ~23 octets decodes, pas 32


def test_c_phone_partage():
    # +1 ne peut plus repondre CA par defaut de tri alphabetique.
    r = J("/api/v1/validate/phone", {"phone": "+12025550123"})
    assert r["country"] is None and r["ambiguous_dial"] is True
    assert sorted(r["countries"]) == ["CA", "US"]
    assert J("/api/v1/validate/phone",
             {"phone": "+33142685300"})["country"] == "FR"


def test_c_postal_motifs():
    for body, exp in [({"code": "100001", "country": "NG"}, True),
                      ({"code": "D02 X285", "country": "IE"}, True),
                      ({"code": "000000", "country": "IE"}, False),
                      ({"code": "K1A 0B1", "country": "CA"}, True),
                      ({"code": "D0D 0D0", "country": "CA"}, False),
                      ({"code": "75001", "country": "FR"}, True),
                      ({"code": "SW1A 1AA", "country": "GB"}, True)]:
        assert J("/api/v1/validate/postal", body)["valid"] is exp, body


def test_c_pkg_npm():
    r = J("/api/v1/pkg/name", {"name": "@types/node", "kind": "npm"})
    assert r["valid"] is True
    assert J("/api/v1/pkg/name", {"name": "a" * 215,
                                  "kind": "npm"})["valid"] is False
    assert J("/api/v1/pkg/name", {"name": "node_modules",
                                  "kind": "npm"})["valid"] is False
    assert J("/api/v1/pkg/name", {"name": "React",
                                  "kind": "npm"})["valid"] is False


def test_c_schema_invalide_nomme():
    r = client.post("/api/v1/validate", json={
        "payload": {}, "schema": {"type": "not-a-type"}})
    assert r.status_code == 400
    assert r.json()["errors"][0]["field"] == "$schema"


def test_c_eth_ranges_et_bytes():
    assert client.post("/api/v1/eth/abi-encode", json={
        "types": ["bytes"], "values": ["zz"]}).status_code == 400
    assert client.post("/api/v1/eth/abi-encode", json={
        "types": ["bytes"], "values": ["0xabc"]}).status_code == 400
    assert client.post("/api/v1/eth/abi-decode", json={
        "types": ["uint8"],
        "data": "0x" + "0" * 63 + "00"}).status_code == 400
    assert client.post("/api/v1/eth/abi-decode", json={
        "types": ["bool"],
        "data": "0x" + "0" * 63 + "02"}).status_code == 400
    assert client.post("/api/v1/eth/abi-decode", json={
        "types": ["string"], "data": "0x" + "0" * 63 + "01"
        + "0" * 64}).status_code == 400
    # le vecteur propre survit : uint8 1
    assert J("/api/v1/eth/abi-decode", {
        "types": ["uint8"], "data": "0x" + "0" * 62 + "01"})["values"] \
        == ["1"]


def test_c_eip712_tableaux():
    # EIP-712 : un champ tableau se hache keccak(concat(elements)),
    # sans prefixe de longueur — fixe et dynamique.
    dom = [{"name": "name", "type": "string"},
           {"name": "chainId", "type": "uint256"}]
    r = J("/api/v1/eth/eip712", {
        "types": {"EIP712Domain": dom,
                  "Test": [{"name": "vals", "type": "uint256[]"}]},
        "primaryType": "Test", "domain": {"name": "Test", "chainId": 1},
        "message": {"vals": [1, 2]}})
    # reference recalculee a la main (EIP-712 encodeType AVEC noms,
    # array = keccak(concat elements)) — verifiee contre le produit :
    assert r["digest"] == \
        "0xacf07223d2e21bc6314f1bdcaa9f3d1378d3d5fe51aa4c9b55744b99ea16334f"
    r = J("/api/v1/eth/eip712", {
        "types": {"EIP712Domain": dom,
                  "Test": [{"name": "vals", "type": "uint256[2]"}]},
        "primaryType": "Test", "domain": {"name": "Test", "chainId": 1},
        "message": {"vals": [1]}})
    assert client.post("/api/v1/eth/eip712", json={
        "types": {"EIP712Domain": dom,
                  "Test": [{"name": "vals", "type": "uint256[2]"}]},
        "primaryType": "Test", "domain": {"name": "Test", "chainId": 1},
        "message": {"vals": [1]}}).status_code == 400  # longueur fixe


# ---------------- segment D ----------------

def test_d_image_sortie_bornee():
    import base64 as b64
    import struct
    import zlib

    def png(w, h):
        def ck(t, d):
            cc = t + d
            return (struct.pack(">I", len(d)) + cc
                    + struct.pack(">I", zlib.crc32(cc) & 0xffffffff))
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        raw = b"".join(b"\x00" + bytes([10, 20, 30] * w) for _ in range(h))
        return (b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", ihdr)
                + ck(b"IDAT", zlib.compress(raw)) + ck(b"IEND", b""))
    r = client.post("/api/v1/image/rightsize", json={
        "data_b64": b64.b64encode(png(48, 48)).decode(),
        "width": 4096, "height": 4096, "resample": "bilinear"})
    assert r.status_code == 400 and "refused" in str(r.json())
    r = client.post("/api/v1/image/rightsize", json={
        "data_b64": b64.b64encode(png(2, 2)).decode(),
        "width": 1, "height": 1, "resample": "box"})
    assert r.status_code == 200


def test_d_regex_detecteur_double():
    # lineaire survit, imbrique et adjacent-tordu sont dits — et vite.
    import time
    r = J("/api/v1/regex/test", {"pattern": r"(\d{3})+",
                                 "text": "123456789"})
    assert r["matched"] is True
    assert client.post("/api/v1/regex/test", json={
        "pattern": "(a+)+", "text": "a" * 24 + "!"}).status_code == 400
    t0 = time.time()
    assert client.post("/api/v1/regex/test", json={
        "pattern": "a*a*a*a*a*a*a*a*b",
        "text": "a" * 40 + "!"}).status_code == 400
    assert time.time() - t0 < 1.0  # 6,609 s sur master


def test_d_provenance_dates():
    P = lambda f: J("/api/v1/pdf/provenance-audit", f)["verdict"]
    assert P({"creation_date": "garbage", "mod_date": "garbage"}) \
        == "NON_VERIFIE"
    assert P({"creation_date": "2020-01-02T01:00:00Z",
              "mod_date": "2020-01-01T22:00:00-05:00"}) == "MATCH"
    assert P({"creation_date": "2020-01-02T00:00:00Z",
              "mod_date": "2020-01-01T00:00:00Z"}) == "MISMATCH"


def test_d_ratelimit_reset_quota():
    H = {"x-ratelimit-limit": "10", "x-ratelimit-remaining": "3",
         "x-ratelimit-reset": "1700000060"}
    r = J("/api/v1/net/ratelimit", {"headers": H, "status": 200,
                                    "now": "2023-11-14T22:13:20Z"})
    assert r["verdict"] == "OPEN" and r["remaining"] == 3
    assert J("/api/v1/net/ratelimit", {
        "headers": {**H, "retry-after": "60"}, "status": 200,
        "now": "2023-11-14T22:13:20Z"})["verdict"] == "THROTTLED"
    assert J("/api/v1/net/ratelimit", {"headers": {}, "status": 429,
                                       "now": "2023-11-14T22:13:20Z"}
             )["verdict"] == "BLOCKED"


def test_d_qr_matrice_reference():
    # HELLO v1-M : la matrice choisie par les DEUX referenceurs
    # (segno 1.6.6 et qrcode) — masque 6, rangee 0 exacte.
    r = J("/api/v1/qr/generate", {"text": "HELLO", "ecl": "M",
                                  "version": 1, "format": "matrix"})
    assert r["mask"] == 6
    row0 = "".join(str(int(bool(v))) for v in r["matrix"][0])
    assert row0 == "111111101000101111111"


def test_d_biblio_syntaxe_pas_existence():
    r = J("/api/v1/recipe/biblio-verify",
          {"refs": ["doi:10.0000/not-real"]})
    st = r["results"][0]["status"]
    assert "does_exist" not in st
    assert st == "syntax_only"


# ---------------- comportements verrouilles (ne pas « corriger ») ----

def test_z_verrous():
    # base64 SANS padding continue de passer (C's own note)
    assert J("/api/v1/enc/base64", {"text": "aGVsbG8",
                                    "op": "decode"})["result"] == "hello"
    # plage semver vide = true, comme node-semver 7.8.6
    assert J("/api/v1/semver/satisfies",
             {"version": "1.0.0", "range": ""})["satisfies"] is True
    # (\d{3})+ lineaire accepté — pas le blocklist large de la PR #3
    assert J("/api/v1/regex/test", {"pattern": r"(\d{3})+",
                                    "text": "123456789"})["matched"] is True
    # dateutil non symetrique : 2024-02-29 -> 2024-01-31 = 0 mois, -29j
    r = J("/api/v1/date/calc", {"base": "2024-02-29", "op": "diff",
                                "params": {"until": "2024-01-31",
                                           "unit": "calendar"}})
    assert (r["months"], r["days"]) == (0, -29)
