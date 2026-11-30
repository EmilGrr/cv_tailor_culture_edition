from app import ingest, kb, pipeline


def source(text="Producerade 14 utställningar per år."):
    return ingest.add_source("cv.pdf", "file", text)


def test_operations_build_topics_and_cards_with_their_source():
    store, s = kb.load(), source()
    changes = kb.apply_operations(store, [
        {"op": "add_topic", "key": "new1", "kind": "role", "title": "Producent", "organisation": "Hamnen", "period": "2020–"},
        {"op": "add_card", "topic": "new1", "text": "Producerade 14  utställningar per år."},
    ], s)
    assert store["topics"][0]["kind"] == "role" and kb.topic_header(store["topics"][0]) == "Producent, Hamnen, 2020–"
    assert store["cards"][0]["text"] == "Producerade 14 utställningar per år." and store["cards"][0]["sources"] == [s["id"]]
    assert changes[0].startswith("New topic") and store["log"][0]["source"] == "cv.pdf"
    assert kb.pending_sources(store) == []


def test_update_confirm_and_merge_keep_every_source():
    store, a, b = kb.load(), source(), ingest.add_source("note", "note", "Ledde ett team.")
    kb.apply_operations(store, [
        {"op": "add_topic", "key": "k", "title": "Hamnen"},
        {"op": "add_card", "topic": "k", "text": "Ledde ett team."},
        {"op": "add_card", "topic": "k", "text": "Ledde en grupp."},
    ], a)
    first, second = (c["id"] for c in store["cards"])
    kb.apply_operations(store, [
        {"op": "confirm_card", "card": first},
        {"op": "merge_cards", "cards": [first, second], "text": "Ledde 2022–2024 en grupp på fem."},
    ], b)
    assert len(store["cards"]) == 1
    assert store["cards"][0]["text"] == "Ledde 2022–2024 en grupp på fem." and set(store["cards"][0]["sources"]) == {a["id"], b["id"]}


def test_a_source_can_only_withdraw_its_own_facts():
    store, a, b = kb.load(), source(), ingest.add_source("note", "note", "x")
    kb.apply_operations(store, [{"op": "add_topic", "key": "k", "title": "T"}, {"op": "add_card", "topic": "k", "text": "Fakta."}], a)
    cid = store["cards"][0]["id"]
    kb.apply_operations(store, [{"op": "confirm_card", "card": cid}], b)
    kb.apply_operations(store, [{"op": "remove_card", "card": cid}], b)
    assert store["cards"][0]["sources"] == [a["id"]], "b stops citing it, the card stays"
    kb.apply_operations(store, [{"op": "remove_card", "card": cid}], a)
    assert store["cards"] == [] and store["topics"] == []


def test_invalid_operations_are_skipped_and_logged():
    store = kb.load()
    changes = kb.apply_operations(store, [
        {"op": "add_card", "topic": "missing", "text": "X"},
        {"op": "update_card", "card": "cnope", "text": "Y"},
        {"op": "explode"},
        {"op": "merge_cards", "cards": ["cnope"], "text": "Z"},
    ], source())
    assert store["cards"] == [] and len(changes) == 4 and all("Skipped" in c for c in changes)


def test_changed_and_deleted_sources():
    store, s = kb.load(), source()
    kb.apply_operations(store, [{"op": "add_topic", "key": "k", "title": "T"}, {"op": "add_card", "topic": "k", "text": "Fakta."}], s)
    kb.save(store)
    ingest.update_source(s["id"], "cv.pdf", "Ny text.")
    assert [x["id"] for x in kb.pending_sources()] == [s["id"]]
    ingest.delete_source(s["id"])
    store = kb.load()
    assert kb.drop_deleted_sources(store) == 1 and store["cards"] == [] and s["id"] not in store["ingested"]


def test_material_has_picks_edits_additions_and_basics_only():
    store, s = kb.load(), source()
    kb.apply_operations(store, [
        {"op": "add_topic", "key": "r", "kind": "role", "title": "Producent", "organisation": "Hamnen", "period": "2020–"},
        {"op": "add_card", "topic": "r", "text": "Producerade 14 utställningar per år."},
        {"op": "add_card", "topic": "r", "text": "Ett faktum som inte valdes."},
        {"op": "add_topic", "key": "p", "kind": "profile", "title": "Profil"},
        {"op": "add_card", "topic": "p", "text": "E-post: maja@example.com"},
    ], s)
    picked, unpicked = store["cards"][0]["id"], store["cards"][1]["id"]
    application = {"requests": [
        {"text": "Produktion", "kind": "krav", "selected": [picked], "edits": {picked: "Producerade ca 14 utställningar."}, "added": []},
        {"text": "VR", "kind": "merit", "selected": [], "edits": {}, "added": ["Byggde en VR-visning 2024."]},
        {"text": "Teckenspråk", "kind": "merit", "selected": [], "edits": {}, "added": []},
    ]}
    material = pipeline.build_material(application, store)
    assert "Producerade ca 14 utställningar." in material and "Producent, Hamnen, 2020– | källor: cv.pdf" in material
    assert "Ett faktum som inte valdes." not in material
    assert "[Ditt tillägg] Byggde en VR-visning 2024." in material
    assert "3. (merit) Teckenspråk\n   (nothing picked)" in material
    assert "E-post: maja@example.com" in material
