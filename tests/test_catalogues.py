"""What a fetch does when a catalogue answers with less than it holds."""

from functools import partial

import httpx2
import pytest

from clima_peru.lareferencia import fetch_records
from clima_peru.paging import IncompleteError


@pytest.mark.parametrize(("given", "whole"), [(99, True), (98, False)])
def test_a_fetch_stops_when_a_catalogue_gives_far_less_than_it_announced(
    monkeypatch: pytest.MonkeyPatch, given: int, whole: bool
) -> None:
    def serve(_request: httpx2.Request) -> httpx2.Response:
        records = [{"rawData": {"id": f"PE_{number}"}} for number in range(given)]
        return httpx2.Response(200, json={"resultCount": 100, "records": records})

    served = partial(httpx2.Client, transport=httpx2.MockTransport(serve))
    monkeypatch.setattr(httpx2, "Client", served)

    if whole:
        assert len(fetch_records()) == given
    else:
        with pytest.raises(IncompleteError, match="announced 100 records and gave 98"):
            fetch_records()
