import os
import os.path 
import pandas as pd
import pygsheets
import time
import warnings
import requests
import json
import numpy as np
import warnings
from tqdm import tqdm 
from io import BytesIO
from datetime import datetime, timedelta
from pandas.tseries.offsets import *
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

warnings.filterwarnings('ignore')
datetoday = datetime.now().strftime('%Y-%m-%d')
datetoday2 = datetime.now().strftime('%d%m%y')
path = os.path.dirname(os.path.realpath('__file__'))
gc = pygsheets.authorize('./client_secrets.json')
log_file_path = os.path.join(path, 'log files')
if log_file_path not in os.listdir(path):
    os.makedirs(log_file_path, exist_ok=True)
    print(f"Directory '{log_file_path}' created")
directory_path = os.path.join(log_file_path, datetoday)
if datetoday not in os.listdir(log_file_path):
    os.mkdir(directory_path, mode=0o755) 



def update_log(x, filename):
    log_file = os.path.join(directory_path, filename)
    with open(log_file, 'a') as log:
        log.write(f"{str(x)}\n")


def clear_log(filename):
    log_file = os.path.join(directory_path, filename)
    open(log_file, 'w').close()

def SeatalkNotify(message, tag_all=False):
    url = "https://openapi.seatalk.io/webhook/group/rdWPXDlaQSWmg7_BwzV8aw"
    headers = {'Content-Type': 'application/json'}
    json_data = {
        "tag": "text",
        "text": {
            "content": message , 
            'at_all': tag_all
        } 

    }
    response = requests.post(url, headers=headers, data=json.dumps(json_data))



file_name = 'receipt_tracker_refresh_log.txt' 
clear_log(file_name)

if f'{datetoday}-payment_received_report.csv' in os.listdir(directory_path):
    print('Import csv file : Success') 
    df_bdc = pd.read_csv(os.path.join(directory_path, f'{datetoday}-payment_received_report.csv'))
    df_bdc = df_bdc.fillna('') 
    df_bdc['Invoice Date (Actual)'] = pd.to_datetime(df_bdc['Invoice Date (Actual)'], format ='%d/%m/%Y').dt.strftime('%d-%b-%Y') 
    df_bdc['Invoice Due Date'] = pd.to_datetime(df_bdc['Invoice Due Date'], format='%d/%m/%Y').dt.strftime('%d-%b-%Y') 
else:
    print('File not found')
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}**   File not found', file_name) 
    
    with open(os.path.join(directory_path, file_name)) as f:
        log_text = f.readlines()
    msg = f'**[Auto Receipt : Refresh Tracker]**\n\n'
    for text in log_text: 
        msg += text
    SeatalkNotify(msg, tag_all=True)
    exit()

### Get Current Tracker Data 
url = "https://docs.google.com/spreadsheets/d/1tPXYY3PFfh3dXkWZSp77VmNcI0Gvt6nuhXC1yiMl608/edit"
tab_name = "Data"
wks = gc.open_by_url(url).worksheet_by_title(tab_name)
df_receipt_tracker = wks.get_as_df(start='A', end='ZZ', has_header=True, including_tailing_empty=False)


###  Get Invoice Journey Data 
url = "https://docs.google.com/spreadsheets/d/14eUqMO-9cD1d8vVW7IX9EJanV7ky9w84Gm89BV2O1dI/edit"
tab_name = "Invoice"
wks = gc.open_by_url(url).worksheet_by_title(tab_name)
df_temp = wks.get_as_df(start='A', end='A', has_header=True, including_tailing_empty=False)
df_temp2 = wks.get_as_df(start='H', end='H', has_header=True, including_tailing_empty=False)

df_invoice_journey = pd.concat([df_temp, df_temp2], axis=1)
df_invoice_journey.columns = ['Invoice Number', 'Invoice Journey']
df_invoice_journey = df_invoice_journey.rename(columns={'Transsaction Number': 'SBC Invoice ID'}) 

hb_url = 'https://docs.google.com/spreadsheets/d/1Lyo9Q44MBfbnyJU4FGdp1WLsJiC5geGACavmykWQQlU/edit'
tab_name = 'Commitment Tab v2'
df_temp = gc.open_by_url(hb_url).worksheet_by_title(tab_name).get_as_df(start='C', end='C', has_header=True, including_tailing_empty=False)
df_temp2 = gc.open_by_url(hb_url).worksheet_by_title(tab_name).get_as_df(start='F', end='F', has_header=True, including_tailing_empty=False)
df_temp3 = gc.open_by_url(hb_url).worksheet_by_title(tab_name).get_as_df(start='G', end='G', has_header=True, including_tailing_empty=False)
df_temp3.columns = ['is_active']
df_temp4 = gc.open_by_url(hb_url).worksheet_by_title(tab_name).get_as_df(start='Y', end='Y', has_header=True, including_tailing_empty=False)
df_hb = pd.concat([df_temp, df_temp2, df_temp3, df_temp4], axis=1)
df_hb = df_hb.fillna('')
df_hb = df_hb[df_hb['is_active'] != 'Inactive']
df_hb['Tax ID'] = df_hb['Tax ID'].astype(str).apply(lambda s : "0" + s if len(s) == 12 else s)
df_hb = df_hb.drop(columns=['is_active'])