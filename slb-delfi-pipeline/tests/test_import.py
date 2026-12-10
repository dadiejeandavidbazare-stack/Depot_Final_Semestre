"""L'import manuel doit passer par le même nettoyage que le pipeline."""
import io
import os
import sys
import textwrap
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("MINIO_ROOT_USER", "test")
os.environ.setdefault("MINIO_ROOT_PASSWORD", "test-local")

from src.transformer import clean_and_process_telemetry, read_telemetry  # noqa: E402

# format de l'export Volve : « ; », virgule décimale, dates françaises, ordre quelconque
CSV = """DATEPRD;WELL_BORE_CODE;AVG_DOWNHOLE_PRESSURE;AVG_DOWNHOLE_TEMPERATURE;BORE_OIL_VOL;BORE_WAT_VOL
02-mai-14;PUITS-A;250,0;100,0;1 000,5;100,0
07-avr-14;PUITS-A;240,0;102,0;500,0;500,0
08-avr-14;PUITS-A;-5,0;101,0;9 999,0;0,0
09-avr-14;PUITS-A;;101,0;8 888,0;0,0
10-avr-14;PUITS-A;245,0;101,0;-1,0;0,0
""".encode("ISO-8859-1")


def test_nettoyage_du_fichier_importe():
    df = clean_and_process_telemetry(read_telemetry(io.BytesIO(CSV), "export.csv"))
    # pression négative, pression absente et volume négatif écartés
    assert len(df) == 2
    assert [d.strftime("%Y-%m-%d") for d in df["DATEPRD"]] == ["2014-04-07", "2014-05-02"]
    assert df["BORE_OIL_VOL"].sum() == pytest.approx(1500.5)
    assert list(df["WATER_CUT"].round(1)) == [50.0, 9.1]


def test_colonnes_manquantes():
    with pytest.raises(ValueError, match="BORE_OIL_VOL"):
        read_telemetry(io.BytesIO(b"DATEPRD,WELL_BORE_CODE\n2014-04-07,A\n"), "x.csv")


def lancer_application(contenu):
    """Ouvre app.py sans stockage S3, avec `contenu` déposé dans le champ d'import."""
    script = textwrap.dedent(f"""
        import io, sys, boto3, streamlit as st
        sys.path.insert(0, {str(ROOT)!r})

        def hors_ligne(*a, **k):
            raise OSError("stockage indisponible")

        class Fichier(io.BytesIO):
            name = "export.csv"

        boto3.client = hors_ligne
        st.file_uploader = lambda *a, **k: Fichier({contenu!r})
        chemin = {str(ROOT / "app.py")!r}
        exec(compile(open(chemin, encoding="utf-8").read(), chemin, "exec"), {{"__name__": "__main__"}})
    """)
    return AppTest.from_string(script, default_timeout=60).run()


def test_import_dans_l_application():
    at = lancer_application(CSV)
    assert not at.exception, [e.value for e in at.exception]
    page = " ".join(m.value for m in at.markdown)
    assert "1,500" in page or "1,501" in page  # total d'huile après nettoyage
    assert "Sm³" in page and "bbl" not in page
    assert len(at.dataframe[0].value) == 2


def test_fichier_inutilisable_signale():
    at = lancer_application(b"a,b\n1,2\n")
    assert not at.exception
    assert any("Colonnes manquantes" in e.value for e in at.error)
    assert not at.tabs
