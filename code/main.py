import os
import pandas as pd
from vlm_evaluator import analyze_claim

def main():
    # Target Production Data
    claims_df = pd.read_csv('dataset/claims.csv')
    history_df = pd.read_csv('dataset/user_history.csv')
    
    # Check for missing user_ids in history
    missing_users = set(claims_df['user_id']) - set(history_df['user_id'])
    if missing_users:
        print(f"WARNING: The following user_ids are missing in user_history.csv: {missing_users}")
        
    # Create an empty list to store the final output rows
    output_rows = []
    
    print(f"Processing {len(claims_df)} claims...")
    
    # Iterate over every row
    for idx, row in claims_df.iterrows():
        user_id = row['user_id']
        raw_image_paths = row['image_paths']
        user_claim = row['user_claim']
        claim_object = row['claim_object']
        
        # Format image paths properly
        formatted_paths = []
        for path in str(raw_image_paths).split(';'):
            formatted_paths.append(os.path.join("dataset", path.strip()))
            
        # Look up user history profile
        user_history_row = history_df[history_df['user_id'] == user_id]
        
        past_claim_count = 0
        history_flags = "none"
        user_history_summary = "No history available"
        
        if not user_history_row.empty:
            user_history_row = user_history_row.iloc[0]
            past_claim_count = user_history_row.get('past_claim_count', 0)
            history_flags = str(user_history_row.get('history_flags', 'none'))
            user_history_summary = str(user_history_row.get('history_summary', 'No history available'))
            
        # Call the Evaluator
        vlm_json = analyze_claim(
            image_paths_list=formatted_paths,
            user_claim=user_claim,
            claim_object=claim_object,
            user_history_summary=user_history_summary
        )
        
        # Apply Deterministic Rules for risk filter
        try:
            count = int(past_claim_count)
        except (ValueError, TypeError):
            count = 0
            
        needs_flag = False
        if count > 3:
            needs_flag = True
        
        history_flags_lower = history_flags.lower()
        if history_flags_lower != 'none' and history_flags_lower != 'nan':
            needs_flag = True
            
        if needs_flag:
            current_risk_flags = vlm_json.get('risk_flags', 'none')
            if current_risk_flags == 'none':
                vlm_json['risk_flags'] = 'user_history_risk'
            else:
                if 'user_history_risk' not in current_risk_flags:
                    vlm_json['risk_flags'] = current_risk_flags + ';user_history_risk'
                    
        # Populate dictionary matching the 14 required columns
        final_row = {
            "user_id": user_id,
            "image_paths": raw_image_paths,
            "user_claim": user_claim,
            "claim_object": claim_object,
            "evidence_standard_met": vlm_json.get("evidence_standard_met"),
            "evidence_standard_met_reason": vlm_json.get("evidence_standard_met_reason"),
            "risk_flags": vlm_json.get("risk_flags"),
            "issue_type": vlm_json.get("issue_type"),
            "object_part": vlm_json.get("object_part"),
            "claim_status": vlm_json.get("claim_status"),
            "claim_status_justification": vlm_json.get("claim_status_justification"),
            "supporting_image_ids": vlm_json.get("supporting_image_ids"),
            "valid_image": vlm_json.get("valid_image"),
            "severity": vlm_json.get("severity")
        }
        
        output_rows.append(final_row)
        
    # Export to output.csv
    output_df = pd.DataFrame(output_rows, columns=[
        "user_id", "image_paths", "user_claim", "claim_object", 
        "evidence_standard_met", "evidence_standard_met_reason", 
        "risk_flags", "issue_type", "object_part", "claim_status", 
        "claim_status_justification", "supporting_image_ids", 
        "valid_image", "severity"
    ])
    
    output_df.to_csv('output.csv', index=False)
    print("\nSuccessfully processed all rows and exported to output.csv.")

if __name__ == "__main__":
    main()
