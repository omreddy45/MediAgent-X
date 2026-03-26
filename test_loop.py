import requests
import json
import time

API = "http://localhost:8000/api/v1"

def test_loop():
    print("Testing Iterative Loop...")
    payload = {
        "user_id": "TEST_001",
        "symptoms": ["chest pain"],
        "patient_profile_override": {
            "age": 45,
            "conditions": [],
            "medications": []
        }
    }
    
    r1 = requests.post(f"{API}/consult", json=payload)
    data1 = r1.json()
    print(f"Iteration 1 Status: {data1.get('status')}")
    
    if data1.get("status") == "need_more_info":
        q = data1.get("question")
        print(f"Agent Asked: {q}")
        print("Logs:")
        for log in data1.get("iteration_logs", []):
            print(f"  {log}")
            
        print("\nSending Follow-up Response...")
        # Simulate user answering the question
        payload["extra_answers"] = {
            q: "It feels like a sharp, shooting pain rather than a heavy pressure. It started 2 days ago."
        }
        
        r2 = requests.post(f"{API}/consult", json=payload)
        data2 = r2.json()
        print(f"Iteration 2 Status: {data2.get('status')}")
        
        print("Final Logs:")
        for log in data2.get("iteration_logs", []):
            print(f"  {log}")
            
        if data2.get("status") == "success":
            print("\nFinal Conditions Predicted:")
            for cond in data2["data"]["conditions"][:2]:
                print(f"- {cond['name']} ({cond.get('confidence', 'N/A')})")
    else:
        print("Pipeline did not ask for follow-up. Confidence was high enough on first try.")
        print(json.dumps(data1.get("iteration_logs", []), indent=2))

if __name__ == "__main__":
    test_loop()
