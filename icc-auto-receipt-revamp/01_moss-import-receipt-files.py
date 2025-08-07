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
gc = pygsheets.authorize('./client_secrets.json')
datetoday = datetime.now().strftime('%Y-%m-%d')
datetoday2 = (datetime.now() - timedelta(days=1)).strftime('%d%m%y')
path = os.path.dirname(os.path.realpath('__file__'))


log_file_path = os.path.join(path, 'log files')
if log_file_path not in os.listdir(path):
    os.makedirs(log_file_path, exist_ok=True)
    print(f"Directory '{log_file_path}' created")
directory_path = os.path.join(log_file_path, datetoday)
if datetoday not in os.listdir(log_file_path):
    os.mkdir(directory_path, mode=0o755)
    print(f"Directory '{datetoday}' created")
# --- CORRECTED AUTHENTICATION BLOCK ---



# Check for a saved credentials file and load it

SCOPES = ['https://www.googleapis.com/auth/drive']


def check_drive_service(): 
    creds = None 
    if os.path.exists('token.json'): 
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        creds.refresh(Request())
    else:
        flow = InstalledAppFlow.from_client_secrets_file('client_secrets.json', SCOPES)
        creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    try:
        service = build('drive', 'v3', credentials=creds)
        return service 
    except HttpError as error:
        print(f'An error occurred: {error}')
        return None 



def getAllfiles():
    drive_service =check_drive_service() 

    if drive_service:
        driveId = '1t5VKWxWvTMJjNrVc7ynWiHK9tPreMdQ_' 
        all_files = [] 
        page_token = None 
        startDate = (datetime.now() - timedelta(days=2)).isoformat() + 'Z'
        endDate = datetime.now().isoformat() + 'Z' 
        page = 0
        max_retries =  3
        while True:
            for retry_attempt in range(max_retries + 1): 
                try:
                    query = (
                            f"'{driveId}' in parents and" 
                            f"createdTime > '{startDate}' and createdTime < '{endDate}'"
                        )
                    results = drive_service.files().list(
                        q=query,
                        corpora='allDrives',
                        includeItemsFromAllDrives=True,
                        supportsAllDrives=True,
                        fields="nextPageToken, files(id , name , createdTime, mimeType, webViewLink, webContentLink)",
                        pageToken=page_token
                    ).execute()
                    break 
                except HttpError as error:
                    if error.resp.status in [500, 503] and retry_attempt < max_retries:
                        print(f"Error 500/503 on page {page}. Retrying attempt {retry_attempt + 1} of {max_retries}...")
                        time.sleep(2 ** retry_attempt)  # Exponential backoff
                    else:
                        print(f"Max retries reached or unrecoverable error for page {page}. Giving up.")
                        raise # Re-raise the exception to stop the entire function
            item = results.get('files', [])
            all_files.extend(item)
            page_token = results.get('nextPageToken', None)
            print(f"Found {len(item)} files in this page {page}.") 
            page += 1
            if not page_token:
                    break
        if not all_files:
            print('No files found.')
    return all_files


def checkfile(file_name):
    drive_service = check_drive_service()
    if drive_service:

        driveId = '1t5VKWxWvTMJjNrVc7ynWiHK9tPreMdQ_' 
        query = (
        f"'{driveId}' in parents and name contains '{file_name}'"
    )
        results = drive_service.files().list(
            q=query,
            corpora='allDrives',
            includeItemsFromAllDrives=True,
            supportsAllDrives=True,
            fields="nextPageToken, files(id , name , createdTime, mimeType, webViewLink, webContentLink)"
        ).execute()        
        item = results.get('files', [])
        if item:
            print(f"File '{file_name}' exists in the drive.")
            return True
        else:
            print(f"File '{file_name}' does not exist in the drive.")
            return False

def SeatalkNotify(message):
    url = "https://openapi.seatalk.io/webhook/group/rdWPXDlaQSWmg7_BwzV8aw"
    headers = {'Content-Type': 'application/json'}
    json_data = {
        "tag": "text",
        "text": {
            "content": message
        }
    }
    response = requests.post(url, headers=headers, data=json.dumps(json_data))

def update_log(x, filename):
    log_file = os.path.join(directory_path, filename)
    with open(log_file, 'a') as log:
        log.write(f"{str(x)}\n")


def clear_log(filename):
    log_file = os.path.join(directory_path, filename)
    open(log_file, 'w').close()

file_name = 'import_receipt_files_log.txt'
clear_log(file_name)



try:
    print('Import Date :' , datetoday2)
    df_files = pd.DataFrame(getAllfiles()) 
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Import files : Completed with {len(df_files)} Invoices to be checking', file_name)  
    
    df_files.to_csv(f"{datetoday}-all_files.csv", index=False)
    time.sleep(10)
    df_files_received =  pd.read_csv(f"{datetoday}-all_files.csv")


    ###  Clean Columns Receipt Number, Shop Username, Company Name, Download Date

    df_receipt_upload =  df_files_received.copy() 
    df_receipt_upload['Invoice Number'] = df_receipt_upload['name'].apply(lambda x: x.split('-User')[0].split(':')[-1])
    df_receipt_upload['RN'] = df_receipt_upload['name'].apply(lambda s : s.split('-ID:')[0].split(':')[-1])
    df_receipt_upload['Shop Username'] = df_receipt_upload['name'].apply(lambda s : s.split('-Comp:')[0].split(':')[-1])
    df_receipt_upload['Company Name'] = df_receipt_upload['name'].apply(lambda s : s.split('-dl:')[0].split(':')[-1].split('-dl')[0])
    df_receipt_upload['Download Date'] = df_receipt_upload['name'].apply(lambda s : s.split('-dl:')[0].split(':')[-1].split('-dl')[1])

    df_receipt_upload = df_receipt_upload.sort_values(by='Download Date' , ascending=False) 
    df_receipt_upload.drop_duplicates(subset=['RN', 'Invoice Number'], keep='first', inplace=True)

    df_receipt_upload.to_csv(os.path.join(directory_path, f'{datetoday} - receipt_upload.csv'), index=False) 


    df_receipt_final = df_receipt_upload[['Invoice Number', 'RN', 'name','webViewLink', 'webContentLink']]
    df_receipt_final['Invoice Number'] = df_receipt_final['Invoice Number'].astype(int)
    df_receipt_final = df_receipt_final.rename(columns={'webViewLink': 'url'})
    df_receipt_final = df_receipt_final[['Invoice Number', 'RN', 'url']]


    url =  'https://docs.google.com/spreadsheets/d/1r4qIVpLMsUIm8N1-jcom-WfA8SUwXI8goso_K0HWOYw' 
    tab_name = 'Data' 
    wks = gc.open_by_url(url).worksheet_by_title(tab_name) 

    df_receipt_tracker = wks.get_as_df(start='A', end='ZZ', has_header=True, including_tailing_empty=False) 

    df_receipt_merge = df_receipt_tracker.merge(df_receipt_final, on='Invoice Number', how='left')
    df_receipt_merge = df_receipt_merge.fillna('') 


    df_receipt_merge['Final RN'] = np.where(df_receipt_merge['Receipt Number'] != '', df_receipt_merge['Receipt Number'], df_receipt_merge['RN'])
    df_receipt_merge['Final files'] = np.where(df_receipt_merge['Receipt files'] != '', df_receipt_merge['Receipt files'], df_receipt_merge['url'])
    df_receipt_merge_final = df_receipt_merge[['Invoice Number', 'Final RN', 'Final files']]
    df_receipt_merge_final = df_receipt_merge_final.rename(columns={'Invoice Number': 'SBC Invoice ID'})
    df_receipt_merge_final_paste = df_receipt_merge_final[['Final RN', 'Final files']]

    if df_receipt_merge_final_paste.shape[0] == df_receipt_tracker.shape[0]:
        print('row are all equal')
    else:
        print('row are not equal')
        update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : row are not equal, please check', file_name)

        with open(os.path.join(directory_path, file_name)) as f:
            log_text = f.readlines() 
        msg = f"**[Auto Receipt : Import receipt files]**\n\n"
        for text in log_text:
            msg += text
        SeatalkNotify(msg)
        exit()

    url = "https://docs.google.com/spreadsheets/d/1r4qIVpLMsUIm8N1-jcom-WfA8SUwXI8goso_K0HWOYw/edit"
    tab_name = 'Data'    
    wks = gc.open_by_url(url).worksheet_by_title(tab_name)    
    wks.clear(start='M2', end='N1000000')
    time.sleep(3)
    wks.set_dataframe(df_receipt_merge_final_paste, start='M2', copy_head=False, nan='')

    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Import files : Completed', file_name)
    update_log(f'**', file_name)
    with open(os.path.join(directory_path, file_name)) as f:
        log_text = f.readlines()
    msg = f"**[Auto Receipt : Import receipt files]**\n\n"
    for text in log_text:
        msg += text 
    SeatalkNotify(msg) 
except Exception as e: 

    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Import files : Failed', file_name) 
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : {e}', file_name) 

    with open(os.path.join(directory_path, file_name)) as f:
        log_text = f.readlines()
    msg = f"**[Auto Receipt : Import receipt files]**\n\n"
    for text in log_text:
        msg += text
    SeatalkNotify(msg)
    exit()

# df_receipt_merge['Final RN'] = np.where(df_receipt_merge['Receipt Number'] != '', df_receipt_merge['Receipt Number'], df_receipt_merge['RN'])