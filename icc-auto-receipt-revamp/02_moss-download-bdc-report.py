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

file_name = 'download_bdc_report_log.txt'
clear_log(file_name)

# crsf_token = 'b3ae23d8-6b20-4144-a4f6-519b650d0b0e'    ### Moss 


wks = gc.open_by_url('https://docs.google.com/spreadsheets/d/1VbhP738gEZto_b56ZF6D9YfN1LszDW0P1BBxMzVVFX4/edit?') 
wks_sheet = wks.worksheet_by_title('Sheet1').get_as_df(start='A', end='ZZ')
bd_session = wks_sheet[(wks_sheet['account'] == 'icc@shopee.com') & (wks_sheet['note'] == 'bd-session')]['cookie'].iloc[0]
csrf_token = wks_sheet[(wks_sheet['account'] == 'icc@shopee.com') & (wks_sheet['note'] == 'csrf')]['cookie'].iloc[0]



resp = check_bdc()
if resp.status_code == 200:
    print("BDC Check Successful")
else:
    print("BDC Check Failed", resp.status_code, resp.text)
    update_log(f'**{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}**   cannot access bdc' , file_name)
    with open(os.path.join(directory_path, file_name)) as f:
        log_text = f.readlines()
    msg = f'**[Auto Receipt : Download BDC Report]**\n\n'
    for text in log_text:
        msg += text
    SeatalkNotify(msg)
    exit()

get_report = get_bdc_report()
print(get_report) 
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
        
        SeatalkNotify(msg) 
        
        break 


# print(bd_session ,  csrf_token )
