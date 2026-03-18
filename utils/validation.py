
from dataclasses import dataclass
from typing import Iterable

@dataclass(frozen=True)
class FileSpec:
    key: str
    display_name: str
    extensions: tuple[str, ...]
    name_tokens: tuple[str, ...]
    help_text: str = ""

STEP1_SPECS = [
    FileSpec("synoptic_tsys", "Synoptic_Tsys.csv", ("csv",), ("synoptic", "tsys"), "CSV file"),
    FileSpec("s2_09_3900", "S2_09_3900.csv", ("csv",), ("s2", "3900"), "CSV file"),
    FileSpec("synoptic_fiserv", "Synoptic_Fiserv.csv", ("csv",), ("synoptic", "fiserv"), "CSV file"),
    FileSpec("s1_09_1800", "S1_09_1800.csv", ("csv",), ("s1", "1800"), "CSV file"),
    FileSpec("zoho_reports", "Zoho_Reports.xlsx", ("xlsx", "xls"), ("zoho",), "Excel file"),
    FileSpec("valor_step1", "Valor_Step1.xlsx", ("xlsx", "xls"), ("valor", "step1"), "Excel file"),
    FileSpec("mex", "MEX.xlsx", ("xlsx", "xls"), ("mex",), "Excel file"),
    FileSpec("wireless_report", "Wireless Report - New (IRIS).xlsx", ("xlsx", "xls"), ("wireless", "iris"), "Excel file"),
]

STEP2_SPECS = [
    FileSpec("monthly_min_with_step1", "Monthly min and annual PCI with Step1 Output", ("xlsx","xls","csv"), ("monthly", "step1"), "Excel or CSV"),
    FileSpec("residuals_valor_step1", "Residuals - Valor Step 1", ("xlsx","xls","csv"), ("valor", "step", "1"), "Excel or CSV"),
]

def _normalized(name: str) -> str:
    return name.lower().replace("_", " ").replace("-", " ")

def validate_required_uploads(uploaded_map, specs: Iterable[FileSpec]) -> list[str]:
    errors = []
    for spec in specs:
        f = uploaded_map.get(spec.key)
        if f is None:
            errors.append(f"Missing file: {spec.display_name}")
            continue
        ext = f.name.rsplit(".", 1)[-1].lower() if "." in f.name else ""
        if ext not in spec.extensions:
            errors.append(f"{spec.display_name}: invalid file type '.{ext}'. Expected {', '.join(spec.extensions)}")
        normalized = _normalized(f.name)
        missing = [t for t in spec.name_tokens if t not in normalized]
        if missing:
            errors.append(f"{spec.display_name}: filename does not match expected pattern. Missing token(s): {', '.join(missing)}")
    return errors
