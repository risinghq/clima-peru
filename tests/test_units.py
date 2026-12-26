"""The weights of a study, in the units people use."""

import pytest

from clima_peru.units import in_plain_units


@pytest.mark.parametrize(
    ("written", "shown"),
    [
        ("210,7 Mg/ha", "210,7 toneladas por hectárea"),
        ("1,72 Mg C ha−1 año−1", "1,72 toneladas de carbono por hectárea al año"),
        ("más de 490 Mg de CO₂ por hectárea", "más de 490 toneladas de CO₂ por hectárea"),
        ("0,8 petagramos", "0,8 mil millones de toneladas"),
        ("2,4 Tg al año", "2,4 millones de toneladas al año"),
        ("30 mg de Mg/ha", "30 mg de Mg/ha"),
    ],
)
def test_weights_are_shown_in_tonnes(written: str, shown: str) -> None:
    assert in_plain_units(written) == shown
