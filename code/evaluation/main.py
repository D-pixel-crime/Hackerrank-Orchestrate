import os
import pandas as pd

def main():
    # Read output.csv and sample_claims.csv
    predictions = pd.read_csv('output.csv')
    ground_truth = pd.read_csv('dataset/sample_claims.csv')
    
    # Merge on user_id to compare
    merged = pd.merge(predictions, ground_truth, on='user_id', suffixes=('_pred', '_gt'))
    
    if len(merged) == 0:
        print("No matching rows found between predictions and ground truth.")
        return
        
    # Calculate Accuracy Percentages
    claim_status_acc = (merged['claim_status_pred'] == merged['claim_status_gt']).mean() * 100
    issue_type_acc = (merged['issue_type_pred'] == merged['issue_type_gt']).mean() * 100
    severity_acc = (merged['severity_pred'] == merged['severity_gt']).mean() * 100
    
    # Calculate Operational Metrics
    total_model_calls = len(predictions)
    
    total_images_processed = 0
    for paths in predictions['image_paths']:
        if pd.notna(paths):
            total_images_processed += len(str(paths).split(';'))
            
    estimated_cost = total_images_processed * 0.0025
    
    # Generate Evaluation Report Markdown
    report = f"""# Evaluation Report

## Accuracy Metrics
- **Claim Status Accuracy:** {claim_status_acc:.2f}%
- **Issue Type Accuracy:** {issue_type_acc:.2f}%
- **Severity Accuracy:** {severity_acc:.2f}%

## Operational Analysis
- **Total Model Calls:** {total_model_calls}
- **Total Images Processed:** {total_images_processed}
- **Estimated Cost:** ${estimated_cost:.4f}
"""
    
    os.makedirs('code/evaluation', exist_ok=True)
    with open('code/evaluation/evaluation_report.md', 'w') as f:
        f.write(report)
        
    print("Successfully generated code/evaluation/evaluation_report.md with accuracy and operational metrics.")

if __name__ == "__main__":
    main()
