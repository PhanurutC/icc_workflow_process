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


### Setting Folders and Environment 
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

###   2 --> 3 --> 1  


###  Function Negate the BDC Portal ### 

def check_bdc():
	url = f"https://bd-centre.shopee.com/api/admin/package/v1/pkg/commitment/list_all?CSRF_TOKEN={csrf_token}&region=TH"
	payload = {}
	headers = {
	'authority': 'bd-centre.shopee.com',
	'accept': 'application/json, text/plain, */*',
	'accept-language': 'en-US,en;q=0.9',
	'app-id': 'package_admin',
	'auth-code': 'a2f510278012a01c256d4edb58969eee',
	'bd-region': 'TH',
	'cookie': f'CSRF_TOKEN={csrf_token}; SPC_U=127763; bd-session={bd_session}',
	'referer': 'https://bd-centre.shopee.com/package/order',
	'request-time': '1695805936',
	'sec-ch-ua': '"Chromium";v="116", "Not)A;Brand";v="24", "Google Chrome";v="116"',
	'sec-ch-ua-mobile': '?0',
	'sec-ch-ua-platform': '"Windows"',
	'sec-fetch-dest': 'empty',
	'sec-fetch-mode': 'cors',
	'sec-fetch-site': 'same-origin',
	'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36'
	}
	response = requests.request("GET", url, headers=headers, data=payload)
	return response

def get_bdc_report():
    url = f"https://bd-centre.shopee.com/api/admin/package/v1/billing/billing_item/export_report_v2?CSRF_TOKEN={csrf_token}"

    headers = {
    'authority': 'bd-centre.shopee.com',
    'accept': 'application/json, text/plain, */*',
    'accept-language': 'en-US,en;q=0.9',
    'app-id': 'package_admin',
    'auth-code': 'a2f510278012a01c256d4edb58969eee',
    'bd-region': 'TH',
    'content-type': 'application/json;charset=UTF-8',
    'cookie': f'CSRF_TOKEN={csrf_token}; bd-session={bd_session}',
    'origin': 'https://bd-centre.shopee.com',
    'referer': 'https://bd-centre.shopee.com/package/billing/list',
    'request-time': '1708668147',
    'sc-fe-session': 'B6602CD01DF69A7F',
    'sc-fe-ver': '17.34723',
    'sec-ch-ua': '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
    }
    
    json_data = {
        'query': {
            'commitment_types': [],
            'billing_status': 5,
            'invoice_method': 1,
            'actual_invoice_date_start': '01/12/2024',
            'actual_invoice_date_end': pd.to_datetime(datetoday).strftime('%d/%m/%Y'),
        },
        'region': 'TH',
    }

    response = requests.request("POST", url, headers=headers, data=json.dumps(json_data))
    return response

def get_billing_task_id():
    url = f"https://bd-centre.shopee.com/api/admin/bd_center/v1/async_center/list_job/?CSRF_TOKEN={csrf_token}"

    payload = "{\"page\":1,\"size\":10}"
    headers = {
    'authority': 'bd-centre.shopee.com',
    'accept': 'application/json, text/plain, */*',
    'accept-language': 'en-US,en;q=0.9',
    'content-type': 'application/json;charset=UTF-8',
    'cookie': f'CSRF_TOKEN={csrf_token}; bd-nonce=incKzgBsYb; bd-session={bd_session}; SPC_U=112972',
    'origin': 'https://bd-centre.shopee.com',
    'referer': 'https://bd-centre.shopee.com/toolkit/export/centre',
    'sc-fe-session': 'EA5A705DBD8B47ED',
    'sc-fe-ver': '17.34723',
    'sec-ch-ua': '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
    }

    response = requests.request("POST", url, headers=headers, data=payload)
    return response

def download_billing(job_id):
  url = f"https://bd-centre.shopee.com/api/admin/bd_center/v1/async_center/download_file/?CSRF_TOKEN={csrf_token}&job_id={job_id}"

  payload = {}
  headers = {
    'authority': 'bd-centre.shopee.com',
    'accept': 'application/json, text/plain, */*',
    'accept-language': 'en-US,en;q=0.9',
    'cookie': f'CSRF_TOKEN={csrf_token}; bd-nonce=incKzgBsYb; bd-session={bd_session}; SPC_U=112972',
    'referer': 'https://bd-centre.shopee.com/toolkit/export/centre',
    'sc-fe-session': 'EA5A705DBD8B47ED',
    'sc-fe-ver': '17.34723',
    'sec-ch-ua': '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
  }

  response = requests.request("GET", url, headers=headers, data=payload)
  return response 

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


#### Function for calculate next monday ####
def next_monday_after_given_date():
    given_date = datetime(2025,3,7)
    today = datetime.today() 
    if today <= given_date:
        today = given_date + timedelta(days=1)
    days_ahead = 7 - today.weekday() if today.weekday() != 0 else 7 
    next_monday = today + timedelta(days=days_ahead) 
    return pd.to_datetime(next_monday.date().strftime('%d-%b-%Y'))



### Google Function ### 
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

def getAllfiles(days_lookback=4):
    drive_service =check_drive_service() 

    if drive_service:
        driveId = '1t5VKWxWvTMJjNrVc7ynWiHK9tPreMdQ_' 
        all_files = [] 
        page_token = None 
        startDate = (datetime.now() - timedelta(days=days_lookback)).isoformat() + 'Z'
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


SCOPES = ['https://www.googleapis.com/auth/drive']
file_name = 'refresh_receipt_tracker_log.txt'
clear_log(file_name)


wks = gc.open_by_url('https://docs.google.com/spreadsheets/d/1VbhP738gEZto_b56ZF6D9YfN1LszDW0P1BBxMzVVFX4/edit?') 
wks_sheet = wks.worksheet_by_title('Sheet1').get_as_df(start='A', end='ZZ')
bd_session = wks_sheet[(wks_sheet['account'] == 'icc@shopee.com') & (wks_sheet['note'] == 'bd-session')]['cookie'].iloc[0]
csrf_token = wks_sheet[(wks_sheet['account'] == 'icc@shopee.com') & (wks_sheet['note'] == 'csrf')]['cookie'].iloc[0]
resp = check_bdc() 
if resp.status_code == 200:
    print("BDC Check Successful")
else:
    print("BDC Check Failed", resp.status_code, resp.text)
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}**   cannot access bdc', file_name)
    with open(os.path.join(directory_path, file_name)) as f:
        log_text = f.readlines()
    msg = f'**[Auto Receipt : [New] Refresh Tracker]**\n\n'
    for text in log_text:
        msg += text
    SeatalkNotify(msg, tag_all=True)
    exit()

try:
    get_report = get_bdc_report() 
    while True: 
        get_task_id = get_billing_task_id() 
        job_id = get_task_id.json()['items'][0]['job_id'] 
        job_state = get_task_id.json()['items'][0]['job_state'] 

        print(f'Job ID : {job_id} , Job State : {job_state}')
        if job_state == 2: 
            billing_files = download_billing(job_id=job_id) 
            billing_content = billing_files.content 
            time.sleep(5)
            df_bill = pd.read_excel(BytesIO(billing_content)) 
            df_bill.to_csv(os.path.join(directory_path, f"{datetoday}-payment_received_report.csv"), index=False)

            print(f'Job ID : {job_id} , Job State : {job_state}')

            update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}**   Download BDC Report : Completed' , file_name) 

            with open(os.path.join(directory_path, file_name)) as f:
                log_text = f.readlines()
            msg = f"**[Auto Receipt : Download BDC Report]**\n\n"
            for text in log_text:
                msg += text 
            break 
except Exception as e:
    print(e)
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Download BDC Report : Failed', file_name)
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : {e}', file_name)
    with open(os.path.join(directory_path, file_name)) as f:
        log_text = f.readlines()

    msg = f"**[Auto Receipt : Download BDC Report]**\n\n"
    for text in log_text:
        msg += text

    SeatalkNotify(msg)
    exit()


#######   Process Refresh Data  ######## 
with open(os.path.join(directory_path, file_name)) as f:
    log_text = f.readlines() 
msg = f'**[Auto Receipt : Refresh Tracker]**\n\n' 
for text in log_text:
    msg += text 
update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}**   Start Processing Refresh Data', file_name) 

try:
    if f'{datetoday}-payment_received_report.csv' in os.listdir(directory_path):
        print('Import CSV file : Success') 
        df_bdc = pd.read_csv(os.path.join(directory_path, f'{datetoday}-payment_received_report.csv'))
        df_bdc = df_bdc.fillna('') 
        df_bdc['Invoice Date (Actual)'] = pd.to_datetime(df_bdc['Invoice Date (Actual)'], format ='%d/%m/%Y').dt.strftime('%d-%b-%Y') 
        df_bdc['Invoice Due Date'] = pd.to_datetime(df_bdc['Invoice Due Date'], format='%d/%m/%Y').dt.strftime('%d-%b-%Y')
        update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}**   Read CSV File : Success with {df_bdc.shape[0]} Rows', file_name)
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
    
    ### Get Current Tracker Data ###  
    url = "https://docs.google.com/spreadsheets/d/1tPXYY3PFfh3dXkWZSp77VmNcI0Gvt6nuhXC1yiMl608/edit"
    tab_name = "Data"
    wks = gc.open_by_url(url).worksheet_by_title(tab_name)
    df_receipt_tracker = wks.get_as_df(start='A', end='ZZ', has_header=True, including_tailing_empty=False) 

    ### Get Invoice Journey Data ###
    url = "https://docs.google.com/spreadsheets/d/14eUqMO-9cD1d8vVW7IX9EJanV7ky9w84Gm89BV2O1dI/edit"
    tab_name = "Invoice"
    wks = gc.open_by_url(url).worksheet_by_title(tab_name)
    df_temp = wks.get_as_df(start='A', end='A', has_header=True, including_tailing_empty=False)
    df_temp2 = wks.get_as_df(start='H', end='H', has_header=True, including_tailing_empty=False)

    df_inv_journey = pd.concat([df_temp, df_temp2], axis=1)
    df_inv_journey = df_inv_journey.rename(columns={'Transaction Number' : 'SBC Invoice ID'})

    ### GET HB Data ### 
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

    hb_url = 'https://docs.google.com/spreadsheets/d/1ixQkPZoHVNxcd5rLaiYu0uHFCxZaGavHTXV8nBA2M_0/edit'
    tab_name = 'Console Tracker'

    df_temp = gc.open_by_url(hb_url).worksheet_by_title(tab_name).get_as_df(start='F', end='F', has_header=True, including_tailing_empty=False)
    df_temp2 = gc.open_by_url(hb_url).worksheet_by_title(tab_name).get_as_df(start='M', end='M', has_header=True, including_tailing_empty=False)
    df_temp3 = gc.open_by_url(hb_url).worksheet_by_title(tab_name).get_as_df(start='P', end='Q', has_header=True, including_tailing_empty=False)
    df_temp4 = gc.open_by_url(hb_url).worksheet_by_title(tab_name).get_as_df(start='V', end='V', has_header=True, including_tailing_empty=False)
    df_temp5 = gc.open_by_url(hb_url).worksheet_by_title(tab_name).get_as_df(start='X', end='X', has_header=True, including_tailing_empty=False)

    df_console = pd.concat([df_temp, df_temp2, df_temp3, df_temp4, df_temp5], axis=1)
    df_console.columns = df_console.iloc[0]
    df_console = df_console.iloc[1:,]
    df_console['Tax ID'] = df_console['Tax ID'].astype(str).apply(lambda s : "0" + s if len(s) == 12 else s)

    df_info_merge = df_console.merge(df_hb, on=['Shop ID', 'Tax ID'], how='left')
    df_info_merge = df_info_merge.fillna('')
    filter_columns = \
        [
            'Order ID', 
            'Order Status',
            'Billing ID', 
            'Billing Status',
            'Commitment',
            'Billing Amount (After Tax)',
            'Shop ID',
            'Shop Username',
            'Tax Registration Number',
            'Company name',
            'Billing Description',
            'SBC Invoice ID',
            'Invoice Date (Actual)',
            'Invoice Due Date',
        ] 
    ### Raw From BDC Join With All Source tracker 
    df_bdc_filter = df_bdc[filter_columns]
    df_bdc_filter['concat'] = df_bdc_filter['Order ID'].astype(str) + ' - ' + df_bdc_filter['Commitment'] 
    df_bdc_filter = df_bdc_filter.rename(columns={'Tax Registration Number': 'Tax ID'})

    df_merge = df_bdc_filter.merge(df_info_merge, on=['Shop ID', 'Tax ID'], how='left') 
    df_merge = df_merge.fillna('') 

    df_merge2 = df_merge.merge(df_inv_journey, on='SBC Invoice ID', how='left') 
    df_merge2 = df_merge2.fillna('') 


    df_current = df_receipt_tracker[['Invoice Number', 'Receipt Number', 'Receipt files', 'Cut off date', 'Send Status', 'Send Timestamp']]
    df_current = df_current.rename(columns={'Invoice Number' : 'SBC Invoice ID'}) 

    df_merge3 = df_merge2.merge(df_current , on='SBC Invoice ID', how='left') 
    df_merge3 = df_merge3.fillna('') 
    df_merge3['Final Cut off date'] = df_merge3['Cut off date'].apply(lambda s : next_monday_after_given_date() if s == '' else s)
    df_merge3['Tax ID'] = df_merge3['Tax ID'].astype(str).apply(lambda s: "'0" + s if len(s) == 12 else "'" + s)
    # df_merge3.to_csv(os.path.join(directory_path, f'{datetoday}-test3_merge3.csv'), index=False)
    # df_merge3
    reorder_columns = [
        'Order ID',   ### from bdc 
        'Order Status', ### from bdc 
        'Billing ID',  ### from bdc
        'Billing Status',  ### from bdc
        'Commitment' ,  ### from bdc
        'Billing Amount (After Tax)', ### from bdc 
        'Shop ID' , ### from bdc 
        'Shop Username' , ### from bdc 
        'Tax ID' , ### from bdc 
        'Company name' , ### from bdc 
        'Billing Description' , ### from bdc 
        'SBC Invoice ID' ,  ### from bdc 
        'Receipt Number' ,  ### from AR receipt 
        'Receipt files' ,  ### from AR receipt  
        'Tax invoice date',
        'Invoice Date (Actual)' , ### from bdc 
        'Invoice Due Date' , ### from bdc 
        'ICC PIC' , ### from hb 
        'ICC Cluster' , ### from hb 
        'Shop_company_id_request' , ### from hb 
        'Send Type' , ### from hb 
        'Seller email' , ### from hb 
        'concat' , ### from bdc 
        'Send Status' , ### from current data 
        'Send Timestamp' , ### from current data  
    ]

    df_merge4_final = df_merge3[reorder_columns]
    df_merge4_final.to_csv(os.path.join(directory_path, f'{datetoday}-receipt_tracker_refresh_raw.csv'), index=False) 
    
    if len(df_merge4_final) == len(df_bdc):
        print(f'Total rows final file : {len(df_merge4_final)} ----    Total rows beginning file : {len(df_bdc)}')
        update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}**   Process Refresh Data : Success', file_name) 
    else:
        update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}**   Process Refresh Data : Failed with Final File : {len(df_merge4_final)} ----    Beginning File : {len(df_bdc)}', file_name)
        with open(os.path.join(directory_path, file_name)) as f:
            log_text = f.readlines()
        msg = f'**[Auto Receipt : Refresh Tracker]**\n\n'
        for text in log_text:
            msg += text
        SeatalkNotify(msg, tag_all=True)
        exit()
    df_info_merge = df_info_merge.to_csv(os.path.join(directory_path, f'{datetoday}-console_tracker.csv'), index=False) 
except Exception as e:
    print(e)
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Process Refresh Data : Failed with error: {e}', file_name)
    with open(os.path.join(directory_path, file_name)) as f:
        log_text = f.readlines()
    msg = f'**[Auto Receipt : Refresh Tracker]**\n\n'
    for text in log_text:
        msg += text
    SeatalkNotify(msg, tag_all=True)
    exit()



with open(os.path.join(directory_path, file_name)) as f:
    log_text = f.readlines() 
msg = f'**[Auto Receipt : Attach Receipt File]**\n\n' 
for text in log_text:
    msg += text 
update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}**   Start Processing Attach Receipt File', file_name) 


try:
    print('Import Date:' , datetoday2) 
    df_files = pd.DataFrame(getAllfiles(days_lookback=4)) 
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Import files : Completed with {len(df_files)} Invoices to be checking', file_name) 

    df_files.to_csv(os.path.join(directory_path, f'{datetoday}-receipt-files.csv'), index=False)  
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Export files : Completed', file_name) 
    time.sleep(10) 

    df_files_received = pd.read_csv(os.path.join(directory_path, f'{datetoday}-receipt-files.csv'))  
    df_receipt_upload =  df_files_received.copy() 
    df_receipt_upload['Invoice Number'] = df_receipt_upload['name'].apply(lambda x: x.split('-User')[0].split(':')[-1])
    df_receipt_upload['RN'] = df_receipt_upload['name'].apply(lambda s : s.split('-ID:')[0].split(':')[-1])
    df_receipt_upload['Shop Username'] = df_receipt_upload['name'].apply(lambda s : s.split('-Comp:')[0].split(':')[-1])
    df_receipt_upload['Company Name'] = df_receipt_upload['name'].apply(lambda s : s.split('-dl:')[0].split(':')[-1].split('-dl')[0])
    df_receipt_upload['Download Date'] = df_receipt_upload['name'].apply(lambda s : s.split('-dl:')[0].split(':')[-1].split('-dl')[1])

    df_receipt_upload = df_receipt_upload.sort_values(by='Download Date' , ascending=False) 
    df_receipt_upload.drop_duplicates(subset=['RN', 'Invoice Number'], keep='first', inplace=True)

    df_receipt_upload.to_csv(os.path.join(directory_path, f'{datetoday} - receipt_upload_final.csv'), index=False)
    df_receipt_final = df_receipt_upload[['Invoice Number', 'RN', 'name','webViewLink', 'webContentLink']]
    df_receipt_final['Invoice Number'] = df_receipt_final['Invoice Number'].astype(int)
    df_receipt_final = df_receipt_final.rename(columns={'webViewLink': 'url', 'Invoice Number': 'SBC Invoice ID'})
    df_receipt_final = df_receipt_final[['SBC Invoice ID', 'RN', 'url']] 
    
    #### Copy From Data Top Process #### 
    df_merge4_final = pd.read_csv(os.path.join(directory_path, f'{datetoday}-receipt_tracker_refresh_raw.csv'))
    df_receipt_tracker = df_merge4_final.copy()
    df_receipt_merge = df_receipt_tracker.merge(df_receipt_final, on='SBC Invoice ID', how='left')
    df_receipt_merge = df_receipt_merge.fillna('') 

    #### Merge File And Adjusted #####
    df_receipt_merge['Final RN'] = np.where(df_receipt_merge['Receipt Number'] != '', df_receipt_merge['Receipt Number'], df_receipt_merge['RN'])
    df_receipt_merge['Final files'] = np.where(df_receipt_merge['Receipt files'] != '', df_receipt_merge['Receipt files'], df_receipt_merge['url'])
    df_receipt_merge['Send Status'] = np.where((df_receipt_merge['Send Status'] == '') & (df_receipt_merge['Final RN'] != ''), "Yes", df_receipt_merge['Send Status'])
    df_receipt_merge['Send Timestamp'] = np.where((df_receipt_merge['Send Timestamp'] == '') & (df_receipt_merge['Final RN'] != ''), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), df_receipt_merge['Send Timestamp'])

    final_filter_columns = [
        'Order ID',   ### from bdc 
        'Order Status', ### from bdc 
        'Billing ID',  ### from bdc
        'Billing Status',  ### from bdc
        'Commitment' ,  ### from bdc
        'Billing Amount (After Tax)', ### from bdc 
        'Shop ID' , ### from bdc 
        'Shop Username' , ### from bdc 
        'Tax ID' , ### from bdc (not 'Tax Registration Number')
        'Company name' , ### from bdc 
        'Billing Description' , ### from bdc 
        'SBC Invoice ID' ,  ### from bdc 
        'Final RN' ,  ### from AR receipt 
        'Final files' ,  ### from AR receipt  
        'Tax invoice date' ,  ### checking (not 'Receipt Date')
        'Invoice Date (Actual)' , ### from bdc 
        'Invoice Due Date' , ### from bdc 
        'ICC PIC' , ### from hb 
        'ICC Cluster' , ### from hb (not 'Cluster')
        'Shop_company_id_request' , ### from hb (not 'Company ID')
        'Send Type' , ### from hb 
        'Seller email' , ### from hb 
        'concat' , ### from bdc 
        'Send Status' , ### from current data 
        'Send Timestamp' , ### from current data  
    ]
    df_receipt_merge_final_paste = df_receipt_merge[final_filter_columns]
   
    if df_receipt_merge_final_paste.shape[0] == df_receipt_tracker.shape[0]: 
        print('row are all equal')
        update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Process Attach Receipt File : Success with {df_receipt_merge_final_paste.shape[0]} rows', file_name) 
    else:
        print('row are not equal') 
        update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Process Attach Receipt File : Failed with {df_receipt_merge_final_paste.shape[0]} rows and {df_receipt_tracker.shape[0]} rows', file_name) 

        with open(os.path.join(directory_path, file_name)) as f:
            log_text = f.readlines()
        msg = f'**[Auto Receipt : Attach Receipt File]**\n\n'
        for text in log_text:
            msg += text
        SeatalkNotify(msg, tag_all=True)
        exit()
    # Update Google Sheets with final data
    url = "https://docs.google.com/spreadsheets/d/1r4qIVpLMsUIm8N1-jcom-WfA8SUwXI8goso_K0HWOYw/" 
    tab_name = "Data"
    wks = gc.open_by_url(url).worksheet_by_title(tab_name) 
    wks.clear(start='A2', end='Z1000000')
    time.sleep(5) 
    wks.set_dataframe(df_receipt_merge_final_paste, start='A1', copy_head=True, fit=True)
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Upload to Google Sheets : Success', file_name)
    
    # Send final notification
    with open(os.path.join(directory_path, file_name)) as f:
        log_text = f.readlines()
    msg = f'**[Auto Receipt : [New] Refresh Tracker Complete]**\n\n'
    for text in log_text:
        msg += text
    # SeatalkNotify(msg, tag_all=False)
    
except Exception as e:
    print(e)
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}** : Process Attach Receipt File : Failed with error: {e}', file_name)
    with open(os.path.join(directory_path, file_name)) as f:
        log_text = f.readlines()
    msg = f'**[Auto Receipt : Attach Receipt File]**\n\n'
    for text in log_text:
        msg += text
    SeatalkNotify(msg, tag_all=True)


