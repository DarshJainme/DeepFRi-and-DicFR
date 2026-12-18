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
        'BX_(GSE)',
        'BY_(GSE)',
        'BZ_(GSE)'
    ]

    has_gse_header = False

    for line in content.splitlines():

        fields = line.split()

        for i in range(len(fields) - len(expected_header) + 1):

            if fields[i:i + len(expected_header)] == expected_header:
                has_gse_header = True
                break

        if has_gse_header:
            break

    if not has_gse_header:
        raise ValueError(
            "The uploaded file must contain CDAWeb GSE magnetic-field data."
        )

    records = []

    for line in content.splitlines():
        fields = line.split()

        if len(fields) != 6:
            continue

        timestamp = pd.to_datetime(
            fields[0] + ' ' + fields[1],
            format='%d-%m-%Y %H:%M:%S.%f',
            errors='coerce'
        )

        if pd.isna(timestamp):
            continue

        try:
            _, bx, by, bz = map(float, fields[2:])
        except ValueError:
            continue

        records.append((timestamp, bx, by, bz))

    if not records:
        raise ValueError(
            "No valid 1-minute GSE magnetic-field records found."
        )

    df = pd.DataFrame(
        records,
        columns=['date_time', 'Bx', 'By', 'Bz']
    )

    for col in ['Bx', 'By', 'Bz']:
        df[col] = df[col].where(
            (df[col] > -1.0e+29) & (df[col] < 1.0e+29),
            np.nan
        )

    df['B'] = np.sqrt(
        df['Bx']**2 + df['By']**2 + df['Bz']**2
    )

    df.set_index('date_time', inplace=True)
    df = df.sort_index()

    full_index = pd.date_range(
        start=df.index.min(),
        end=df.index.max(),
        freq='1min'
    )

    df = df.reindex(full_index)
    df.index.name = 'date_time'

    return df