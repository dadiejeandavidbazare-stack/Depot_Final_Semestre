from io import BytesIO

import pandas as pd

MOIS_FR = {"janv": 1, "févr": 2, "mars": 3, "avr": 4, "mai": 5, "juin": 6,
           "juil": 7, "août": 8, "sept": 9, "oct": 10, "nov": 11, "déc": 12}


def to_dates(serie: pd.Series) -> pd.Series:
    """Convertit DATEPRD en vraies dates, y compris le format français « 07-avr-14 »."""
    if pd.api.types.is_datetime64_any_dtype(serie):
        return serie
    texte = serie.astype(str).str.strip()
    parts = texte.str.extract(r"^(\d{1,2})-([^-\d]+?)\.?-(\d{2})$")
    francaises = pd.to_datetime(
        dict(year=2000 + pd.to_numeric(parts[2]), month=parts[1].str.lower().map(MOIS_FR), day=pd.to_numeric(parts[0])),
        errors="coerce")
    return francaises.fillna(pd.to_datetime(texte.where(parts[0].isna()), errors="coerce"))


COLONNES = ['WELL_BORE_CODE', 'AVG_DOWNHOLE_PRESSURE', 'BORE_OIL_VOL', 'BORE_WAT_VOL']


def read_telemetry(source, nom: str) -> pd.DataFrame:
    """Lit un fichier importé : CSV (export Volve « ; » ou CSV « , ») ou Parquet."""
    if nom.lower().endswith('.parquet'):
        df = pd.read_parquet(source)
    else:
        brut = source.read()
        if b';' in brut.split(b'\n', 1)[0]:
            df = pd.read_csv(BytesIO(brut), sep=';', decimal=',', thousands=' ', encoding='ISO-8859-1')
        else:
            df = pd.read_csv(BytesIO(brut))
    df.columns = df.columns.str.upper()
    manquantes = [c for c in COLONNES if c not in df.columns]
    if manquantes:
        raise ValueError("Colonnes manquantes : " + ", ".join(manquantes))
    return df


def clean_and_process_telemetry(df: pd.DataFrame) -> pd.DataFrame:
    """
    Applique les filtres de nettoyage industriels et calcule le Water Cut.
    """
    # 1. Suppression des bruits de capteurs (valeurs négatives aberrantes)
    # Dans un puits, une moyenne de pression ou un volume de brut ne peuvent pas être négatifs.
    df_cleaned = df[
        (df['AVG_DOWNHOLE_PRESSURE'] >= 0) & 
        (df['BORE_OIL_VOL'] >= 0) & 
        (df['BORE_WAT_VOL'] >= 0)
    ].copy()
    
    # 2. Calcul du KPI pétrolier : Water Cut (%)
    # Formule : Volume d'eau / (Volume de Pétrole + Volume d'eau)
    # On ajoute 1e-5 (epsilon) au dénominateur pour éviter la division par zéro si le puits est fermé.
    total_volume = df_cleaned['BORE_OIL_VOL'] + df_cleaned['BORE_WAT_VOL']
    df_cleaned['WATER_CUT'] = (df_cleaned['BORE_WAT_VOL'] / (total_volume + 1e-5)) * 100
    
    # 3. Dates réelles, en ordre chronologique par puits
    if 'DATEPRD' in df_cleaned.columns:
        df_cleaned['DATEPRD'] = to_dates(df_cleaned['DATEPRD'])
        df_cleaned = df_cleaned.sort_values(['WELL_BORE_CODE', 'DATEPRD']) if 'WELL_BORE_CODE' in df_cleaned.columns else df_cleaned.sort_values('DATEPRD')

    return df_cleaned