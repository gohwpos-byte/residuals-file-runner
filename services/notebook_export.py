from IPython.utils.path import ensure_dir_exists
from pandas.tseries.offsets import MonthEnd, DateOffset
from IPython.display import display

import calendar
import pandas as pd
import csv
import ipywidgets as widgets

from os import remove

# ===== CELL BREAK =====

# List of months
month_list = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# Get today's month name
current_month_index = pd.Timestamp.today().month - 1
current_month_name = month_list[current_month_index]

# Dynamic dropdown (no hard-coded value)
month_dropdown = widgets.Dropdown(options=month_list, value=current_month_name,   # Auto-set dynamically
    description="Month:", style={'description_width': '80px'})

# Text box for Year
year_box = widgets.IntText(value=pd.Timestamp.today().year,    # auto-fill current year
    description="Year:", style={'description_width': '80px'})

display(month_dropdown)
display(year_box)


# ===== CELL BREAK =====

selected_month = month_dropdown.value
selected_year = year_box.value

month_number = month_list.index(selected_month) + 1            # convert month name → number

last_day = calendar.monthrange(selected_year, month_number)[1] # find last day of the selected month

# create single timestamp variable for the LAST DATE of the month
selected_month_year = pd.Timestamp(f"{selected_year}-{month_number:02d}-{last_day}")

#selected_month_year = selected_month_year.date()

print("Selected month year    : ",selected_month_year)

six_months_before = selected_month_year - DateOffset(months=6) + MonthEnd(0)
print("Six months before      : ", six_months_before)

# ===== CELL BREAK =====

def clean_nbsp(df):
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = (df[col].fillna("")
                .str.replace("\xa0", "", regex=False)
                .str.replace("Â", "", regex=False)
                .str.strip()
            )
    return df


# ===== CELL BREAK =====

from google.colab import files

# This will open a local file selector window
uploaded = files.upload()

# ===== CELL BREAK =====

# TSYS Synoptic file cleaning for september
Synoptic_Tsys = pd.read_csv("Synoptic_Tsys.csv")

cols = ["Date Opened", "Date Closed", "Last Deposit Date"]
Synoptic_Tsys[cols] = Synoptic_Tsys[cols].apply(pd.to_datetime, errors="coerce")

# NOTE:
# selected_month_year comes from your dropdown (Sept 30)
# six months window


# -----------------------------
# 1) REMOVE: Date Opened > Sept 30  (NO status check)
# -----------------------------
mask_remove = (Synoptic_Tsys["Date Opened"] > selected_month_year)

removed_tsys = Synoptic_Tsys.loc[mask_remove].copy()
kept_tsys    = Synoptic_Tsys.loc[~mask_remove].copy()

# -----------------------------
# 2) IF status = closed AND Date Closed > Sept 30 -> change to open (inside kept)
# (do this BEFORE removing by statuses)
# -----------------------------
mask_reopen = (
    kept_tsys["Status"].fillna("").astype(str).str.strip().str.lower().eq("closed")
    & (kept_tsys["Date Closed"] > selected_month_year))

kept_tsys.loc[mask_reopen, "Status"] = "Open"

# -----------------------------
# 3) REMOVE: closed AND (Last Deposit Date is missing OR older than 6 months)
# -----------------------------
status_closed = kept_tsys["Status"].fillna("").astype(str).str.strip().str.lower().eq("closed")

mask_no_deposit = kept_tsys["Last Deposit Date"].isna()
mask_old_deposit = kept_tsys["Last Deposit Date"] <= six_months_before

mask_remove_2 = status_closed & (mask_no_deposit | mask_old_deposit)

removed_tsys = pd.concat([removed_tsys, kept_tsys.loc[mask_remove_2]], ignore_index=False)
kept_tsys    = kept_tsys.loc[~mask_remove_2].copy()

# -----------------------------
# 4) REMOVE: only these three statuses (closed, declined, cancelled)
# (AFTER reopen + deposit-based removal)
# -----------------------------
statuses_to_remove = {"closed", "declined", "cancelled"}

mask_remove_3 = kept_tsys["Status"].fillna("").astype(str).str.strip().str.lower().isin(statuses_to_remove)

removed_tsys = pd.concat([removed_tsys, kept_tsys.loc[mask_remove_3]], ignore_index=False)
kept_tsys    = kept_tsys.loc[~mask_remove_3].copy()

# -----------------------------
# 5) HARD REMOVE by Rep Name (no print)
# -----------------------------
sa = kept_tsys["Rep Name"].fillna("").astype(str).str.strip().str.lower()

Agent_hard_remove = {"hubwallet", "stephany perez", "nigel westbury", "brandon casillas"}
mask_hard_remove = sa.isin(Agent_hard_remove)


removed_tsys = pd.concat([removed_tsys, kept_tsys.loc[mask_hard_remove]], ignore_index=False)
kept_tsys    = kept_tsys.loc[~mask_hard_remove].copy()


kept_tsys = kept_tsys.drop_duplicates(subset=["Merchant ID"],keep="first").copy()

# -----------------------------
# SAVE
# -----------------------------
#kept_tsys.to_csv("TSYS_kept.csv", index=False)
#removed_tsys.to_csv("TSYS_removes.csv", index=False)

print(f"Rows in TSYS kept.csv: {len(kept_tsys)}")
print(f"Rows in TSYS removes.csv: {len(removed_tsys)}")


# ===== CELL BREAK =====

from google.colab import files

# This will open a local file selector window
uploaded = files.upload()

# ===== CELL BREAK =====

# ---- FISERV Synoptic file cleaning for selected month ----
Synoptic_Fiserv = pd.read_csv("Synoptic_Fiserv.csv", skiprows=1, dtype={"Merchant #": "string"}, encoding="latin1")
Synoptic_Fiserv = clean_nbsp(Synoptic_Fiserv)

Synoptic_Fiserv = Synoptic_Fiserv.drop_duplicates(subset="Merchant #")

# Convert date columns to datetime
cols = ["Open Date", "Close Date", "Last Batch Activity"]
Synoptic_Fiserv[cols] = Synoptic_Fiserv[cols].apply(pd.to_datetime, errors="coerce")

# ---------------------------------------------------------
# 1) Remove: Open Date > selected_month_year (NO status check)
# ---------------------------------------------------------
mask_remove = (Synoptic_Fiserv["Open Date"] > selected_month_year)
print("Open Date > selected cutoff:", mask_remove.sum())

removed_fiserv = Synoptic_Fiserv.loc[mask_remove].copy()
Kept_fiserv    = Synoptic_Fiserv.loc[~mask_remove].copy()

# ---------------------------------------------------------
# 2) If status = close AND Close Date > selected_month_year -> change to open
# ---------------------------------------------------------
mask_reopen = (Kept_fiserv["Merchant Status"].fillna("").astype(str).str.strip().str.lower().eq("close") & (Kept_fiserv["Close Date"] > selected_month_year))
print("Reopened (close but Close Date > cutoff):", mask_reopen.sum())

Kept_fiserv.loc[mask_reopen, "Merchant Status"] = "Open"



"""
# ---------------------------------------------------------
# 4) Remove: close AND (Last Batch Activity is missing OR <= six_months_before)
# ---------------------------------------------------------
status_close = Kept_fiserv["Merchant Status"].fillna("").astype(str).str.strip().str.lower().eq("close")
mask_no_batch  = Kept_fiserv["Last Batch Activity"].isna()
mask_old_batch = Kept_fiserv["Last Batch Activity"] <= six_months_before

mask_remove_2 = status_close & (mask_no_batch | mask_old_batch)
print("Removed (close & batch missing/old):", mask_remove_2.sum())

removed_fiserv = pd.concat([removed_fiserv, Kept_fiserv.loc[mask_remove_2]], ignore_index=False)
Kept_fiserv    = Kept_fiserv.loc[~mask_remove_2].copy()

# ---------------------------------------------------------
# 5) Remove: close AND (Close Date is missing OR <= six_months_before)
# ---------------------------------------------------------
status_close = Kept_fiserv["Merchant Status"].fillna("").astype(str).str.strip().str.lower().eq("close")
mask_no_close  = Kept_fiserv["Close Date"].isna()
mask_old_close = Kept_fiserv["Close Date"] <= six_months_before

mask_remove_3 = status_close & (mask_no_close | mask_old_close)
print("Removed (close & close date missing/old):", mask_remove_3.sum())

removed_fiserv = pd.concat([removed_fiserv, Kept_fiserv.loc[mask_remove_3]], ignore_index=False)
Kept_fiserv    = Kept_fiserv.loc[~mask_remove_3].copy()

"""

#  arvakkolaru vela

"""
status_close = (Kept_fiserv["Merchant Status"].fillna("").astype(str).str.strip().str.lower().eq("close"))

mask_recent_batch = Kept_fiserv["Last Batch Activity"] <= six_months_before

# REMOVE: closed merchants without recent batch activity
mask_remove_new = status_close & ~mask_recent_batch

print("Removed (close & no recent batch):", mask_remove_new.sum())

compare_to_PASO = Kept_fiserv.loc[mask_remove_new].copy()

compare_to_PASO.to_csv("compare_to_PASO.csv", index=False)
#----------------paso-----------------
paso_S1 = pd.read_csv("S2_09_3900.csv", skiprows=1, dtype={"MerchantNumber": "string"})
paso_S1 = clean_nbsp(paso_S1)

paso_S2 = pd.read_csv("S1_09_1800.csv", skiprows=1, dtype={"MerchantNumber": "string"})
paso_S2 = clean_nbsp(paso_S2)

PASO = pd.concat([paso_S1, paso_S2], ignore_index=True)
#-------------------------------------

paso_merchants = (PASO["MerchantNumber"].dropna().astype(str).str.strip().unique())


# --- Compare ---
mask_in_paso = compare_to_PASO["Merchant #"].isin(paso_merchants)

# These get moved back to Kept
move_to_kept = compare_to_PASO.loc[mask_in_paso].copy()

# These get moved to Removed
move_to_removed = compare_to_PASO.loc[~mask_in_paso].copy()

print("Move back to Kept (found in PASO):", len(move_to_kept))
print("Move to Removed (NOT found in PASO):", len(move_to_removed))

# --- MOVE them: remove all compare_to_PASO rows from Kept first ---
Kept_fiserv = Kept_fiserv.loc[~mask_remove_new].copy()

# Add back only those present in PASO
Kept_fiserv = pd.concat([Kept_fiserv, move_to_kept], ignore_index=False)
removed_fiserv = pd.concat([removed_fiserv, move_to_removed], ignore_index=False)

"""



# ===== CELL BREAK =====

# ---------------------------------------------------------
# 6) Agent filtering (same logic as Sales Id rule)
# ---------------------------------------------------------

Agent_to_keep = {"2030", "3030", "4030", "5030",'IS20', 'IS21','IS22','IS23','IS24', 'IS25' }

sa = Kept_fiserv["Sales Agent"].fillna("").astype(str).str.strip()

mask_numeric = sa.str.fullmatch(r"\d+", na=False)
mask_has_letter = sa.str.contains(r"[A-Za-z]", regex=True, na=False)
mask_numeric_and_keep = mask_numeric & sa.isin(Agent_to_keep)

mask_keep_agent = mask_has_letter | mask_numeric_and_keep
mask_remove_agent = ~mask_keep_agent

print("Removed by Sales Agent rule:", mask_remove_agent.sum())

removed_fiserv = pd.concat([removed_fiserv, Kept_fiserv.loc[mask_remove_agent]], ignore_index=False)
Kept_fiserv    = Kept_fiserv.loc[~mask_remove_agent].copy()

# Hard Remove (IS02) - always remove even though it has letters
sa = Kept_fiserv["Sales Agent"].fillna("").astype(str).str.strip()
Agent_hard_remove = {"IS02"}
mask_hard_remove = sa.isin(Agent_hard_remove)

print("Hard remove (IS02):", mask_hard_remove.sum())

removed_fiserv = pd.concat([removed_fiserv, Kept_fiserv.loc[mask_hard_remove]], ignore_index=False)
Kept_fiserv    = Kept_fiserv.loc[~mask_hard_remove].copy()


Kept_fiserv["Merchant #"] = (
    Kept_fiserv["Merchant #"]
    .astype(str)
    .str.encode("ascii", "ignore")   # DROP anything non-ASCII (kills Â)
    .str.decode("ascii")
    .str.replace(r"\D+", "", regex=True)  # keep digits ONLY
)

#Kept_fiserv.to_csv("fiserv_kept.csv", index=False)



# ===== CELL BREAK =====

removed_fiserv.to_csv("Fiserv_removed.csv", index=False)

# ===== CELL BREAK =====

Kept_fiserv.to_csv("fiserv_kept.csv", index=False)

# ===== CELL BREAK =====

"""from google.colab import files
files.download("fiserv_kept.csv")"""

# ===== CELL BREAK =====

"""from google.colab import files
files.download("Fiserv_removed.csv")"""

# ===== CELL BREAK =====

from google.colab import files

# This will open a local file selector window
uploaded = files.upload()

# ===== CELL BREAK =====

from google.colab import files

# This will open a local file selector window
uploaded = files.upload()

# ===== CELL BREAK =====

# arvakolaru 2
"""
status_close = (Kept_fiserv["Merchant Status"].fillna("").astype(str).str.strip().str.lower().eq("close"))

# Step 4 logic
#mask_no_batch  = Kept_fiserv["Last Batch Activity"].isna()
mask_old_batch = Kept_fiserv["Last Batch Activity"] <= six_months_before
mask_remove_2  = status_close & (mask_old_batch)

# Step 5 logic
mask_no_close  = Kept_fiserv["Close Date"].isna()
mask_old_close = Kept_fiserv["Close Date"] <= six_months_before
mask_remove_3  = status_close & (mask_no_close | mask_old_close)


Kept_fiserv["mask_remove_2"] = mask_remove_2
Kept_fiserv["mask_remove_3"] = mask_remove_3

Kept_fiserv.to_csv("S_fise.csv", index=False)

# Combined (removed by either rule)
mask_remove_new = mask_remove_2 | mask_remove_3

print("Would remove by step 4:", mask_remove_2.sum())
print("Would remove by step 5:", mask_remove_3.sum())
print("Total would remove (either):", mask_remove_new.sum())

compare_to_PASO = Kept_fiserv.loc[mask_remove_new].copy()

"""

status_close = (Kept_fiserv["Merchant Status"].fillna("").astype(str).str.strip().str.lower().eq("CLOSE"))

# Subset of CLOSED merchants
closed_subset = Kept_fiserv.loc[status_close].copy()


closed_subset.to_csv("closed_subset.csv", index=False)

#----------------paso-----------------
paso_S1 = pd.read_csv("S2_09_3900.csv", skiprows=1, dtype={"MerchantNumber": "string"})
paso_S1 = clean_nbsp(paso_S1)

paso_S2 = pd.read_csv("S1_09_1800.csv", skiprows=1, dtype={"MerchantNumber": "string"})
paso_S2 = clean_nbsp(paso_S2)

PASO = pd.concat([paso_S1, paso_S2], ignore_index=True)
#-------------------------------------

paso_merchants = (PASO["MerchantNumber"].dropna().astype(str).str.strip().unique())

# Check if CLOSED merchants exist in PASO
closed_in_paso = closed_subset["Merchant #"].isin(paso_merchants)

print("Closed merchants in PASO:", closed_in_paso.sum())

# ---------------------------------------
# CLOSED + NOT in PASO → removed_fiserv
# ---------------------------------------
removed_fiserv = pd.concat([removed_fiserv, closed_subset.loc[~closed_in_paso]],ignore_index=False)

# ---------------------------------------
# KEEP in Kept_fiserv:
# - all OPEN merchants
# - CLOSED merchants that ARE in PASO
# ---------------------------------------
Kept_fiserv = Kept_fiserv.loc[(~status_close) | (Kept_fiserv["Merchant #"].isin(PASO["MerchantNumber"]))].copy()

# ===== CELL BREAK =====

Kept_fiserv

Kept_fiserv['Merchant #'] = (Kept_fiserv['Merchant #'].astype("string").str.replace("\xa0", "", regex=False).str.strip())
PASO["MerchantNumber"] = PASO["MerchantNumber"].astype("string").str.strip()

#PASO = pd.concat([paso_S1, paso_S2], ignore_index=True)

PASO_kept = PASO[PASO['MerchantNumber'].isin(Kept_fiserv['Merchant #'])]

PASO_kept.to_csv("PASO_Output.csv", index=False)                       #1 step output

# ===== CELL BREAK =====

from google.colab import files
files.download("PASO_Output.csv")

# ===== CELL BREAK =====



# ===== CELL BREAK =====

from google.colab import files
uploaded = files.upload()

# ===== CELL BREAK =====

import pandas as pd

#Zoho = pd.read_excel("/content/drive/MyDrive/Colab Notebooks/Sandbox/Zoho_Reports.xlsx",skiprows=6,dtype={"Merchant Number": "string", "Sales Id": "string"})
Zoho = pd.read_excel("Zoho_Reports.xlsx",skiprows=6,dtype={"Merchant Number": "string", "Sales Id": "string"})

# --- DIAGNOSTIC: Print columns to check actual names ---
print("Zoho DataFrame columns after loading:", Zoho.columns.tolist())
print("Total rows loaded:", len(Zoho))

# ---- ENSURE DATE COLUMNS ARE DATETIME ----
cols = ["Date Approved", "Date Closed"]
Zoho[cols] = Zoho[cols].apply(pd.to_datetime, errors="coerce")

# ---- your internal agents list ----
internal_agents = ["2030", "3030", "4030", "5030",'IS20', 'IS21','IS22','IS23','IS24', 'IS25' ] # Updated to keep these IDs
internal_set = {str(x).strip() for x in internal_agents}

# ---- Normalize key columns ----
Zoho["Sales Id"] = Zoho["Sales Id"].fillna("").astype("string").str.strip()
Zoho["Merchant Number"] = Zoho["Merchant Number"].fillna("").astype("string").str.strip()
Zoho["Account Status"] = Zoho["Account Status"].fillna("").astype("string").str.strip()  # fixes space issue

# ==========================================
# Start: keep everything, remove is empty
# ==========================================
Zoho_kept = Zoho.copy()
Zoho_remove = Zoho.iloc[0:0].copy()  # empty df with same columns

def move_rows(mask, label):
    """Move rows from Zoho_kept to Zoho_remove based on mask (mask is on Zoho_kept)."""
    # Use globals explicitly or pass as parameters if deep functional purity is desired
    # For simplicity and given the notebook context, global modification is common.
    global Zoho_kept, Zoho_remove
    count = int(mask.sum())
    print(f"{label}: {count}")
    if count > 0:
        Zoho_remove = pd.concat([Zoho_remove, Zoho_kept[mask]], ignore_index=False)
        Zoho_kept = Zoho_kept[~mask].copy()

# ==========================================
# FILTER 1: Sales Id logic (your intent)
# Keep if:
#   - has letters OR
#   - numeric (as per user request: 'keep all the internal sales ID(The ones with only numerical values)')
# Remove everything else
# ==========================================
mask_numeric = Zoho_kept["Sales Id"].str.fullmatch(r"\\d+")
mask_has_letter = Zoho_kept["Sales Id"].str.contains(r"[A-Za-z]", regex=True)

# Updated logic to keep all numeric Sales IDs
mask_keep_salesid = mask_has_letter | mask_numeric
mask_remove_salesid = ~mask_keep_salesid
move_rows(mask_remove_salesid, "Removed by Sales Id rule")

print("Kept rows after Sales Id rule:", len(Zoho_kept))
print("Removed rows so far:", len(Zoho_remove))

# ==========================================
# FILTER 2: Date Approved > selected_month_year => REMOVE
# (no status==open needed, per you)
# ==========================================
# Assuming 'selected_month_year' is defined in a previous cell and available in global scope
mask_remove_date_approved = (Zoho_kept["Date Approved"] > selected_month_year)
move_rows(mask_remove_date_approved, "Removed by Date Approved rule")

# ==========================================
# FILTER 3: Closed + Date Closed > selected_month_year => change to Approved (in kept)
# ==========================================
mask_change_to_open = (
    (Zoho_kept["Account Status"].str.lower() == "closed") &
    (Zoho_kept["Date Closed"] > selected_month_year))
print("Change closed->Approved (kept):", int(mask_change_to_open.sum()))
Zoho_kept.loc[mask_change_to_open, "Account Status"] = "Approved"


# ==========================================
# FILTER 4: Remove certain statuses (strip already fixed)
# ==========================================
statuses_to_remove = ["closed", "declined", "n/a", ""]
mask_remove_status = Zoho_kept["Account Status"].str.lower().isin(statuses_to_remove)
move_rows(mask_remove_status, "Removed by Account Status rule")

# ==========================================
# FILTER 5: Remove ALL numeric Sales Id EXCEPT internal ones
# (this fixes your point #5)
# I'm commenting this out as per your request to keep them.
# ==========================================
sid = Zoho_kept["Sales Id"].astype("string").str.strip()
mask_numeric_sid = sid.str.fullmatch(r"\\d+")
mask_remove_numeric_except_internal = mask_numeric_sid & (~sid.isin(internal_set))
# move_rows(mask_remove_numeric_except_internal, "Removed numeric Sales Id (except internal)")
print("Skipping removal by FILTER 5: Removed numeric Sales Id (except internal) as per user request.")

# ==========================================
# FILTER 6: Hard remove "is20" (you said it's fine)
# ==========================================
sid2 = Zoho_kept["Sales Id"].astype("string").str.strip().str.lower()
# Zoho_hard_remove = {"is20"} # Commented out as 'IS20' is now in internal_agents
# mask_hard_remove_zoho = sid2.isin(Zoho_hard_remove)
# move_rows(mask_hard_remove_zoho, "Hard removed Sales Id (is20)")
print("Skipping hard removal of 'is20' as it's now in the internal_agents list.")

# ==========================================
# Final: Preserve Merchant Number digits on export
# ==========================================
Zoho_kept["Merchant Number"] = Zoho_kept["Merchant Number"].astype("string")
Zoho_remove["Merchant Number"] = Zoho_remove["Merchant Number"].astype("string")

# ---- SAVE OUTPUT AS CSV (NO SCIENTIFIC NOTATION, NO DIGIT LOSS) ----
Zoho_kept["Merchant Number"] = Zoho_kept["Merchant Number"].astype(str)
Zoho_kept.to_csv("Zoho_kept.csv", index=False)
Zoho_remove.to_csv("Zoho_removed.csv", index=False)

print(f"Rows in Zoho_kept.csv: {len(Zoho_kept)}")
print(f"Rows in Zoho_removed.csv: {len(Zoho_remove)}")

# ===== CELL BREAK =====

# ---- COLUMN NAMES ----
ZOHO_COL   = "Merchant Number"
TSYS_COL   = "Merchant ID"
FISERV_COL = "Merchant #"

# ---- USE EXISTING DATAFRAMES (NO RE-IMPORT) ----
zoho   = Zoho_kept
tsys   = kept_tsys
fiserv = Kept_fiserv

# (optional) strip headers to avoid KeyError from hidden spaces
zoho.columns   = zoho.columns.str.strip()
tsys.columns   = tsys.columns.str.strip()
fiserv.columns = fiserv.columns.str.strip()

# ---- CLEAN IDS (numeric-focused) ----
# 1) remove all trailing zeros after decimal (e.g., 123.0 / 123.00 / 123.000 -> 123)
# 5) keep ONLY digits (remove non-numeric), instead of removing non-alphanumeric

def clean_id_numeric(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\.0+$", "", regex=True)   # removes .0, .00, .000, ...
    s = s.str.replace(r"\D+", "", regex=True)     # keep digits only
    s = s.replace("", pd.NA)
    return s

# 4) store cleaned IDs in separate variables for reference
zoho_ids_clean   = clean_id_numeric(zoho[ZOHO_COL])
tsys_ids_clean   = clean_id_numeric(tsys[TSYS_COL])
fiserv_ids_clean = clean_id_numeric(fiserv[FISERV_COL])

# (optional but helpful) also store in the dfs for easy debugging/reference
zoho["Merchant_clean"]   = zoho_ids_clean
tsys["Merchant_clean"]   = tsys_ids_clean
fiserv["Merchant_clean"] = fiserv_ids_clean

# 2) Keep Zoho merchants only if they exist in TSYS OR Fiserv
valid_merchants = pd.Index(tsys_ids_clean.dropna().unique()).union(
    pd.Index(fiserv_ids_clean.dropna().unique())
)

mask_keep = zoho_ids_clean.isin(valid_merchants)

#agents_to_remove = ['IS20', 'IS21','IS22','IS23','IS24', 'IS25']
agents_to_remove = [""]

zoho_final_kept   = zoho.loc[mask_keep].copy()
zoho_final_remove = zoho.loc[~mask_keep].copy()

zoho_final_kept = zoho_final_kept[~zoho_final_kept["Sales Id"].isin(agents_to_remove)].copy()

# 3) Clear, correct counts (this is "Zoho rows matching", not unique intersection size)
print("Zoho rows matching TSYS  :", int(zoho_ids_clean.isin(pd.Index(tsys_ids_clean.dropna().unique())).sum()))
print("Zoho rows matching Fiserv:", int(zoho_ids_clean.isin(pd.Index(fiserv_ids_clean.dropna().unique())).sum()))
print("Zoho kept rows           :", len(zoho_final_kept))
print("Zoho removed rows        :", len(zoho_final_remove))

# ---- SAVE (if you want) ----
# zoho_final_kept.to_csv("Zoho_final_kept.csv", index=False)
# zoho_final_remove.to_csv("Zoho_final_remove.csv", index=False)

# ===== CELL BREAK =====

# =========================
# ZOHO FINAL KEPT: format + split
# =========================

# make sure it's independent (prevents overwrite / chained assignment issues)
zoho_final_kept = zoho_final_kept.copy()

# add required columns
zoho_final_kept["Recurring Fee Code"] = 2
zoho_final_kept["Step 1"] = " " # Changed from "Step1" to "Step 1"

# rename columns
zoho_final_kept = zoho_final_kept.rename(columns={"Annual PCI Fee Month to Charge": "Recurring Fee Month", "Monthly Minimum MPA": "Monthly Minimum",})
# force clean month integers
zoho_final_kept["Recurring Fee Month"] = (pd.to_numeric(zoho_final_kept["Recurring Fee Month"],errors="coerce").fillna(0).astype(int))

selected_month = selected_month_year.month

zoho_final_kept["PCI Count"] = (zoho_final_kept["Recurring Fee Month"] == selected_month).astype(int)

# PCI Count depends on selected_month

selected_month = selected_month_year.month

zoho_final_kept["PCI Count"] = (zoho_final_kept["Recurring Fee Month"].astype(str).str.strip() == str(selected_month).strip()).astype(int)

# keep only final columns
final_cols = [
    "Processor",
    "Outside Agents",
    "Sales Id",
    "Merchant Number",
    "Account Name",
    "Account Status",
    "Date Approved",
    "Date Closed",
    "Recurring Fee Code",
    "Recurring Fee Month",
    "PCI Count",
    "PCI Amnt",
    "Monthly Minimum",
    "Step 1"] # Changed from "Step1" to "Step 1"

zoho_final_kept = zoho_final_kept.loc[:, final_cols].copy()

zoho_final_kept["Date Approved"] = (pd.to_datetime(zoho_final_kept["Date Approved"]).dt.strftime("%m/%d/%Y"))
zoho_final_kept["Date Closed"] = (pd.to_datetime(zoho_final_kept["Date Closed"]).dt.strftime("%m/%d/%Y"))




# split by processor
proc = zoho_final_kept["Processor"].fillna("").astype(str).str.strip().str.lower()

Zoho_keep_Fiserv = zoho_final_kept.loc[proc.eq("fiserv")].copy()
Zoho_keep_TSYS   = zoho_final_kept.loc[proc.eq("tsys")].copy()

print(len(Zoho_keep_Fiserv), len(Zoho_keep_TSYS))

# ===== CELL BREAK =====

from google.colab import files
uploaded = files.upload()

# ===== CELL BREAK =====

input_file = "Monthly min and annual PCI with Step1 Output.xlsx"  # <-- user upload path
step1_df = pd.read_excel(input_file, sheet_name="Sheet1", skiprows=3)
step1_df.columns = step1_df.columns.astype(str).str.strip()

# ===== CELL BREAK =====

# --- Clean column headers ---
Zoho_keep_Fiserv.columns = Zoho_keep_Fiserv.columns.str.strip()
step1_df.columns = step1_df.columns.astype(str).str.strip()

# --- Column names ---
LOOKUP_COL = "MerchantNumber"        # Step1 column A
RETURN_COL = "ACA Income Amount"     # Step1 column E
ZOHO_MERCH_COL = "Merchant Number"   # Zoho_keep_Fiserv lookup column

# --- Normalize merchant numbers ---
Zoho_keep_Fiserv[ZOHO_MERCH_COL] = Zoho_keep_Fiserv[ZOHO_MERCH_COL].astype("string").str.strip()
step1_df[LOOKUP_COL] = step1_df[LOOKUP_COL].astype("string").str.strip()

# --- Build lookup (Excel VLOOKUP equivalent) ---
aca_lookup = (
    step1_df[[LOOKUP_COL, RETURN_COL]]
    .dropna(subset=[LOOKUP_COL])
    .drop_duplicates(subset=[LOOKUP_COL], keep="first")
    .set_index(LOOKUP_COL)[RETURN_COL]
)

# --- Apply lookup directly into existing "Step 1" column ---
Zoho_keep_Fiserv["Step 1"] = (
    Zoho_keep_Fiserv[ZOHO_MERCH_COL]
    .map(aca_lookup)
    .fillna(0)
)

print("Fiserv 'Step 1' column populated successfully.")


# ===== CELL BREAK =====

from google.colab import files
uploaded = files.upload()

# ===== CELL BREAK =====

# -----------------------------
# LOAD MEX
# -----------------------------
MEX = pd.read_excel("MEX.xlsx")

# Standardize sales rep number
MEX = MEX.copy()
MEX["sales_rep_number"] = MEX["sales_rep_number"].astype(str).str.strip()

# -----------------------------
# 1) REMOVE rows where merchant_status == "c" from kept_mex
# -----------------------------
mask_remove_status = MEX["merchant_status"].fillna("").astype(str).str.strip().str.lower().eq("c")

removed_mex = MEX.loc[mask_remove_status].copy()
kept_mex    = MEX.loc[~mask_remove_status].copy()

"""
Removed as per discussion with Salpi & Edna

# -----------------------------
# 2) MOVE BACK rows from removed -> kept if:
#    merchant_status == "c" AND has activity values AND last_deposit_date < six_months_before
# -----------------------------
cols_to_check = ["total_settle_tickets", "net_settle_volume", "merchant_total_revenue", "STW_total_residual"]
removed_mex[cols_to_check] = removed_mex[cols_to_check].apply(pd.to_numeric, errors="coerce")

mask_back_to_kept = (
    removed_mex["merchant_status"].fillna("").astype(str).str.strip().str.lower().eq("c") &
    (pd.to_datetime(removed_mex["last_deposit_date"], errors="coerce") < six_months_before) &
    (removed_mex[cols_to_check].fillna(0).ne(0).any(axis=1))
)
to_keep   = removed_mex.loc[mask_back_to_kept].copy()
to_remove = removed_mex.loc[~mask_back_to_kept].copy()

kept_mex = pd.concat([kept_mex, to_keep], ignore_index=True)
removed_mex = to_remove
"""

# -----------------------------
# 3) REMOVE rows where sales rep is in your list (do this last)
# -----------------------------
sales_rep_numbers = ["HUBW-0000000006", "HUBW-0000000124", "HUBW-0000000024", "HUBW-0000000024"]

mask_remove_rep = kept_mex["sales_rep_number"].isin(sales_rep_numbers)

removed_mex = pd.concat([removed_mex, kept_mex.loc[mask_remove_rep]], ignore_index=True)
kept_mex = kept_mex.loc[~mask_remove_rep].copy()

# =========================================================
# NOW CLEAN ZOHO_FINAL
# =========================================================

# Using your FINAL Zoho variables
# zoho_final_kept, zoho_final_remove already exist earlier in your pipeline

statuses_to_remove = {"closed", "declined", "n/a", ""}

mask_remove_zoho = zoho_final_kept["Account Status"].fillna("").astype(str).str.strip().str.lower().isin(statuses_to_remove)

zoho_final_remove = pd.concat([zoho_final_remove, zoho_final_kept.loc[mask_remove_zoho]], ignore_index=False)
zoho_final_kept   = zoho_final_kept.loc[~mask_remove_zoho].copy()

# =========================================================
# VLOOKUP STYLE: for Zoho_keep_TSYS, pull Step 1 from MEX
# =========================================================

# Ensure you already have Zoho_keep_TSYS from the formatted zoho_final_kept split
# Zoho_keep_TSYS must contain: "Merchant Number" and "Step 1"

# ---- MEX lookup table (merchant_id -> sum of 4 cols) ----
mex_cols = [
    "visa_base_rate_discount_rev",
    "mc_base_rate_discount_rev",
    "disc_base_rate_discount_rev",
    "amex_base_rate_discount_rev",]

# numeric conversion (FIX)
kept_mex = kept_mex.copy()
kept_mex[mex_cols] = kept_mex[mex_cols].apply(pd.to_numeric, errors="coerce").fillna(0)

# compute Step1 per MEX row, then aggregate by merchant_id (VLOOKUP expects 1 value per key)
kept_mex["merchant_id_clean"] = kept_mex["merchant_id"].astype(str).str.strip()
kept_mex["mex_step1"] = kept_mex[mex_cols].sum(axis=1)

mex_step1_lookup = kept_mex.groupby("merchant_id_clean")["mex_step1"].sum()

# ---- apply to Zoho_keep_TSYS (VLOOKUP) ----
Zoho_keep_TSYS = Zoho_keep_TSYS.copy()
Zoho_keep_TSYS["Merchant_clean"] = Zoho_keep_TSYS["Merchant Number"].astype(str).str.strip()

# add values into previously-created "Step 1" column (FIXED)
Zoho_keep_TSYS["Step 1"] = Zoho_keep_TSYS["Merchant_clean"].map(mex_step1_lookup).fillna(0) # Changed from "Step1" to "Step 1"


# drop helper column if you don't want it
Zoho_keep_TSYS = Zoho_keep_TSYS.drop(columns=["Merchant_clean"], errors="ignore")


# Make sure final output keeps Step 1 (your final_cols already includes Step 1)
Zoho_keep_TSYS = Zoho_keep_TSYS[final_cols].copy()

print(Zoho_keep_TSYS)


# ===== CELL BREAK =====



# ===== CELL BREAK =====

output_file = "Monthly min and annual PCI without Step1 Output.xlsx"             #1 step output

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    # Sheet 1
    Zoho_keep_Fiserv.to_excel(writer, sheet_name="Fiserv", index=False)

    # Sheet 2 (from uploaded file)
    step1_df.to_excel(writer, sheet_name="Step 1", index=False)

    # Sheet 3
    Zoho_keep_TSYS.to_excel(writer, sheet_name="TSYS", index=False)

    # Sheet 4
    kept_mex = kept_mex.drop(columns=["merchant_id_clean", "mex_step1"], errors="ignore")
    kept_mex.to_excel(writer, sheet_name="MEX", index=False)

print(f"Saved: {output_file}")

# ===== CELL BREAK =====

from google.colab import files
files.download("Monthly min and annual PCI without Step1 Output.xlsx")

# ===== CELL BREAK =====

zoho_final_kept.info()

# ===== CELL BREAK =====

# -----------------------------
# LOAD MEX
# -----------------------------
MEX = pd.read_excel("MEX.xlsx")

# Standardize sales rep number
MEX = MEX.copy()
MEX["sales_rep_number"] = MEX["sales_rep_number"].astype(str).str.strip()

# -----------------------------
# 1) REMOVE rows where merchant_status == "c" from kept_mex
# -----------------------------
mask_remove_status = MEX["merchant_status"].fillna("").astype(str).str.strip().str.lower().eq("c")

removed_mex = MEX.loc[mask_remove_status].copy()
kept_mex_1    = MEX.loc[~mask_remove_status].copy()

# -----------------------------
# 2) MOVE BACK rows from removed -> kept if:
#    merchant_status == "c" AND has activity values AND last_deposit_date < six_months_before
# -----------------------------
cols_to_check = ["total_settle_tickets", "net_settle_volume", "merchant_total_revenue", "STW_total_residual"]
removed_mex[cols_to_check] = removed_mex[cols_to_check].apply(pd.to_numeric, errors="coerce")

mask_back_to_kept = (removed_mex["merchant_status"].fillna("").astype(str).str.strip().str.lower().eq("c") &
    (pd.to_datetime(removed_mex["last_deposit_date"], errors="coerce") < six_months_before) &
    (removed_mex[cols_to_check].fillna(0).ne(0).any(axis=1)))

to_keep   = removed_mex.loc[mask_back_to_kept].copy()
to_remove = removed_mex.loc[~mask_back_to_kept].copy()

kept_mex_1 = pd.concat([kept_mex_1, to_keep], ignore_index=True)
removed_mex = to_remove

# -----------------------------
# 3) REMOVE rows where sales rep is in your list (do this last)
# -----------------------------
sales_rep_numbers = ["HUBW-0000000006", "HUBW-0000000124", "HUBW-0000000024"]

mask_remove_rep = kept_mex_1["sales_rep_number"].isin(sales_rep_numbers)

removed_mex = pd.concat([removed_mex, kept_mex_1.loc[mask_remove_rep]], ignore_index=True)
kept_mex_1 = kept_mex_1.loc[~mask_remove_rep].copy()

kept_mex_1.to_csv("MEX_Output.csv", index=False)    # 1 step output

# ===== CELL BREAK =====

# ASF
# Zoho( Raw file )   from this file get the TSYS monthly service fee and create a new column for it in zoho_final_kept


# =========================
# Add "TSYS Monthly Service" to zoho_final_kept
# Match on Merchant Number (cleaned)
# =========================

# safe copies
zoho = zoho.copy()
zoho_final_kept = zoho_final_kept.copy()

# strip headers
zoho.columns = zoho.columns.str.strip()
zoho_final_kept.columns = zoho_final_kept.columns.str.strip()

# clean Merchant Number identically in both
def clean_mid(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\\.0+$", "", regex=True)
    s = s.str.replace(r"\\s+", "", regex=True)
    s = s.replace({"" : pd.NA, "nan": pd.NA, "None": pd.NA})
    return s

zoho["_mid_clean"] = clean_mid(zoho["Merchant Number"])
zoho_final_kept["_mid_clean"] = clean_mid(zoho_final_kept["Merchant Number"])

# build lookup from zoho
tsys_lookup = (
    zoho[["_mid_clean", "TSYS Monthly Service"]]
    .dropna(subset=["_mid_clean"])
    .drop_duplicates(subset=["_mid_clean"], keep="first")
    .set_index("_mid_clean")["TSYS Monthly Service"]
)

# map into zoho_final_kept
zoho_final_kept["TSYS Monthly Service"] = zoho_final_kept["_mid_clean"].map(tsys_lookup)

# cleanup helper column
zoho.drop(columns=["_mid_clean"], inplace=True)

# =========================
# Filter out Merchant IDs starting with '5' before creating ASF
# =========================
zoho_final_kept = zoho_final_kept[~zoho_final_kept["_mid_clean"].fillna('').astype(str).str.startswith("5")].copy()
zoho_final_kept.drop(columns=["_mid_clean"], inplace=True)

# =========================
# Create ASF dataframe from zoho_final_kept
# =========================

ASF = (
    zoho_final_kept[
        [
            "Merchant Number",
            "Account Name",
            "TSYS Monthly Service",
        ]
    ]
    .copy()
    .drop_duplicates(subset=["Merchant Number"], keep="first")
    .reset_index(drop=True)
)


ASF

# ===== CELL BREAK =====

"""from  google.colab import files
files.download("MEX_Output.csv")

# ===== CELL BREAK =====

output_file = "MEX_and_ASF_Output.xlsx"

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    # Sheet 1: MEX
    kept_mex = kept_mex.drop(columns=["merchant_id_clean", "mex_step1"], errors="ignore")
    kept_mex.to_excel(writer, sheet_name="MEX", index=False)

    # Sheet 2: ASF
    ASF.to_excel(writer, sheet_name="ASF", index=False)

print(f"Saved: {output_file}")

# ===== CELL BREAK =====

from google.colab import files
files.download("MEX_and_ASF_Output.xlsx")

# ===== CELL BREAK =====

from google.colab import files
files.download("Monthly min and annual PCI without Step1 Output.xlsx")

# ===== CELL BREAK =====

from google.colab import files
uploaded = files.upload()

# ===== CELL BREAK =====

#Valor = pd.read_excel("Valor_Step1.xlsx",converters={"MID1": lambda x: "" if pd.isna(x) else str(x)})

Valor = pd.read_excel("Valor_Step1.xlsx",converters={"MID1": lambda x: "" if pd.isna(x) else str(x),
        "MID2": lambda x: "" if pd.isna(x) else str(x),
        "PROCESSOR": lambda x: "" if pd.isna(x) else str(x),
        "DBA NAME": lambda x: "" if pd.isna(x) else str(x),})

# -----------------------------
# Clean MID1, MID2, PROCESSOR
# - remove trailing .0/.00/.000...
# - strip spaces
# - treat real blanks as ""
# -----------------------------

for col in ["MID1", "MID2", "PROCESSOR"]:
    Valor[col] = Valor[col].fillna("").astype(str).str.strip()

# remove all trailing zeros after decimal (e.g. 123.0 / 123.00 -> 123)
Valor["MID1"] = Valor["MID1"].str.replace(r"\.0+$", "", regex=True)
Valor["MID2"] = Valor["MID2"].str.replace(r"\.0+$", "", regex=True)

"""
# normalize "nan"/"None" to empty (after astype(str))
Valor["MID1"] = Valor["MID1"].replace({"nan": "", "None": "", "NaN": ""})
Valor["MID2"] = Valor["MID2"].replace({"nan": "", "None": "", "NaN": ""})
Valor["PROCESSOR"] = Valor["PROCESSOR"].replace({"nan": "", "None": "", "NaN": ""})
"""
# Processor lowercase version
Valor["Processor"] = Valor["PROCESSOR"].str.lower()

# Condition: TSYS
cond_tsys = Valor["Processor"].str.startswith("tsys")


# RULE 1: Add 39 to MID1 when it has a value
mask_mid1 = cond_tsys & Valor["MID1"].ne("")
Valor.loc[mask_mid1, "MID1"] = "39" + Valor.loc[mask_mid1, "MID1"]

# RULE 2: Add 39 to MID2 when MID1 is empty and MID2 has a value
mask_mid2 = cond_tsys & Valor["MID1"].eq("") & Valor["MID2"].ne("")
Valor.loc[mask_mid2, "MID2"] = "39" + Valor.loc[mask_mid2, "MID2"]

# -----------------------------
# DBA filter (DBA NAME exists and is not empty in your files)
# -----------------------------

dba_norm = Valor["DBA NAME"].fillna("").astype(str).str.strip().str.lower()
mask_webb = (dba_norm.str.startswith("webb")) | (dba_norm == "mailbox plus")

Valor_remove_webb = Valor.loc[mask_webb].copy()
Valor = Valor.loc[~mask_webb].copy()

print("Rows removed (DBA starts with 'webb' or is 'mailbox plus'):", int(mask_webb.sum()))

#Valor.to_csv("Valor.csv", index=False)
# Valor_remove_webb.to_csv("Valor_removed_webb.csv", index=False)

# ===== CELL BREAK =====

# -----------------------------
# 0) Standardize IDs in all 3 dataframes (string + strip)
# -----------------------------
Kept_fiserv["Merchant #"] = Kept_fiserv["Merchant #"].fillna("").astype(str).str.strip()
kept_tsys["Merchant ID"]   = kept_tsys["Merchant ID"].fillna("").astype(str).str.strip()

Valor["MID1"] = Valor["MID1"].fillna("").astype(str).str.strip()
Valor["MID2"] = Valor["MID2"].fillna("").astype(str).str.strip()

# -----------------------------
# 1) Build the "allowed" merchant set from Kept_fiserv + kept_tsys
# -----------------------------

allowed_merchants = set(Kept_fiserv["Merchant #"]) | set(kept_tsys["Merchant ID"])
allowed_merchants.discard("")  # remove blank if present

# -----------------------------
# 2) Keep Valor rows if MID1 or MID2 is in allowed set
# -----------------------------
print(f"Valor rows before filtering: {len(Valor)}")

mask_keep = Valor["MID1"].isin(allowed_merchants) | Valor["MID2"].isin(allowed_merchants)

Valor_removed_not_found = Valor.loc[~mask_keep].copy()
Valor_kept = Valor.loc[mask_keep].copy()

print(f"Valor rows after filtering: {len(Valor_kept)}")
print("Valor kept:", mask_keep.sum())
print("Valor removed (not in Kept_fiserv or kept_tsys):"), (~mask_keep).sum()

# If you want to overwrite Valor with the kept rows:
Valor = Valor_kept

# ===== CELL BREAK =====

Kept_fiserv

# ===== CELL BREAK =====

kept_tsys

# ===== CELL BREAK =====

from google.colab import files
uploaded = files.upload()

# ===== CELL BREAK =====

# Load file
WCV = pd.read_excel("Wireless Report - New (IRIS).xlsx", skiprows=6)

# Rename first column to Mer + Col (colA)
WCV.rename(columns={WCV.columns[0]: "Mer + wir"}, inplace=True)
WCV.rename(columns={WCV.columns[5]: "Merchant Number"}, inplace=True)

colA = "Mer + wir"

# build map of stripped column names -> actual column names
col_map = {str(c).strip(): c for c in WCV.columns}

colF = col_map["Merchant Number"]

# -----------------------------
# Extract merchant and wireless count from colA: 3515235(X)
# -----------------------------
A = WCV[colA].astype("string")
mid_A = A.str.extract(r"(\d+)")[0]
cnt_A = A.str.extract(r"\(\s*([^)]+)\s*\)")[0]   # X inside ()

lookup = pd.Series(cnt_A.values, index=mid_A).dropna()
lookup = lookup[~lookup.index.duplicated(keep="first")]

# -----------------------------
# Map wireless count to colF merchants
# -----------------------------
mid_F = WCV[colF].astype("string").str.extract(r"(\d+)")[0]
wireless_count = mid_F.map(lookup)

# -----------------------------
# Final output (3 columns)
# -----------------------------
result = (
    pd.DataFrame({
        "Merchant Number": mid_F,
        "Account Name": WCV[col_map.get("Account Name", "Account Name")].astype("string"),
        "Wireless Count": wireless_count.astype("string"),
    })
    .dropna(subset=["Merchant Number"])
    .drop_duplicates(subset=["Merchant Number"], keep="first")
    .reset_index(drop=True)
)

result

# ===== CELL BREAK =====

# =========================
# ADD AJ COLUMN: "Wireless count" (XLOOKUP equivalent)
# Lookup value = ISO Report column L  -> match Wireless sheet col A -> return Wireless col C
# =========================

# Build lookup from Wireless sheet (Merchant Number -> Wireless Count)
wireless_lookup = (
    result[["Merchant Number", "Wireless Count"]]
    .dropna(subset=["Merchant Number"])
    .drop_duplicates(subset=["Merchant Number"], keep="first")
    .set_index("Merchant Number")["Wireless Count"]
)

# Column L in ISO Report (0-based index 11)
L_col_name = Valor.columns[11]

# Clean ISO Report column L to digits (so it matches Wireless Merchant Number)
Valor["_L_clean"] = Valor[L_col_name].astype("string").str.extract(r"(\d+)")[0]

Valor[" "] = ""
"""
# Create the new column (this is your XLOOKUP result)
#Valor["Wireless count"] = Valor["_L_clean"].map(wireless_lookup)

# Place it in AJ position (AJ = 36th column = index 35)
aj_pos = 35
col = Valor.pop("Wireless count")
Valor.insert(min(aj_pos, len(Valor.columns)), "Wireless count", col)
"""
# Remove helper
Valor.drop(columns=["_L_clean", "Processor"], inplace=True, errors="ignore")


# ===== CELL BREAK =====

# =========================
# ADD AJ COLUMN: "Wireless count" (XLOOKUP equivalent)
# Lookup value = ISO Report column L  -> match Wireless sheet col A -> return Wireless col C
# =========================

# Build lookup from Wireless sheet (Merchant Number -> Wireless Count)
wireless_lookup = (
    result[["Merchant Number", "Wireless Count"]]
    .dropna(subset=["Merchant Number"])
    .drop_duplicates(subset=["Merchant Number"], keep="first")
    .set_index("Merchant Number")["Wireless Count"]
)

# Column L in ISO Report (0-based index 11)
L_col_name = Valor.columns[11]

# Clean ISO Report column L to digits (so it matches Wireless Merchant Number)
Valor["_L_clean"] = Valor[L_col_name].astype("string").str.extract(r"(\d+)")[0]

Valor[" "] = ""
"""
# Create the new column (this is your XLOOKUP result)
#Valor["Wireless count"] = Valor["_L_clean"].map(wireless_lookup)

# Place it in AJ position (AJ = 36th column = index 35)
aj_pos = 35
col = Valor.pop("Wireless count")
Valor.insert(min(aj_pos, len(Valor.columns)), "Wireless count", col)
"""
# Remove helper
Valor.drop(columns=["_L_clean", "Processor"], inplace=True, errors="ignore")


# ===== CELL BREAK =====

out_file = "Valor_1ST_level_Output.xlsx"          # 1 step output

# Ensure Zoho_remove is available and clean its merchant numbers
# Assuming Zoho_remove is already defined from a previous cell execution
if 'Zoho_remove' in locals() and not Zoho_remove.empty:
    def clean_id_numeric(s: pd.Series) -> pd.Series:
        s = s.astype("string").str.strip()
        s = s.str.replace(r"\\.0+$", "", regex=True)   # removes .0, .00, .000, ...
        s = s.str.replace(r"\\D+", "", regex=True)     # keep digits only
        s = s.replace("", pd.NA)
        return s

    zoho_removed_merchant_ids = clean_id_numeric(Zoho_remove["Merchant Number"]).dropna().unique()

    # Clean Valor's MID1 and MID2 to ensure consistent comparison
    Valor['MID1_clean'] = clean_id_numeric(Valor['MID1'])
    Valor['MID2_clean'] = clean_id_numeric(Valor['MID2'])

    # Filter Valor: Keep rows where neither MID1_clean nor MID2_clean is in zoho_removed_merchant_ids
    mask_keep_valor = ~Valor['MID1_clean'].isin(zoho_removed_merchant_ids) & \
                      ~Valor['MID2_clean'].isin(zoho_removed_merchant_ids)
    Valor = Valor.loc[mask_keep_valor].copy()
    print(f"Valor rows kept after filtering against Zoho_remove: {len(Valor)}")
else:
    print("Zoho_remove DataFrame is not available or is empty; skipping filtering of Valor.")

# Drop the 'Processor' column (with lowercase values) as requested
Valor.drop(columns=["Processor"], inplace=True, errors='ignore')

with pd.ExcelWriter(out_file) as writer:
    Valor.drop(columns=["MID1_clean", "MID2_clean"], errors="ignore").to_excel(writer, sheet_name="ISO Report", index=False)

    #result.to_excel(writer, sheet_name="Wireless Count", index=False)

print("Saved file with two sheets:", out_file)

# ===== CELL BREAK =====

from google.colab import files
files.download("Valor_1ST_level_Output.xlsx")

# ===== CELL BREAK =====

# =========================

# ===== CELL BREAK =====

#valor_residuals = pd.read_excel("Residuals - Valor for Step 1.xlsx", skiprows=3)

# valor_residuals = pd.read_excel("Valor_Step1.xlsx", skiprows=3) # Commented out to prevent incorrect redefinition
# valor_residuals.columns


# ===== CELL BREAK =====

# Clean headers
PASO_kept.columns = PASO_kept.columns.str.strip()

# Allowed Level2 values
allowed_level2 = ["USER DEFINED CHARGE COST FIRST AMOUNT", "USER DEFINED CHARGE COST THIRD AMOUNT"]

# Clean Level2 column
PASO_kept["Level2"] = PASO_kept["Level2"].astype("string").str.strip()

# Keep rows with allowed Level2 values
valor_fiserv_paso_kept = PASO_kept[PASO_kept["Level2"].isin(allowed_level2)].copy()

# Removed rows
valor_fiserv_paso_removed = PASO_kept[~PASO_kept["Level2"].isin(allowed_level2)].copy()

# Validation
print("Original rows:", len(PASO_kept))
print("Kept rows:", len(valor_fiserv_paso_kept))
print("Removed rows:", len(valor_fiserv_paso_removed))

# ===== CELL BREAK =====

# -----------------------------
# LOAD MEX
# -----------------------------
MEX = pd.read_excel("MEX.xlsx")

# Standardize sales rep number
MEX = MEX.copy()
MEX["sales_rep_number"] = MEX["sales_rep_number"].astype(str).str.strip()

# -----------------------------
# 1) REMOVE rows where merchant_status == "c" from kept_mex
# -----------------------------
mask_remove_status = MEX["merchant_status"].fillna("").astype(str).str.strip().str.lower().eq("c")

removed_mex = MEX.loc[mask_remove_status].copy()
kept_mex    = MEX.loc[~mask_remove_status].copy()

"""
Removed as per discussion with Salpi & Edna

# -----------------------------
# 2) MOVE BACK rows from removed -> kept if:
#    merchant_status == "c" AND has activity values AND last_deposit_date < six_months_before
# -----------------------------
cols_to_check = ["total_settle_tickets", "net_settle_volume", "merchant_total_revenue", "STW_total_residual"]
removed_mex[cols_to_check] = removed_mex[cols_to_check].apply(pd.to_numeric, errors="coerce")

mask_back_to_kept = (
    removed_mex["merchant_status"].fillna("").astype(str).str.strip().str.lower().eq("c") &
    (pd.to_datetime(removed_mex["last_deposit_date"], errors="coerce") < six_months_before) &
    (removed_mex[cols_to_check].fillna(0).ne(0).any(axis=1))
)
to_keep   = removed_mex.loc[mask_back_to_kept].copy()
to_remove = removed_mex.loc[~mask_back_to_kept].copy()

kept_mex = pd.concat([kept_mex, to_keep], ignore_index=True)
removed_mex = to_remove
"""

# -----------------------------
# 3) REMOVE rows where sales rep is in your list (do this last)
# -----------------------------
sales_rep_numbers = ["HUBW-0000000006", "HUBW-0000000124", "HUBW-0000000024", "HUBW-0000000024"]

mask_remove_rep = kept_mex["sales_rep_number"].isin(sales_rep_numbers)

removed_mex = pd.concat([removed_mex, kept_mex.loc[mask_remove_rep]], ignore_index=True)
kept_mex = kept_mex.loc[~mask_remove_rep].copy()

# =========================================================
# NOW CLEAN ZOHO_FINAL
# =========================================================

# Using your FINAL Zoho variables
# zoho_final_kept, zoho_final_remove already exist earlier in your pipeline

statuses_to_remove = {"closed", "declined", "n/a", ""}

mask_remove_zoho = zoho_final_kept["Account Status"].fillna("").astype(str).str.strip().str.lower().isin(statuses_to_remove)

zoho_final_remove = pd.concat([zoho_final_remove, zoho_final_kept.loc[mask_remove_zoho]], ignore_index=False)
zoho_final_kept   = zoho_final_kept.loc[~mask_remove_zoho].copy()

# =========================================================
# VLOOKUP STYLE: for Zoho_keep_TSYS, pull Step 1 from MEX
# =========================================================

# Ensure you already have Zoho_keep_TSYS from the formatted zoho_final_kept split
# Zoho_keep_TSYS must contain: "Merchant Number" and "Step 1"

# ---- MEX lookup table (merchant_id -> sum of 4 cols) ----
mex_cols = [
    "visa_base_rate_discount_rev",
    "mc_base_rate_discount_rev",
    "disc_base_rate_discount_rev",
    "amex_base_rate_discount_rev",]

# numeric conversion (FIX)
kept_mex = kept_mex.copy()
kept_mex[mex_cols] = kept_mex[mex_cols].apply(pd.to_numeric, errors="coerce").fillna(0)

# compute Step1 per MEX row, then aggregate by merchant_id (VLOOKUP expects 1 value per key)
kept_mex["merchant_id_clean"] = kept_mex["merchant_id"].astype(str).str.strip()
kept_mex["mex_step1"] = kept_mex[mex_cols].sum(axis=1)

mex_step1_lookup = kept_mex.groupby("merchant_id_clean")["mex_step1"].sum()

# ---- apply to Zoho_keep_TSYS (VLOOKUP) ----
Zoho_keep_TSYS = Zoho_keep_TSYS.copy()
Zoho_keep_TSYS["Merchant_clean"] = Zoho_keep_TSYS["Merchant Number"].astype(str).str.strip()

# add values into previously-created "Step 1" column (FIXED)
Zoho_keep_TSYS["Step 1"] = Zoho_keep_TSYS["Merchant_clean"].map(mex_step1_lookup).fillna(0) # Changed from "Step1" to "Step 1"


# drop helper column if you don't want it
Zoho_keep_TSYS = Zoho_keep_TSYS.drop(columns=["Merchant_clean"], errors="ignore")


# Make sure final output keeps Step 1 (your final_cols already includes Step 1)
Zoho_keep_TSYS = Zoho_keep_TSYS[final_cols].copy()

print(Zoho_keep_TSYS)


# ===== CELL BREAK =====

"""import pandas as pd

output_file = "Monthly Min.xlsx"

# 1. Load the Excel file and print sheet names
xls = pd.ExcelFile(output_file)
print(f"Sheets in '{output_file}': {xls.sheet_names}\n")

# 2. Check the 'Fiserv' sheet
print("--- Checking 'Fiserv' sheet ---")
fiserv_df = pd.read_excel(output_file, sheet_name="Fiserv")
print("Columns in 'Fiserv' sheet:", fiserv_df.columns.tolist())
if "Step 1" in fiserv_df.columns:
    print("\nFirst 5 values of 'Step 1' column in 'Fiserv' sheet:")
    display(fiserv_df["Step 1"].head())
    print(f"Number of non-zero 'Step 1' values in 'Fiserv' sheet: {(fiserv_df['Step 1'] != 0).sum()}")
else:
    print("\n'Step 1' column not found in 'Fiserv' sheet.")

# Check the 'TSYS' sheet
print("\n--- Checking 'TSYS' sheet ---")
tsys_df = pd.read_excel(output_file, sheet_name="TSYS")
print("Columns in 'TSYS' sheet:", tsys_df.columns.tolist())
if "Step 1" in tsys_df.columns:
    print("\nFirst 5 values of 'Step 1' column in 'TSYS' sheet:")
    display(tsys_df["Step 1"].head())
    print(f"Number of non-zero 'Step 1' values in 'TSYS' sheet: {(tsys_df['Step 1'] != 0).sum()}")
else:
    print("\n'Step 1' column not found in 'TSYS' sheet.")


# 3. Check the 'Step1' sheet
print("\n--- Checking 'Step1' sheet ---")
step1_output_df_loaded = pd.read_excel(output_file, sheet_name="Step1")
print("Columns in 'Step1' sheet:", step1_output_df_loaded.columns.tolist())

required_step1_cols = [
    "Merchant Number",
    "Merchant Name",
    "%",
    "Agent Net",
    "ACA Income Amount"
]
if all(col in step1_output_df_loaded.columns for col in required_step1_cols):
    print("\nFirst 5 rows of 'Step1' sheet:")
    display(step1_output_df_loaded[required_step1_cols].head())
else:
    print("\nOne or more required columns missing in 'Step1' sheet.")

print("\n--- Confirmation Complete ---")"""

# ===== CELL BREAK =====

output_file = "Monthly Min.xlsx"      # step2 output

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    # Sheet 1
    Zoho_keep_Fiserv.to_excel(writer, sheet_name="Fiserv", index=False)

    # Sheet 2 (from uploaded file)
    step1_df.to_excel(writer, sheet_name="Step1", index=False)

    # Sheet 3
    Zoho_keep_TSYS.to_excel(writer, sheet_name="TSYS", index=False)

    # Sheet 4
    kept_mex.drop(columns=["merchant_id_clean", "mex_step1"], errors="ignore").to_excel(writer, sheet_name="MEX", index=False)

print(f"Saved: {output_file}")

# ===== CELL BREAK =====

from google.colab import files
files.download("Monthly Min.xlsx")

# ===== CELL BREAK =====

from google.colab import files
uploaded = files.upload()

# ===== CELL BREAK =====

#valor_residuals = pd.read_excel("Residuals - Valor for Step 1.xlsx", skiprows=3)

valor_residuals = pd.read_excel("Residuals - Valor Step 1.xlsx", skiprows=3)
valor_residuals.columns

# ===== CELL BREAK =====

# for tsys monthly service fee

# =========================
# 2) Clean Merchant IDs (MID1 only)
# =========================
def clean_id(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\.0+$", "", regex=True)  # remove .0
    s = s.str.replace(r"\s+", "", regex=True)
    s = s.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    return s

valor_residuals["MID1_clean"] = clean_id(valor_residuals["MID1"])
Zoho_kept["Merchant_clean"] = clean_id(Zoho_kept["Merchant Number"])

# =========================
# 3) Build Zoho lookup (KEEP AS STRING)
# =========================
fee_lookup = (
    Zoho_kept.dropna(subset=["Merchant_clean"])
        .drop_duplicates(subset=["Merchant_clean"], keep="last")
        .set_index("Merchant_clean")["TSYS Monthly Service"]
        .astype("string")  # force string
)

# =========================
# 4) Create TSYS fee column (STRING)
# =========================
valor_residuals["TSYS Monthly Service fee"] = (
    valor_residuals["MID1_clean"].map(fee_lookup).astype("string")
)

# =========================
# 5) Print matched merchants (NO scientific notation)
# =========================
matched = valor_residuals.loc[ valor_residuals["TSYS Monthly Service fee"].notna(), ["MID1", "TSYS Monthly Service fee"]]

print("Total Valor rows:", len(valor_residuals))
print("Rows filled with TSYS Monthly Service fee:", len(matched))
print("\nMerchants updated (first 100):")
print(matched.head(100).to_string(index=False))

# ===== CELL BREAK =====

# -----------------------------
# 1) Clean MID columns (critical)
# -----------------------------
valor_residuals["MID"] = valor_residuals["MID"].astype("string").str.strip()


result["Merchant Number"] = (
    result["Merchant Number"]
    .astype("string")
    .str.strip()
)

# -----------------------------
# 2) Build lookup from result
# -----------------------------
wireless_lookup = (
    result[["Merchant Number", "Wireless Count"]]
    .dropna(subset=["Merchant Number"])
    .drop_duplicates(subset=["Merchant Number"], keep="first")
    .set_index("Merchant Number")["Wireless Count"]
)

# -----------------------------
# 3) Create Wireless count column
# -----------------------------
valor_residuals["Wireless count"] = valor_residuals["MID"].map(wireless_lookup).fillna("0")


# ===== CELL BREAK =====

# clean headers
valor_residuals.columns = valor_residuals.columns.str.strip()
ASF.columns = ASF.columns.str.strip()

# clean Merchant Number the SAME way in both
def clean_mid(s):
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\.0+$", "", regex=True)
    s = s.str.replace(r"\s+", "", regex=True)
    return s

# Column A in valor_residuals = Merchant Number
valor_residuals["_mid_clean"] = clean_mid(valor_residuals.iloc[:, 0])

# ASF Merchant Number
ASF["_mid_clean"] = clean_mid(ASF["Merchant Number"])

# build lookup: ASF!A:A -> ASF!C:C
lookup = (
    ASF[["_mid_clean", "TSYS Monthly Service"]]
    .dropna(subset=["_mid_clean"])
    .drop_duplicates(subset=["_mid_clean"], keep="first")  # search_mode = 1
    .set_index("_mid_clean")["TSYS Monthly Service"]
)

# XLOOKUP result
valor_residuals["TSYS Monthly Service Fee"] = (
    valor_residuals["_mid_clean"]
    .map(lookup)
    .fillna(0)   # if_not_found = 0
)

# cleanup helper columns
valor_residuals.drop(columns=["_mid_clean"], inplace=True)
ASF.drop(columns=["_mid_clean"], inplace=True)


# ===== CELL BREAK =====

output_file = "Valor_Final.xlsx"    # step 2 output

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:

    # Sheet 1: Valor Residuals (FIRST TAB)
    valor_residuals.drop(columns=["MID1_clean","_L_clean", " ", "Unnamed: 36", "Wireless count", "TSYS Monthly Service fee","TSYS Monthly Service Fee"], inplace=True, errors="ignore")
    valor_residuals.to_excel(
        writer,
        sheet_name="Valor",
        index=False
    )

    # Sheet 2: Fiserv
    valor_fiserv_paso_kept.to_excel(
        writer,
        sheet_name="Fiserv",
        index=False
    )

    # Sheet 3: TSYS
    kept_mex.drop(columns=["merchant_id_clean", "mex_step1"], errors="ignore").to_excel(
        writer,
        sheet_name="TSYS",
        index=False
    )

    # Sheet 4
    # ASF.drop(columns=["MID1_clean"], errors="ignore") \
    #      .astype(str) \
    #      .to_excel(
    #          writer,
    #          sheet_name="ASF",
    #          index=False
    #      )

    #Sheet 5: Wireless count
    result.to_excel(writer, sheet_name="Wireless Count", index=False)

print(f"Saved: {output_file}")

# ===== CELL BREAK =====

from google.colab import files
files.download("Valor_Final.xlsx")

# ===== CELL BREAK =====

Valor = pd.read_excel("Valor Step1 October.xlsx",converters={"MID1": lambda x: "" if pd.isna(x) else str(x)})

# =========================
# 2) Clean Merchant IDs (MID1 only)
# =========================
def clean_id(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\.0+$", "", regex=True)  # remove .0
    s = s.str.replace(r"\s+", "", regex=True)
    s = s.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    return s

Valor["MID1_clean"] = clean_id(Valor["MID1"])
Zoho_kept["Merchant_clean"] = clean_id(Zoho_kept["Merchant Number"])

# =========================
# 3) Build Zoho lookup (KEEP AS STRING)
# =========================
fee_lookup = (
    Zoho_kept.dropna(subset=["Merchant_clean"])
        .drop_duplicates(subset=["Merchant_clean"], keep="last")
        .set_index("Merchant_clean")["TSYS Monthly Service"]
        .astype("string")  # force string
)

# =========================
# 4) Create TSYS fee column (STRING)
# =========================
Valor["TSYS Monthly Service fee"] = (
    Valor["MID1_clean"].map(fee_lookup).astype("string")
)

# =========================
# 5) Print matched merchants (NO scientific notation)
# =========================
matched = Valor.loc[ Valor["TSYS Monthly Service fee"].notna(), ["MID1", "TSYS Monthly Service fee"]]

print("Total Valor rows:", len(Valor))
print("Rows filled with TSYS Monthly Service fee:", len(matched))
print("\nMerchants updated (first 100):")
print(matched.head(100).to_string(index=False))

# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====

output_file = "Valor_Final.xlsx"    # step 2 output

# Fix: Ensure 'valor_residuals' DataFrame is defined.
# If it hasn't been processed in prior cells, this will load it from the original file.
# Note: If subsequent transformations (adding 'MID1_clean', 'TSYS Monthly Service fee', etc.)
# were intended, those upstream cells must still be run in order to populate those columns correctly.
# However, this line prevents the NameError for 'valor_residuals' itself.
try:
    valor_residuals
except NameError:
    import pandas as pd # Ensure pandas is imported if not already
    valor_residuals = pd.read_excel("Valor_Step1.xlsx")

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:

    # Sheet 1: Valor Residuals (FIRST TAB)
    # The 'errors="ignore"' parameter will prevent issues if the columns to drop
    # ('MID1_clean', 'TSYS Monthly Service fee', 'Wireless count', 'TSYS Monthly Service Fee')
    # were not created in upstream cells due to out-of-order execution.
    valor_residuals.drop(columns=["MID1_clean", "TSYS Monthly Service fee", "Wireless count", "TSYS Monthly Service Fee"], inplace=True, errors="ignore")
    valor_residuals.to_excel(
        writer,
        sheet_name="Valor",
        index=False
    )

    # Sheet 2: Fiserv
    valor_fiserv_paso_kept.to_excel(
        writer,
        sheet_name="Fiserv",
        index=False
    )

    # Sheet 3: TSYS
    kept_mex.to_excel(
        writer,
        sheet_name="TSYS",
        index=False
    )

    # Sheet 4: ASF
    ASF.drop(columns=["MID1_clean"], errors="ignore") \
         .astype(str) \
         .to_excel(
             writer,
             sheet_name="ASF",
             index=False
         )

print(f"Saved: {output_file}")

# ===== CELL BREAK =====

#valor_residuals = pd.read_excel("Residuals - Valor for Step 1.xlsx", skiprows=3)

# valor_residuals = pd.read_excel("Valor_Step1.xlsx", skiprows=3) # Commented out to prevent incorrect redefinition
# valor_residuals.columns


# ===== CELL BREAK =====

# for tsys monthly service fee

# =========================
# 2) Clean Merchant IDs (MID1 only)
# =========================
def clean_id(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\\.0+$", "", regex=True)  # remove .0
    s = s.str.replace(r"\\s+", "", regex=True)
    s = s.replace({"" : pd.NA, "nan": pd.NA, "None": pd.NA})
    return s

valor_residuals["MID1_clean"] = clean_id(valor_residuals["MID1"])
Zoho_kept["Merchant_clean"] = clean_id(Zoho_kept["Merchant Number"])

# =========================
# 3) Build Zoho lookup (KEEP AS STRING)
# =========================
fee_lookup = (
    Zoho_kept.dropna(subset=["Merchant_clean"])
        .drop_duplicates(subset=["Merchant_clean"], keep="last")
        .set_index("Merchant_clean")["TSYS Monthly Service"]
        .astype("string")  # force string
)

# =========================
# 4) Create TSYS fee column (STRING)
# =========================
valor_residuals["TSYS Monthly Service fee"] = (
    valor_residuals["MID1_clean"].map(fee_lookup).astype("string")
)

# =========================
# 5) Print matched merchants (NO scientific notation)
# =========================
matched = valor_residuals.loc[ valor_residuals["TSYS Monthly Service fee"].notna(), ["MID1", "TSYS Monthly Service fee"]]

print("Total Valor rows:", len(valor_residuals))
print("Rows filled with TSYS Monthly Service fee:", len(matched))
print("\nMerchants updated (first 100):")
print(matched.head(100).to_string(index=False))

# ===== CELL BREAK =====

# -----------------------------
# 1) Clean MID columns (critical)
# -----------------------------
valor_residuals["MID1"] = valor_residuals["MID1"].astype("string").str.strip()


result["Merchant Number"] = (
    result["Merchant Number"]
    .astype("string")
    .str.strip()
)

# -----------------------------
# 2) Build lookup from result
# -----------------------------
wireless_lookup = (
    result[["Merchant Number", "Wireless Count"]]
    .dropna(subset=["Merchant Number"])
    .drop_duplicates(subset=["Merchant Number"], keep="first")
    .set_index("Merchant Number")["Wireless Count"]
)

# -----------------------------
# 3) Create Wireless count column
# -----------------------------
valor_residuals["Wireless count"] = valor_residuals["MID1"].map(wireless_lookup).fillna("0")

# ===== CELL BREAK =====

# clean headers
valor_residuals.columns = valor_residuals.columns.str.strip()
ASF.columns = ASF.columns.str.strip()

# clean Merchant Number the SAME way in both
def clean_mid(s):
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\\.0+$", "", regex=True)
    s = s.str.replace(r"\\s+", "", regex=True)
    return s

# Column A in valor_residuals = Merchant Number
valor_residuals["_mid_clean"] = clean_mid(valor_residuals.iloc[:, 0])

# ASF Merchant Number
ASF["_mid_clean"] = clean_mid(ASF["Merchant Number"])

# build lookup: ASF!A:A -> ASF!C:C
lookup = (
    ASF[["_mid_clean", "TSYS Monthly Service"]]
    .dropna(subset=["_mid_clean"])
    .drop_duplicates(subset=["_mid_clean"], keep="first")  # search_mode = 1
    .set_index("_mid_clean")["TSYS Monthly Service"]
)

# XLOOKUP result
valor_residuals["TSYS Monthly Service Fee"] = (
    valor_residuals["_mid_clean"]
    .map(lookup)
    .fillna(0)   # if_not_found = 0
)

# cleanup helper columns
valor_residuals.drop(columns=["_mid_clean"], inplace=True)
ASF.drop(columns=["_mid_clean"], inplace=True)

# ===== CELL BREAK =====

# Clean headers
PASO_kept.columns = PASO_kept.columns.str.strip()

# Allowed Level2 values
allowed_level2 = ["USER DEFINED CHARGE COST FIRST AMOUNT", "USER DEFINED CHARGE COST THIRD AMOUNT"]

# Clean Level2 column
PASO_kept["Level2"] = PASO_kept["Level2"].astype("string").str.strip()

# Keep rows with allowed Level2 values
valor_fiserv_paso_kept = PASO_kept[PASO_kept["Level2"].isin(allowed_level2)].copy()

# Removed rows
valor_fiserv_paso_removed = PASO_kept[~PASO_kept["Level2"].isin(allowed_level2)].copy()

# Validation
print("Original rows:", len(PASO_kept))
print("Kept rows:", len(valor_fiserv_paso_kept))
print("Removed rows:", len(valor_fiserv_paso_removed))

# ===== CELL BREAK =====

# -----------------------------
# LOAD MEX
# -----------------------------
MEX = pd.read_excel("MEX.xlsx")

# Standardize sales rep number
MEX = MEX.copy()
MEX["sales_rep_number"] = MEX["sales_rep_number"].astype(str).str.strip()

# -----------------------------
# 1) REMOVE rows where merchant_status == "c" from kept_mex
# -----------------------------
mask_remove_status = MEX["merchant_status"].fillna("").astype(str).str.strip().str.lower().eq("c")

removed_mex = MEX.loc[mask_remove_status].copy()
kept_mex    = MEX.loc[~mask_remove_status].copy()

"""
Removed as per discussion with Salpi & Edna

# -----------------------------
# 2) MOVE BACK rows from removed -> kept if:
#    merchant_status == "c" AND has activity values AND last_deposit_date < six_months_before
# -----------------------------
cols_to_check = ["total_settle_tickets", "net_settle_volume", "merchant_total_revenue", "STW_total_residual"]
removed_mex[cols_to_check] = removed_mex[cols_to_check].apply(pd.to_numeric, errors="coerce")

mask_back_to_kept = (
    removed_mex["merchant_status"].fillna("").astype(str).str.strip().str.lower().eq("c") &
    (pd.to_datetime(removed_mex["last_deposit_date"], errors="coerce") < six_months_before) &
    (removed_mex[cols_to_check].fillna(0).ne(0).any(axis=1))
)
to_keep   = removed_mex.loc[mask_back_to_kept].copy()
to_remove = removed_mex.loc[~mask_back_to_kept].copy()

kept_mex = pd.concat([kept_mex, to_keep], ignore_index=True)
removed_mex = to_remove
"""

# -----------------------------
# 3) REMOVE rows where sales rep is in your list (do this last)
# -----------------------------
sales_rep_numbers = ["HUBW-0000000006", "HUBW-0000000124", "HUBW-0000000024", "HUBW-0000000024"]

mask_remove_rep = kept_mex["sales_rep_number"].isin(sales_rep_numbers)

removed_mex = pd.concat([removed_mex, kept_mex.loc[mask_remove_rep]], ignore_index=True)
kept_mex = kept_mex.loc[~mask_remove_rep].copy()

# =========================================================
# NOW CLEAN ZOHO_FINAL
# =========================================================

# Using your FINAL Zoho variables
# zoho_final_kept, zoho_final_remove already exist earlier in your pipeline

statuses_to_remove = {"closed", "declined", "n/a", ""}

mask_remove_zoho = zoho_final_kept["Account Status"].fillna("").astype(str).str.strip().str.lower().isin(statuses_to_remove)

zoho_final_remove = pd.concat([zoho_final_remove, zoho_final_kept.loc[mask_remove_zoho]], ignore_index=False)
zoho_final_kept   = zoho_final_kept.loc[~mask_remove_zoho].copy()

# =========================================================
# VLOOKUP STYLE: for Zoho_keep_TSYS, pull Step 1 from MEX
# =========================================================

# Ensure you already have Zoho_keep_TSYS from the formatted zoho_final_kept split
# Zoho_keep_TSYS must contain: "Merchant Number" and "Step 1"

# ---- MEX lookup table (merchant_id -> sum of 4 cols) ----
mex_cols = [
    "visa_base_rate_discount_rev",
    "mc_base_rate_discount_rev",
    "disc_base_rate_discount_rev",
    "amex_base_rate_discount_rev",]

# numeric conversion (FIX)
kept_mex = kept_mex.copy()
kept_mex[mex_cols] = kept_mex[mex_cols].apply(pd.to_numeric, errors="coerce").fillna(0)

# compute Step1 per MEX row, then aggregate by merchant_id (VLOOKUP expects 1 value per key)
kept_mex["merchant_id_clean"] = kept_mex["merchant_id"].astype(str).str.strip()
kept_mex["mex_step1"] = kept_mex[mex_cols].sum(axis=1)

mex_step1_lookup = kept_mex.groupby("merchant_id_clean")["mex_step1"].sum()

# ---- apply to Zoho_keep_TSYS (VLOOKUP) ----
Zoho_keep_TSYS = Zoho_keep_TSYS.copy()
Zoho_keep_TSYS["Merchant_clean"] = Zoho_keep_TSYS["Merchant Number"].astype(str).str.strip()

# add values into previously-created "Step 1" column (FIXED)
Zoho_keep_TSYS["Step 1"] = Zoho_keep_TSYS["Merchant_clean"].map(mex_step1_lookup).fillna(0) # Changed from "Step1" to "Step 1"


# drop helper column if you don't want it
Zoho_keep_TSYS = Zoho_keep_TSYS.drop(columns=["Merchant_clean"], errors="ignore")


# Make sure final output keeps Step 1 (your final_cols already includes Step 1)
Zoho_keep_TSYS = Zoho_keep_TSYS[final_cols].copy()

print(Zoho_keep_TSYS)


# ===== CELL BREAK =====

output_file = "Valor_Final.xlsx"    # step 2 output

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:

    # Sheet 1: Valor Residuals (FIRST TAB)
    valor_residuals.drop(columns=["MID1_clean"], inplace=True, errors="ignore")
    valor_residuals.to_excel(
        writer,
        sheet_name="Valor",
        index=False
    )

    # Sheet 2: Fiserv
    valor_fiserv_paso_kept.to_excel(
        writer,
        sheet_name="Fiserv",
        index=False
    )

    # Sheet 3: TSYS
    kept_mex.to_excel(
        writer,
        sheet_name="TSYS",
        index=False
    )

    # Sheet 4: ASF
    ASF.drop(columns=["MID1_clean"], errors="ignore") \
         .astype(str) \
         .to_excel(
             writer,
             sheet_name="ASF",
             index=False
         )

print(f"Saved: {output_file}")

# ===== CELL BREAK =====

from google.colab import files
files.download("Valor_Final.xlsx")

# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====


# =========================
# INPUT: user-uploaded Step1 source file (either 1-sheet OR 4-sheet workbook)
# =========================
input_file = "Monthly min and annual PCI with Step1 Output.xlsx"  # <-- user upload path
"""
# =========================
# 1) Read Step1 data from the upload
#    - If workbook has 1 sheet -> copy that sheet
#    - Else (multiple sheets) -> copy the "Step1" sheet if present, otherwise copy the first sheet
# =========================
xls = pd.ExcelFile(input_file)

if len(xls.sheet_names) == 1:
    step1_df = pd.read_excel(input_file, sheet_name=xls.sheet_names[0], skiprows=0)
else:
    step1_sheet = "Step1" if "Step1" in xls.sheet_names else xls.sheet_names[0]
    step1_df = pd.read_excel(input_file, sheet_name=step1_sheet, skiprows=0)
"""
step1_df = pd.read_excel(input_file, sheet_name="Sheet1", skiprows=3)

# (Optional) keep it clean for Excel export
step1_df.columns = step1_df.columns.astype(str).str.strip()

# ===== CELL BREAK =====

step1_df

# ===== CELL BREAK =====

"""

xls = pd.ExcelFile(input_file)
sheet_to_use = (
    xls.sheet_names[0]
    if len(xls.sheet_names) == 1
    else ("Step1" if "Step1" in xls.sheet_names else xls.sheet_names[0]))

step1_df = pd.read_excel(input_file, sheet_name=sheet_to_use, header=3)
"""
# --- Clean column headers ---
Zoho_keep_Fiserv.columns = Zoho_keep_Fiserv.columns.str.strip()
step1_df.columns = step1_df.columns.astype(str).str.strip()

# --- Column names ---
LOOKUP_COL = "MerchantNumber"        # Step1 column A
RETURN_COL = "ACA Income Amount"     # Step1 column E
ZOHO_MERCH_COL = "Merchant Number"   # Zoho_keep_Fiserv lookup column

# --- Normalize merchant numbers ---
Zoho_keep_Fiserv[ZOHO_MERCH_COL] = Zoho_keep_Fiserv[ZOHO_MERCH_COL].astype("string").str.strip()
step1_df[LOOKUP_COL] = step1_df[LOOKUP_COL].astype("string").str.strip()

# --- Build lookup (Excel VLOOKUP equivalent) ---
aca_lookup = (
    step1_df[[LOOKUP_COL, RETURN_COL]]
    .dropna(subset=[LOOKUP_COL])
    .drop_duplicates(subset=[LOOKUP_COL], keep="first")
    .set_index(LOOKUP_COL)[RETURN_COL]
)

# --- Apply lookup directly into existing "Step1" column ---
Zoho_keep_Fiserv["Step1"] = (
    Zoho_keep_Fiserv[ZOHO_MERCH_COL]
    .map(aca_lookup)
    .fillna(0)
)

"""
# --- Apply lookup ---
Zoho_keep_Fiserv["ACA Income Amount"] = Zoho_keep_Fiserv[ZOHO_MERCH_COL].map(aca_lookup)
"""
# --- Excel-like behavior ---
Zoho_keep_Fiserv["Step1"] = Zoho_keep_Fiserv["Step1"].fillna(0)


# ===== CELL BREAK =====

# =========================
# 2) Write your final output file
#    Step1 sheet is populated with the extracted step1_df
# =========================
output_file = "Monthly Min.xlsx"      # step2 output

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    # Sheet 1
    Zoho_keep_Fiserv.to_excel(writer, sheet_name="Fiserv", index=False)

    # Sheet 2 (from uploaded file)
    step1_df.to_excel(writer, sheet_name="Step1", index=False)

    # Sheet 3
    Zoho_keep_TSYS.to_excel(writer, sheet_name="TSYS", index=False)

    # Sheet 4
    kept_mex.to_excel(writer, sheet_name="MEX", index=False)

print(f"Saved: {output_file}")
#print(f"Step1 copied from: {input_file} | sheet used: {xls.sheet_names[0] if len(xls.sheet_names)==1 else ('Step1' if 'Step1' in xls.sheet_names else xls.sheet_names[0])}")


# ===== CELL BREAK =====

from google.colab import files
files.download("Monthly Min.xlsx")

# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====

Valor

# ===== CELL BREAK =====

# Clean headers
PASO_kept.columns = PASO_kept.columns.str.strip()

# Allowed Level2 values
allowed_level2 = ["USER DEFINED CHARGE COST FIRST AMOUNT", "USER DEFINED CHARGE COST THIRD AMOUNT"]

# Clean Level2 column
PASO_kept["Level2"] = PASO_kept["Level2"].astype("string").str.strip()

# Keep rows with allowed Level2 values
valor_fiserv_paso_kept = PASO_kept[PASO_kept["Level2"].isin(allowed_level2)].copy()

# Removed rows
valor_fiserv_paso_removed = PASO_kept[~PASO_kept["Level2"].isin(allowed_level2)].copy()

# Validation
print("Original rows:", len(PASO_kept))
print("Kept rows:", len(valor_fiserv_paso_kept))
print("Removed rows:", len(valor_fiserv_paso_removed))

# ===== CELL BREAK =====

kept_mex

# ===== CELL BREAK =====

#ASF
# Zoho( Raw file )   from this file get the TSYS monthly service fee and create a new column for it in zoho_final_kept


# =========================
# Add "TSYS Monthly Service" to zoho_final_kept
# Match on Merchant Number (cleaned)
# =========================

# safe copies
zoho = zoho.copy()
zoho_final_kept = zoho_final_kept.copy()

# strip headers
zoho.columns = zoho.columns.str.strip()
zoho_final_kept.columns = zoho_final_kept.columns.str.strip()

# clean Merchant Number identically in both
def clean_mid(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\.0+$", "", regex=True)
    s = s.str.replace(r"\s+", "", regex=True)
    s = s.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    return s

zoho["_mid_clean"] = clean_mid(zoho["Merchant Number"])
zoho_final_kept["_mid_clean"] = clean_mid(zoho_final_kept["Merchant Number"])

# build lookup from zoho
tsys_lookup = (
    zoho[["_mid_clean", "TSYS Monthly Service"]]
    .dropna(subset=["_mid_clean"])
    .drop_duplicates(subset=["_mid_clean"], keep="first")
    .set_index("_mid_clean")["TSYS Monthly Service"]
)

# map into zoho_final_kept
zoho_final_kept["TSYS Monthly Service"] = zoho_final_kept["_mid_clean"].map(tsys_lookup)

# cleanup helper column
zoho.drop(columns=["_mid_clean"], inplace=True)
zoho_final_kept.drop(columns=["_mid_clean"], inplace=True)

# =========================
# Create ASF dataframe from zoho_final_kept
# =========================

ASF = (
    zoho_final_kept[
        [
            "Merchant Number",
            "Account Name",
            "TSYS Monthly Service",
        ]
    ]
    .copy()
    .drop_duplicates(subset=["Merchant Number"], keep="first")
    .reset_index(drop=True)
)


ASF



# ===== CELL BREAK =====

#valor_residuals = pd.read_excel("Residuals - Valor for Step 1.xlsx", skiprows=3)

valor_residuals = pd.read_excel("Valor_Step1.xlsx")
valor_residuals.columns

# ===== CELL BREAK =====

# for tsys monthly service fee

# =========================
# 2) Clean Merchant IDs (MID1 only)
# =========================
def clean_id(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\\.0+$", "", regex=True)  # remove .0
    s = s.str.replace(r"\\s+", "", regex=True)
    s = s.replace({"" : pd.NA, "nan": pd.NA, "None": pd.NA})
    return s

valor_residuals["MID1_clean"] = clean_id(valor_residuals["MID1"])
Zoho_kept["Merchant_clean"] = clean_id(Zoho_kept["Merchant Number"])

# =========================
# 3) Build Zoho lookup (KEEP AS STRING)
# =========================
fee_lookup = (
    Zoho_kept.dropna(subset=["Merchant_clean"])
        .drop_duplicates(subset=["Merchant_clean"], keep="last")
        .set_index("Merchant_clean")["TSYS Monthly Service"]
        .astype("string")  # force string
)

# =========================
# 4) Create TSYS fee column (STRING)
# =========================
valor_residuals["TSYS Monthly Service fee"] = (
    valor_residuals["MID1_clean"].map(fee_lookup).astype("string")
)

# =========================
# 5) Print matched merchants (NO scientific notation)
# =========================
matched = valor_residuals.loc[ valor_residuals["TSYS Monthly Service fee"].notna(), ["MID1", "TSYS Monthly Service fee"]]

print("Total Valor rows:", len(valor_residuals))
print("Rows filled with TSYS Monthly Service fee:", len(matched))
print("\nMerchants updated (first 100):")
print(matched.head(100).to_string(index=False))

# ===== CELL BREAK =====

# -----------------------------
# 1) Clean MID columns (critical)
# -----------------------------
valor_residuals["MID1"] = valor_residuals["MID1"].astype("string").str.strip()


result["Merchant Number"] = (
    result["Merchant Number"]
    .astype("string")
    .str.strip()
)

# -----------------------------
# 2) Build lookup from result
# -----------------------------
wireless_lookup = (
    result[["Merchant Number", "Wireless Count"]]
    .dropna(subset=["Merchant Number"])
    .drop_duplicates(subset=["Merchant Number"], keep="first")
    .set_index("Merchant Number")["Wireless Count"]
)

# -----------------------------
# 3) Create Wireless count column
# -----------------------------
valor_residuals["Wireless count"] = valor_residuals["MID1"].map(wireless_lookup).fillna("0")

# ===== CELL BREAK =====

# clean headers
valor_residuals.columns = valor_residuals.columns.str.strip()
ASF.columns = ASF.columns.str.strip()

# clean Merchant Number the SAME way in both
def clean_mid(s):
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\\.0+$", "", regex=True)
    s = s.str.replace(r"\\s+", "", regex=True)
    return s

# Column A in valor_residuals = Merchant Number
valor_residuals["_mid_clean"] = clean_mid(valor_residuals.iloc[:, 0])

# ASF Merchant Number
ASF["_mid_clean"] = clean_mid(ASF["Merchant Number"])

# build lookup: ASF!A:A -> ASF!C:C
lookup = (
    ASF[["_mid_clean", "TSYS Monthly Service"]]
    .dropna(subset=["_mid_clean"])
    .drop_duplicates(subset=["_mid_clean"], keep="first")  # search_mode = 1
    .set_index("_mid_clean")["TSYS Monthly Service"]
)

# XLOOKUP result
valor_residuals["TSYS Monthly Service Fee"] = (
    valor_residuals["_mid_clean"]
    .map(lookup)
    .fillna(0)   # if_not_found = 0
)

# cleanup helper columns
valor_residuals.drop(columns=["_mid_clean"], inplace=True)
ASF.drop(columns=["_mid_clean"], inplace=True)

# ===== CELL BREAK =====



# ===== CELL BREAK =====

output_file = "Valor_Final.xlsx"    # step 2 output

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:

    # Sheet 1: Valor Residuals (FIRST TAB)
    valor_residuals.drop(columns=["MID1_clean", "TSYS Monthly Service fee", "Wireless count", "TSYS Monthly Service Fee"], inplace=True, errors="ignore")
    valor_residuals.to_excel(
        writer,
        sheet_name="Valor",
        index=False
    )

    # Sheet 2: Fiserv
    valor_fiserv_paso_kept.to_excel(
        writer,
        sheet_name="Fiserv",
        index=False
    )

    # Sheet 3: TSYS
    kept_mex.to_excel(
        writer,
        sheet_name="TSYS",
        index=False
    )

    # Sheet 4: ASF
    ASF.drop(columns=["MID1_clean"], errors="ignore") \
         .astype(str) \
         .to_excel(
             writer,
             sheet_name="ASF",
             index=False
         )

print(f"Saved: {output_file}")

# ===== CELL BREAK =====

from google.colab import files
files.download("Valor_Final.xlsx")

# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====



# ===== CELL BREAK =====

Valor = pd.read_excel("Valor_Step1.xlsx",converters={"MID1": lambda x: "" if pd.isna(x) else str(x)})

# =========================
# 2) Clean Merchant IDs (MID1 only)
# =========================
def clean_id(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    s = s.str.replace(r"\.0+$", "", regex=True)  # remove .0
    s = s.str.replace(r"\s+", "", regex=True)
    s = s.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    return s

Valor["MID1_clean"] = clean_id(Valor["MID1"])
Zoho_kept["Merchant_clean"] = clean_id(Zoho_kept["Merchant Number"])

# =========================
# 3) Build Zoho lookup (KEEP AS STRING)
# =========================
fee_lookup = (
    Zoho_kept.dropna(subset=["Merchant_clean"])
        .drop_duplicates(subset=["Merchant_clean"], keep="last")
        .set_index("Merchant_clean")["TSYS Monthly Service"]
        .astype("string")  # force string
)

# =========================
# 4) Create TSYS fee column (STRING)
# =========================
Valor["TSYS Monthly Service fee"] = (
    Valor["MID1_clean"].map(fee_lookup).astype("string")
)

# =========================
# 5) Print matched merchants (NO scientific notation)
# =========================
matched = Valor.loc[ Valor["TSYS Monthly Service fee"].notna(), ["MID1", "TSYS Monthly Service fee"]]

print("Total Valor rows:", len(Valor))
print("Rows filled with TSYS Monthly Service fee:", len(matched))
print("\nMerchants updated (first 100):")
print(matched.head(100).to_string(index=False))

# ===== CELL BREAK =====

import pandas as pd

output_file_name = "Valor_Final.xlsx"

try:
    # Load the Valor_Final.xlsx file
    valor_final_xls = pd.ExcelFile(output_file_name)

    # Check if 'Valor' sheet exists
    if 'Valor' in valor_final_xls.sheet_names:
        # Read the 'Valor' sheet into a DataFrame
        valor_sheet_df = pd.read_excel(valor_final_xls, sheet_name='Valor')

        print("Columns in 'Valor' sheet:")
        print(valor_sheet_df.columns.tolist())
        print("\nFirst 5 rows of 'Valor' sheet:")
        display(valor_sheet_df.head())
    else:
        print(f"Sheet 'Valor' not found in {output_file_name}.")

except FileNotFoundError:
    print(f"Error: {output_file_name} not found. Please ensure the file exists.")
except Exception as e:
    print(f"An error occurred: {e}")


# ===== CELL BREAK =====

Zoho_keep_Fiserv = Zoho_keep_Fiserv.rename(columns={'Step1': 'Step 1'})

# ===== CELL BREAK =====

Zoho_keep_TSYS = Zoho_keep_TSYS.rename(columns={'Step1': 'Step 1'})

# ===== CELL BREAK =====

output_file = "Monthly min and annual PCI without Step1 Output.xlsx"

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    # Sheet 1
    Zoho_keep_Fiserv.to_excel(writer, sheet_name="Fiserv", index=False)

    # Sheet 2 (blank)
    pd.DataFrame().to_excel(writer, sheet_name="Step 1", index=False)

    # Sheet 3
    Zoho_keep_TSYS.to_excel(writer, sheet_name="TSYS", index=False)

    # Sheet 4
    kept_mex = kept_mex.drop(columns=["merchant_id_clean", "mex_step1"], errors="ignore")
    kept_mex.to_excel(writer, sheet_name="MEX", index=False)

print(f"Saved: {output_file}")