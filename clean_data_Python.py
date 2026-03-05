# -*- coding: utf-8 -*-
"""
Created on Monday 1/26/2025   

@author: Sharon Faust

This is the first step of the cleaning and preprocessing. The resulting csv file will be passed into R for additional preprocessing.
"""


import pandas as pd
import os
from pathlib import Path

#confirm path and set as needed
path = os.getcwd()
base_path = Path(r"C:\Users\12624\SFOneDrive\OneDrive\UWO - Data Science Masters\DS785 - Capstone\Code")
os.path.exists(base_path)

#read the data and check datatypes for each input file
input_file = "tx_log.csv"     
trans_df = pd.read_csv(f"{base_path}/{input_file}")
trans_df.head()
trans_df.dtypes

input_file = "accounts.csv"     
account_df = pd.read_csv(f"{base_path}/{input_file}")
account_df.head()
account_df.dtypes

input_file = "alert_members.csv"     
alerts_df = pd.read_csv(f"{base_path}/{input_file}")
alerts_df.head()
alerts_df.dtypes

#transaction review - inital review done in spider variable explorer
#followed by additional value & count reviews
trans_df.isna().sum()
trans_df["isSAR"].value_counts()
trans_df["type"].value_counts()
trans_df["step"].value_counts()
trans_df[trans_df.duplicated(keep=False)]

#account review
#doesn't offer much. Is there usable variation with these fields? - results show no 
account_df.isna().sum()
account_df["COUNTRY"].value_counts()
account_df["ACCOUNT_TYPE"].value_counts()
#after review there is no value in joining the trans & acct data

#alert review
alerts_df.isna().sum()

#no missing data, but not surprising given it's simulated by amlsim

#review just trans tagged as aml/sar
sar_df = trans_df[trans_df["isSAR"] > 0].copy()
sar_df["type"].value_counts()
sar_df.groupby("type")["amount"].sum().sort_values(ascending=False)

#card trans as aml doesn't fit reality (maybe fraud, but not aml)
#keep original trans_df, but add reclassification to new df.
adjusted_df = trans_df.copy()
sar_mask = adjusted_df["isSAR"] > 0

adjusted_df.loc[
    sar_mask & (adjusted_df["amount"] > 3000),
    "type"] = "INTERNAL_TRANSFER"

adjusted_df.loc[
    sar_mask & (adjusted_df["amount"] > 10000),
    "type"] = "WIRE_DOMESTIC"

adjusted_df.groupby("type")["amount"].sum().sort_values(ascending=False)
adjusted_df.loc[sar_mask, "type"].value_counts()
adjusted_df.loc[sar_mask].groupby("type")["amount"].sum().sort_values(ascending=False)

sar_dollars = adjusted_df.loc[sar_mask].groupby("type")["amount"].sum()
sar_share = (sar_dollars / sar_dollars.sum() * 100).round(2)
sar_share.sort_values(ascending=False)

#comparison - more realistic now with internal xfers & wires dominating aml activity & cards just noise
print("Before:")
print(trans_df.loc[sar_mask, "type"].value_counts())

print("\nAfter:")
print(adjusted_df.loc[sar_mask, "type"].value_counts())


#add dates based on amlsim start date and step value. spot check dates.
base_date = pd.to_datetime("2025-01-01")
adjusted_df["tran_date"] = (base_date + pd.to_timedelta(adjusted_df["step"], unit = "D")).dt.date
adjusted_df[adjusted_df["step"] > 200].head()

#join adjusted transactions and alerts in a new df
tran_alert_df = adjusted_df.copy()

# join originator alerts
tran_alert_df = tran_alert_df.merge(
    alerts_df[["accountID","alertID","reason","modelID","isSAR","startStep","endStep"]],
    how="left",
    left_on="nameOrig",
    right_on="accountID"
).drop(columns=["accountID"])

#join destination alerts
tran_alert_df = tran_alert_df.merge(
    alerts_df[["accountID","alertID","reason","modelID","isSAR","startStep","endStep"]],
    how="left",
    left_on="nameDest",
    right_on="accountID"
).drop(columns=["accountID"])

#rename columns for clarity, default python names from the join aren't helpful
tran_alert_df = tran_alert_df.rename(columns={
    "alertID_x": "tran_alertID",
    # originator
    "alertID_y": "orig_alertID",
    "reason_x": "orig_reason",
    "modelID_x": "orig_modelID",
    "isSAR_y": "orig_isSAR",
    "startStep_x": "orig_startStep",
    "endStep_x": "orig_endStep", 
    # destination
    "alertID": "dest_alertID",
    "reason_y": "dest_reason",
    "modelID_y": "dest_modelID",
    "isSAR": "dest_isSAR",
    "startStep_y": "dest_startStep",
    "endStep_y": "dest_endStep",
    # original transaction SAR
    "isSAR_x": "tx_isSAR"
})


#add flags
tran_alert_df["is_alert_tx"] = tran_alert_df["orig_alertID"].notna() | tran_alert_df["dest_alertID"].notna()

orig_in_window = tran_alert_df["orig_alertID"].notna() & tran_alert_df["step"].between(tran_alert_df["orig_startStep"], tran_alert_df["orig_endStep"])
dest_in_window = tran_alert_df["dest_alertID"].notna() & tran_alert_df["step"].between(tran_alert_df["dest_startStep"], tran_alert_df["dest_endStep"])

tran_alert_df["is_alert_tx_in_window"] = orig_in_window | dest_in_window

#confirm these match after merge
tran_count = len(trans_df)
tran_alert_count = len(tran_alert_df)

#save to csv for use in R - additional cleaning will wait to be done in R 
tran_alert_df.to_csv(base_path / "tran_alert_df.csv", index=False)




