import os

import httpx
import pytest


@pytest.mark.parametrize("expected", ["after"], ids=["after.with-punctuation"])
def test_feature(expected):
    assert httpx.get(os.environ["BASE_URL"] + "/feature").text == expected


def test_prior_file_ran_first():
    assert httpx.get(os.environ["BASE_URL"] + "/sqlite").text == "dirty"
