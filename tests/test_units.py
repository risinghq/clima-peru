"""The numbers and weights of a study, in the form people use."""

import pytest

from clima_peru.units import in_plain_form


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
    assert in_plain_form(written) == shown


@pytest.mark.parametrize(
    ("written", "shown"),
    [
        ("perdió 2,774,562 hectáreas", "perdió 2\u00a0774\u00a0562 hectáreas"),
        ("hasta 1.500 metros.", "hasta 1\u00a0500 metros."),
        ("$ 22.250.580,00", "$ 22\u00a0250\u00a0580,00"),
        ("de 0.289 a 0,440", "de 0.289 a 0,440"),
        ("0,009 m³/s y 7,197 toneladas", "0,009 m³/s y 7,197 toneladas"),
        ("el clon CIP387096.2 con RCP8.5", "el clon CIP387096.2 con RCP8.5"),
    ],
)
def test_only_what_is_sure_to_be_thousands_is_grouped(written: str, shown: str) -> None:
    assert in_plain_form(written) == shown
