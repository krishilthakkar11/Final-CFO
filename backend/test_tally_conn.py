import os
import sys

# Add parent directory to path so app imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.tally_client import tally_client

def test_tally_connection():
    print("Testing connection to Tally Prime on http://localhost:9000...")
    try:
        raw_xml_response = tally_client.fetch_active_companies()
        print("\nSUCCESS: Connection to Tally Prime was established successfully!\n")
        print("--- RAW XML RESPONSE FROM TALLY ---")
        print(raw_xml_response)
        print("-----------------------------------")
    except Exception as e:
        print("\nERROR: Failed to communicate with Tally Prime.")
        print(f"Details: {e}")
        print("\nTroubleshooting Tips:")
        print("1. Make sure Tally Prime is currently open and running.")
        print("2. Ensure Tally HTTP Server is enabled on port 9000:")
        print("   In Tally: F1 (Help) -> Settings -> Connectivity -> Enable HTTP Server -> Yes (Port 9000)")
        sys.exit(1)

if __name__ == "__main__":
    test_tally_connection()
