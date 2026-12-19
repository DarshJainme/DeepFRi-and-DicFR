from ai import cdas
import pandas as pd
from datetime import datetime
import numpy as np
# This function returns a dataframe containing Wind/MFI data. Unit of B fields are nT. Unit of `date_time` is UTC

def read_wind_mag(start, end):
    dataset = 'WI_H0_MFI'
    vlist = ['BGSE', 'BF1']
    data = cdas.get_data('sp_phys', dataset, datetime.strptime(str(start)[0:19], "%Y-%m-%d %H:%M:%S"), 
                         datetime.strptime(str(end)[0:19], "%Y-%m-%d %H:%M:%S"), variables=vlist)
    df = pd.DataFrame(data={'date_time':data['EPOCH'],
            'Bx':data['BX_(GSE)'],
            'By':data['BY_(GSE)'],
            'Bz':data['BZ_(GSE)']})
    df['B'] = np.sqrt(data['BX_(GSE)']**2 + data['BY_(GSE)']**2 + data['BZ_(GSE)']**2)
    df.set_index('date_time', inplace=True)
    df.where(df > -1.0e+29, np.nan, inplace=True)
    df.where(df < 1.0e+29, np.nan, inplace=True)
    return df
def read_wind_mag_GSM(start, end):
    dataset = 'WI_H0_MFI'
    vlist = ['BGSM', 'BF1']
    data = cdas.get_data('sp_phys', dataset, datetime.strptime(str(start)[0:19], "%Y-%m-%d %H:%M:%S"), 
                         datetime.strptime(str(end)[0:19], "%Y-%m-%d %H:%M:%S"), variables=vlist)
    df = pd.DataFrame(data={'date_time':data['EPOCH'],
            'Bx':data['BX_(GSM)'],
            'By':data['BY_(GSM)'],
            'Bz':data['BZ_(GSM)']})
    df['B'] = np.sqrt(data['BX_(GSM)']**2 + data['BY_(GSM)']**2 + data['BZ_(GSM)']**2)
    df.set_index('date_time', inplace=True)
    df.where(df > -1.0e+29, np.nan, inplace=True)
    df.where(df < 1.0e+29, np.nan, inplace=True)
    return df

def read_wind_mag_file(uploaded_file):
    content = uploaded_file.getvalue().decode(
        'utf-8-sig',
        errors='replace'
    )
    expected_header = [
        'EPOCH',
        'B',
        'BX_(GSM)',
        'BY_(GSM)',
        'BZ_(GSM)',
        'BX_(GSE)',
        'BY_(GSE)',
        'BZ_(GSE)'
    ]

    has_required_header = False

    for line in content.splitlines():

        fields = line.split()

        for i in range(len(fields) - len(expected_header) + 1):

            if fields[i:i + len(expected_header)] == expected_header:
                has_required_header = True
                break

        if has_required_header:
            break

    if not has_required_header:
        raise ValueError(
            "The uploaded file must contain CDAWeb GSE and GSM magnetic-field data."
        )

    gse_records = []
    gsm_records = []

    for line in content.splitlines():
        fields = line.split()

        if len(fields) != 9:
            continue

        timestamp = pd.to_datetime(
            fields[0] + ' ' + fields[1],
            format='%d-%m-%Y %H:%M:%S.%f',
            errors='coerce'
        )

        if pd.isna(timestamp):
            continue

        try:
            _, gsm_bx, gsm_by, gsm_bz, gse_bx, gse_by, gse_bz = map(float, fields[2:])
        except ValueError:
            continue

        gse_records.append((timestamp, gse_bx, gse_by, gse_bz))
        gsm_records.append((timestamp, gsm_bx, gsm_by, gsm_bz))

    if not gse_records:
        raise ValueError(
            "No valid 1-minute GSE and GSM magnetic-field records found."
        )

    wind_df = pd.DataFrame(
        gse_records,
        columns=['date_time', 'Bx', 'By', 'Bz']
    )

    gsm_df = pd.DataFrame(
        gsm_records,
        columns=['date_time', 'Bx', 'By', 'Bz']
    )

    for col in ['Bx', 'By', 'Bz']:
        wind_df[col] = wind_df[col].where(
            (wind_df[col] > -1.0e+29) & (wind_df[col] < 1.0e+29),
            np.nan
        )
        gsm_df[col] = gsm_df[col].where(
            (gsm_df[col] > -1.0e+29) & (gsm_df[col] < 1.0e+29),
            np.nan
        )

    wind_df['B'] = np.sqrt(
        wind_df['Bx']**2 + wind_df['By']**2 + wind_df['Bz']**2
    )

    wind_df.set_index('date_time', inplace=True)
    wind_df = wind_df.sort_index()

    gsm_df.set_index('date_time', inplace=True)
    gsm_df = gsm_df.sort_index()
    full_index = pd.date_range(
        start=wind_df.index.min(),
        end=wind_df.index.max(),
        freq='1min'
    )

    wind_df = wind_df.reindex(full_index)
    gsm_df = gsm_df.reindex(full_index)

    wind_df.index.name = 'date_time'
    gsm_df.index.name = 'date_time'

    return wind_df,gsm_df