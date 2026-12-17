import requests
import os
from msal import ConfidentialClientApplication
from dotenv import load_dotenv

def get_token():
    load_dotenv()
    CLIENT_ID = os.getenv("CLIENT_ID")
    CLIENT_SECRET = os.getenv("CLIENT_SECRET")
    TENANT_ID = os.getenv("TENANT_ID")

    AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"

    SCOPE = [
        "https://analysis.windows.net/powerbi/api/.default"
    ]
    app = ConfidentialClientApplication(
        CLIENT_ID,
        authority=AUTHORITY,
        client_credential=CLIENT_SECRET
    )

    token = app.acquire_token_for_client(
        scopes=SCOPE
    )

    return token["access_token"]


def execute_dax(dax_query):
    load_dotenv()
    token = get_token()
    DATASET_ID = os.getenv("DATASET_ID")

    url = f"https://api.powerbi.com/v1.0/myorg/datasets/{DATASET_ID}/executeQueries"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    body = {
        "queries": [
            {
                "query": dax_query
            }
        ]
    }

    response = requests.post(
        url,
        headers=headers,
        json=body
    )
    print (response)
    return response.json()

# Main Run
if __name__ == "__main__":
        #Test RUN
        result = execute_dax("EVALUATE VAR StartOfLastMonth = DATE(YEAR(TODAY()), MONTH(TODAY()) - 1, 1) VAR EndOfLastMonth = EOMONTH(TODAY(), -1) RETURN ROW( \"Total Defects\",CALCULATE([Total Defects],Dim_Line[Production Line] = \"Vega\", Dim_Date[Date] >= StartOfLastMonth && Dim_Date[Date] <= EndOfLastMonth))")
        print(result)



