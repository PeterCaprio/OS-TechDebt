from attention.people import merge


def test_same_email_is_one_person():
    ids = merge([("Ann", "a@x.org"), ("Ann Lee", "A@x.org")])
    assert ids[("Ann", "a@x.org")] == ids[("Ann Lee", "A@x.org")]


def test_accents_case_and_nickname_do_not_split_a_person():
    ids = merge([("Michaël Z", "1@x.org"), ("michael z", "2@x.org"), ("Michael Z (mz)", "")])
    assert len(set(ids.values())) == 1


def test_missing_email_does_not_join_people():
    ids = merge([("Ann", ""), ("Bo", "")])
    assert len(set(ids.values())) == 2


def test_shared_service_email_does_not_join_people():
    ids = merge([("Ann", "noreply@github.com"), ("Bo", "noreply@github.com")])
    assert len(set(ids.values())) == 2


def test_different_people_stay_separate():
    ids = merge([("Ann", "a@x.org"), ("Bo", "b@x.org")])
    assert len(set(ids.values())) == 2
