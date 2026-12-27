# Spain (LOREG art. 163) and Belgium (Code électoral art. 165bis, 167,
# 168). seat_allocation itself is not modified; its tests stay in
# test_bundle157_hermes.py.
from fastapi.testclient import TestClient

import seatskit
from main import app

client = TestClient(app)

BOE = "https://www.boe.es/buscar/act.php?id=BOE-A-1985-11672"
JUSTEL = ("https://www.ejustice.just.fgov.be/eli/loi/1894/04/12/"
          "1894041255/justel")

# The worked example printed in LOREG art. 163.
BOE_VOTES = {"A": 168000, "B": 104000, "C": 72000,
             "D": 64000, "E": 40000, "F": 32000}


def test_handler_comments_quote_the_articles():
    es = seatskit.allocate_es.__doc__
    be = seatskit.allocate_be.__doc__
    assert ("No se tienen en cuenta aquellas candidaturas que no "
            "hubieran obtenido, al menos, el 3 por 100 de los votos "
            "válidos emitidos en la circunscripción.") in es
    assert seatskit.ES_SORTEO in es
    assert "por 1, 2, 3, etcétera" in es
    assert "[1 ...]1" in be
    assert "[1 suffrages nominatifs,]1" in be
    assert "au moins 5 %" in be
    assert seatskit.BE_TIE in be


def test_es_normal_is_the_boe_example():
    r = client.post("/api/v1/vote/seats-es", json={
        "seats": 8, "votes": BOE_VOTES, "valid_votes": 480000})
    j = r.json()
    assert r.status_code == 200
    assert j["seats"] == {"A": 4, "B": 2, "C": 1, "D": 1, "E": 0, "F": 0}
    assert j["total_seats"] == 8
    assert "tie" not in j
    assert "governed by Spain's own law" in j["governed_by"]
    assert "artículo 163" in j["governed_by"]
    assert j["law_url"] == BOE
    assert j["column"] == ["A", "B", "C", "D", "E", "F"]
    assert "Art. 163.1.e" in " ".join(j["not_supplied"])


def test_es_threshold_excludes_under_three_percent():
    # 3/103 is under 3 por 100. Without the bar, B/1 would take a seat
    # inside 40: 100/34 is under 3 and 100/33 is over 3.
    r = client.post("/api/v1/vote/seats-es", json={
        "seats": 40, "votes": {"A": 100, "B": 3},
        "valid_votes": 103}).json()
    assert r["seats"] == {"A": 40, "B": 0}
    assert r["excluded"][0]["list"] == "B"
    assert r["threshold"]["applied"] is True
    assert r["threshold"]["rule"] == "3 por 100"
    # exactly 3 por 100 is kept («al menos»)
    kept = client.post("/api/v1/vote/seats-es", json={
        "seats": 1, "votes": {"A": 97, "B": 3},
        "valid_votes": 100}).json()
    assert "excluded" not in kept
    assert kept["seats"]["A"] == 1


def test_es_tie_is_flagged_and_not_drawn():
    r = client.post("/api/v1/vote/seats-es", json={
        "seats": 1, "votes": {"A": 100, "B": 100},
        "valid_votes": 200})
    j = r.json()
    assert r.status_code == 200
    assert j["seats"] == {"A": 0, "B": 0}
    assert j["tie"] == seatskit.ES_SORTEO
    assert j["tie_lists"] == ["A", "B"]
    assert j["unresolved_seats"] == 1
    # more total votes decides before the lot
    won = client.post("/api/v1/vote/seats-es", json={
        "seats": 2, "votes": {"A": 200, "B": 100},
        "valid_votes": 300}).json()
    assert won["seats"] == {"A": 2, "B": 0}
    assert won["quotient_tie_by_total_votes"] == seatskit.ES_MORE_VOTES
    assert "tie" not in won
    # an even split does not depend on the lot; an odd seat does
    even = client.post("/api/v1/vote/seats-es", json={
        "seats": 2, "votes": {"A": 100, "B": 100},
        "valid_votes": 200}).json()
    assert even["seats"] == {"A": 1, "B": 1} and "tie" not in even
    odd = client.post("/api/v1/vote/seats-es", json={
        "seats": 3, "votes": {"A": 100, "B": 100},
        "valid_votes": 200}).json()
    assert odd["seats"] == {"A": 1, "B": 1}
    assert odd["tie"] == seatskit.ES_SORTEO
    assert odd["unresolved_seats"] == 1


def test_es_three_equal_lists_receive_a_seat_when_each_can():
    # Art. 163.1.c attributes the greatest quotients. Three equal
    # lists and three seats: each quotient fits, so there is no tie.
    body = {"votes": {"A": 100, "B": 100, "C": 100}, "valid_votes": 300}
    three = client.post("/api/v1/vote/seats-es",
                        json=dict(body, seats=3)).json()
    assert three["seats"] == {"A": 1, "B": 1, "C": 1}
    assert three["total_seats"] == 3
    assert "tie" not in three
    # Four seats: one each, and the seat that cannot be given stays
    # unresolved. Art. 163.1.d speaks of two candidatures.
    four = client.post("/api/v1/vote/seats-es",
                       json=dict(body, seats=4)).json()
    assert four["seats"] == {"A": 1, "B": 1, "C": 1}
    assert four["total_seats"] == 3
    assert four["unresolved_seats"] == 1
    assert four["tie_lists"] == ["A", "B", "C"]


def test_seats_reject_bool_and_string():
    # StrictInt: true and "2" are not a number of escaños or of
    # membres à élire.
    for path in ("/api/v1/vote/seats-es", "/api/v1/vote/seats-be"):
        for seats in (True, "2"):
            r = client.post(path, json={
                "seats": seats, "votes": {"A": 10, "B": 10},
                "valid_votes": 20})
            assert r.status_code == 400, (path, seats, r.text)
            assert "seats" in r.text


def test_es_nway_note_names_163_1_d_and_counts_open_seats():
    one = client.post("/api/v1/vote/seats-es", json={
        "seats": 1, "votes": {"A": 100, "B": 100, "C": 100},
        "valid_votes": 300}).json()
    assert "art. 163.1.d" in one["note"]
    assert "art. 163.1.c" not in one["note"]
    assert one["unresolved_seats"] == 1
    four = client.post("/api/v1/vote/seats-es", json={
        "seats": 3,
        "votes": {"A": 100, "B": 100, "C": 100, "D": 100},
        "valid_votes": 400}).json()
    assert "seats are" in four["note"]
    assert four["unresolved_seats"] == 3


def test_true_is_refused_for_the_other_ballot_fields():
    # valid_votes, blank, and suffrages_nominatifs are ballot counts.
    # true is not one. Both routes refuse the body.
    for path in ("/api/v1/vote/seats-es", "/api/v1/vote/seats-be"):
        for body in (
            {"seats": 1, "votes": {"A": 10, "B": 10}, "valid_votes": True},
            {"seats": 1, "votes": {"A": 10, "B": 10}, "valid_votes": 20,
             "blank": True},
            {"seats": 1, "votes": {"A": 100, "B": 100}, "valid_votes": 200,
             "contenders": {"A": {"suffrages_nominatifs": True},
                            "B": {"suffrages_nominatifs": 1}}},
        ):
            r = client.post(path, json=body)
            assert r.status_code == 400, (path, body, r.text)


def test_be_candidates_reject_bool_string_and_float():
    base = {"seats": 1, "votes": {"A": 100, "B": 10}, "valid_votes": 110}
    for bad in (True, "1", 1.0):
        r = client.post("/api/v1/vote/seats-be", json=dict(
            base, candidates={"A": bad, "B": 2}))
        assert r.status_code == 400, (bad, r.text)


def test_bool_and_float_are_not_ballot_counts():
    # JSON true and JSON 2.0 are not ballot counts. StrictInt refuses
    # both; a string of digits still passes the type gate.
    for path in ("/api/v1/vote/seats-es", "/api/v1/vote/seats-be"):
        for bad in (True, 2.0):
            r = client.post(path, json={
                "seats": 1, "votes": {"A": bad, "B": 2},
                "valid_votes": 4})
            assert r.status_code == 400, (path, bad, r.text)


def test_fractional_suffrages_nominatifs_are_refused():
    # "1.5" must not beat "1" for the art. 168 seat.
    for raw in ("1.5", "3/2"):
        r = client.post("/api/v1/vote/seats-be", json={
            "seats": 1, "votes": {"A": 100, "B": 100},
            "valid_votes": 200,
            "contenders": {
                "A": {"suffrages_nominatifs": raw},
                "B": {"suffrages_nominatifs": 1}}})
        assert r.status_code == 400, (raw, r.text)
        assert "suffrages nominatifs" in r.text
        assert "no comparison is made" in r.text


def test_fractional_ballot_is_refused():
    # A voto and a bulletin are one ballot. 1.5 is not in art. 163
    # or art. 166, so no quotient is formed.
    for path in ("/api/v1/vote/seats-es", "/api/v1/vote/seats-be"):
        r = client.post(path, json={
            "seats": 1, "votes": {"A": "1.5", "B": "2"},
            "valid_votes": 4})
        assert r.status_code == 400, (path, r.text)
        body = r.text
        assert "votos" in body and "bulletins valables" in body
        assert "fraction of a ballot" in body
        assert "no quotient is formed" in body


def test_es_missing_valid_votes_are_named():
    j = client.post("/api/v1/vote/seats-es", json={
        "seats": 2, "votes": {"A": 10, "B": 10}}).json()
    assert j["total_seats"] == 0
    assert j["threshold"]["applied"] is False
    assert "votos válidos emitidos" in j["missing"][0]
    assert j["law_url"] == BOE


def test_be_normal():
    r = client.post("/api/v1/vote/seats-be", json={
        "seats": 5, "votes": {"A": 100, "B": 80, "C": 30},
        "valid_votes": 210})
    j = r.json()
    assert r.status_code == 200
    assert j["seats"] == {"A": 3, "B": 2, "C": 0}
    assert j["total_seats"] == 5
    assert j["diviseur_electoral"] == "100/3"
    assert "tie" not in j
    assert "governed by Belgium's own law" in j["governed_by"]
    assert "167" in j["governed_by"] and "168" in j["governed_by"]
    assert j["law_url"] == JUSTEL
    assert "[quatre]" in " ".join(j["not_supplied"])
    assert j["candidate_cap"] == "not applied"


def test_be_threshold_excludes_under_five_percent():
    r = client.post("/api/v1/vote/seats-be", json={
        "seats": 5, "votes": {"A": 100, "B": 80, "C": 5},
        "valid_votes": 200}).json()
    assert r["seats"] == {"A": 3, "B": 2, "C": 0}
    assert r["excluded"][0]["list"] == "C"
    assert r["threshold"]["rule"] == "5 %"
    kept = client.post("/api/v1/vote/seats-be", json={
        "seats": 1, "votes": {"A": 95, "B": 5},
        "valid_votes": 100}).json()
    assert "excluded" not in kept
    assert kept["seats"]["A"] == 1


def test_be_equal_chiffre_that_fits_is_not_a_tie():
    # Two lists, chiffre 100, two seats: divisor 100, each chiffre
    # contains it once. Art. 167 attributes one seat each. Art. 168
    # does not ask for suffrages nominatifs.
    r = client.post("/api/v1/vote/seats-be", json={
        "seats": 2, "votes": {"A": 100, "B": 100},
        "valid_votes": 200}).json()
    assert r["diviseur_electoral"] == "100"
    assert r["seats"] == {"A": 1, "B": 1}
    assert r["total_seats"] == 2
    assert "tie" not in r
    assert "missing" not in r
    # Three seats: those two stay attributed. The third belongs
    # equally to both lists, so art. 168 applies to that seat only.
    odd = client.post("/api/v1/vote/seats-be", json={
        "seats": 3, "votes": {"A": 100, "B": 100},
        "valid_votes": 200}).json()
    assert odd["seats"] == {"A": 1, "B": 1}
    assert odd["total_seats"] == 2
    assert odd["tie"] == seatskit.BE_TIE
    assert odd["unresolved_seats"] == 1
    assert "suffrages nominatifs" in odd["missing"][0]


def test_be_tie_follows_chiffre_then_nominative_then_age():
    # equal chiffres, no personal votes and no age: the article's
    # sentence is returned and nobody is picked
    tied = client.post("/api/v1/vote/seats-be", json={
        "seats": 1, "votes": {"A": 100, "B": 100},
        "valid_votes": 200})
    j = tied.json()
    assert tied.status_code == 200
    assert j["seats"] == {"A": 0, "B": 0}
    assert j["tie"] == seatskit.BE_TIE
    assert "[1 suffrages nominatifs,]1" in j["tie"]
    assert "suffrages nominatifs" in j["missing"][0]
    # higher chiffre électoral, no personal votes required
    by_votes = client.post("/api/v1/vote/seats-be", json={
        "seats": 2, "votes": {"A": 200, "B": 100, "C": 100},
        "valid_votes": 400}).json()
    assert by_votes["seats"] == {"A": 2, "B": 0, "C": 0}
    assert "tie" not in by_votes
    # equal chiffres, more suffrages nominatifs
    by_nom = client.post("/api/v1/vote/seats-be", json={
        "seats": 1, "votes": {"A": 100, "B": 100}, "valid_votes": 200,
        "contenders": {
            "A": {"suffrages_nominatifs": 10},
            "B": {"suffrages_nominatifs": 30}}}).json()
    assert by_nom["seats"] == {"A": 0, "B": 1}
    assert "tie" not in by_nom
    # equal chiffres and equal personal votes: the older candidate
    by_age = client.post("/api/v1/vote/seats-be", json={
        "seats": 1, "votes": {"A": 100, "B": 100}, "valid_votes": 200,
        "contenders": {
            "A": {"suffrages_nominatifs": 10, "age": 40},
            "B": {"suffrages_nominatifs": 10, "age": 70}}}).json()
    assert by_age["seats"]["B"] == 1
    # personal votes equal, age not supplied: named, not invented
    no_age = client.post("/api/v1/vote/seats-be", json={
        "seats": 1, "votes": {"A": 100, "B": 100}, "valid_votes": 200,
        "contenders": {
            "A": {"suffrages_nominatifs": 10},
            "B": {"suffrages_nominatifs": 10}}}).json()
    assert no_age["seats"] == {"A": 0, "B": 0}
    assert no_age["tie"] == seatskit.BE_TIE
    assert "Age was not supplied" in no_age["missing"][0]
    # the article stops at the oldest. Equal ages are not decided.
    silent = client.post("/api/v1/vote/seats-be", json={
        "seats": 1, "votes": {"A": 100, "B": 100}, "valid_votes": 200,
        "contenders": {
            "A": {"suffrages_nominatifs": 10, "age": 40},
            "B": {"suffrages_nominatifs": 10, "age": 40}}}).json()
    assert silent["total_seats"] == 0
    assert "nothing further" in silent["silent"]


def test_be_candidate_cap_and_missing_total():
    capped = client.post("/api/v1/vote/seats-be", json={
        "seats": 3, "votes": {"A": 1000, "B": 100},
        "valid_votes": 1100, "candidates": {"A": 1, "B": 5}}).json()
    assert capped["seats"] == {"A": 1, "B": 2}
    assert capped["candidate_cap"] == "applied"
    assert capped["diviseur_electoral"] == "1000/3"
    missing = client.post("/api/v1/vote/seats-be", json={
        "seats": 2, "votes": {"A": 10, "B": 10}}).json()
    assert missing["total_seats"] == 0
    assert missing["threshold"]["applied"] is False
    assert "votes valablement exprimés" in missing["missing"][0]
    assert missing["law_url"] == JUSTEL


def test_registered_in_catalogue_openapi_and_mcp():
    import routing
    import main
    names = [row[0] for row in routing.TABLE]
    assert "seat_allocation_es" in names and "seat_allocation_be" in names
    spec = client.get("/openapi.json").json()
    assert "/api/v1/vote/seats-es" in spec["paths"]
    assert "/api/v1/vote/seats-be" in spec["paths"]
    es_doc = spec["paths"]["/api/v1/vote/seats-es"]["post"]["description"]
    be_doc = spec["paths"]["/api/v1/vote/seats-be"]["post"]["description"]
    assert "Spain's own law" in es_doc and BOE in es_doc
    assert "Belgium's own law" in be_doc and JUSTEL in be_doc
    tools = client.post("/mcp/full", json={
        "jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()[
            "result"]["tools"]
    by_name = {t["name"]: t for t in tools}
    assert BOE in by_name["seat_allocation_es"]["description"]
    assert JUSTEL in by_name["seat_allocation_be"]["description"]
    assert "seat_allocation_es" in main.TOOL_RUN
    assert "seat_allocation_be" in main.TOOL_RUN
    # the generic door is still the generic door
    old = client.post("/api/v1/vote/seats", json={
        "method": "dhondt", "seats": 1,
        "votes": {"A": 100, "B": 100}}).json()
    assert old["seats"] == {"A": 0, "B": 0}
    assert "national rule" in old["tie"]
