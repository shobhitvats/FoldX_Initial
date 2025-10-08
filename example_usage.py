"""
Example Usage Script for FoldX Mutation Prediction API
======================================================
Demonstrates various ways to use the API and FoldXRunner class.

This script provides examples for:
1. Direct API calls using requests
2. Using FoldXRunner class programmatically
3. Batch processing multiple PDB files
4. Error handling patterns
"""

import os
import json
import requests
from pathlib import Path


# ==========================================
# Example 1: Simple API Request
# ==========================================

def example_api_request():
    """
    Basic example: Send a single PDB file with mutations to the API.
    """
    print("\n" + "="*60)
    print("Example 1: Simple API Request")
    print("="*60)
    
    # API endpoint
    url = 'http://localhost:5000/predict_ddg'
    
    # Prepare PDB file
    pdb_file_path = 'example_protein.pdb'
    
    # Check if file exists
    if not os.path.exists(pdb_file_path):
        print(f"⚠️  File not found: {pdb_file_path}")
        print("Creating a minimal example PDB file...")
        
        # Create minimal example PDB
        with open(pdb_file_path, 'w') as f:
            f.write("""ATOM      1  N   MET A   1      20.154  29.699   5.276  1.00 49.05           N
ATOM      2  CA  MET A   1      21.509  29.939   4.783  1.00 49.05           C
ATOM      3  C   MET A   1      22.399  28.702   4.881  1.00 49.05           C
END
""")
    
    # Define mutations to test
    mutations = ['EA42G', 'YC100A', 'RB55K']
    
    # Prepare request
    files = {'pdb_file': open(pdb_file_path, 'rb')}
    data = {'mutations': json.dumps(mutations)}
    
    try:
        print(f"📤 Sending request to {url}")
        print(f"   PDB file: {pdb_file_path}")
        print(f"   Mutations: {mutations}")
        
        response = requests.post(url, files=files, data=data)
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Success!")
            print(f"   PDB: {result['pdb_filename']}")
            print(f"   Predictions:")
            for pred in result['predictions']:
                ddg = pred.get('ddg_kcal_mol', 'N/A')
                print(f"      {pred['mutation']}: {ddg} kcal/mol")
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(f"   {response.json().get('message', 'Unknown error')}")
    
    except requests.exceptions.ConnectionError:
        print("\n❌ Connection Error: Is the API server running?")
        print("   Start it with: python app.py")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
    finally:
        files['pdb_file'].close()


# ==========================================
# Example 2: Using FoldXRunner Directly
# ==========================================

def example_direct_runner():
    """
    Example: Use FoldXRunner class directly without the API.
    Useful for scripts and pipelines.
    """
    print("\n" + "="*60)
    print("Example 2: Using FoldXRunner Directly")
    print("="*60)
    
    try:
        from foldx_runner import FoldXRunner, calculate_ddg
        
        pdb_file = 'example_protein.pdb'
        mutations = ['EA42G', 'YC100A']
        
        if not os.path.exists(pdb_file):
            print(f"⚠️  File not found: {pdb_file}")
            return
        
        print(f"📊 Running FoldX analysis...")
        print(f"   PDB: {pdb_file}")
        print(f"   Mutations: {mutations}")
        
        # Method 1: Using convenience function
        print("\n   Method 1: Convenience function")
        predictions = calculate_ddg(pdb_file, mutations)
        
        for pred in predictions:
            print(f"      {pred['mutation']}: {pred['ddg_kcal_mol']} kcal/mol")
        
        # Method 2: Using FoldXRunner class directly
        print("\n   Method 2: FoldXRunner class")
        runner = FoldXRunner()
        
        with open(pdb_file, 'rb') as f:
            pdb_content = f.read()
        
        results = runner.run_buildmodel(pdb_content, mutations, pdb_file)
        
        print(f"   Processed: {results['pdb_filename']}")
        print(f"   Temp dir: {results['temp_dir']}")
        print(f"   Predictions: {len(results['predictions'])} mutations")
        
    except ImportError:
        print("❌ Could not import FoldXRunner module")
    except Exception as e:
        print(f"❌ Error: {e}")


# ==========================================
# Example 3: Batch Processing
# ==========================================

def example_batch_processing():
    """
    Example: Process multiple PDB files in batch.
    """
    print("\n" + "="*60)
    print("Example 3: Batch Processing Multiple PDB Files")
    print("="*60)
    
    # List of PDB files to process
    pdb_files = [
        'protein1.pdb',
        'protein2.pdb',
        'protein3.pdb'
    ]
    
    # Common mutations to test across all proteins
    mutations = ['EA42G', 'LC100A']
    
    url = 'http://localhost:5000/predict_ddg'
    
    results_summary = []
    
    for pdb_file in pdb_files:
        if not os.path.exists(pdb_file):
            print(f"⚠️  Skipping {pdb_file} (not found)")
            continue
        
        print(f"\n📤 Processing {pdb_file}...")
        
        try:
            files = {'pdb_file': open(pdb_file, 'rb')}
            data = {'mutations': json.dumps(mutations)}
            
            response = requests.post(url, files=files, data=data, timeout=300)
            files['pdb_file'].close()
            
            if response.status_code == 200:
                result = response.json()
                results_summary.append({
                    'pdb': pdb_file,
                    'status': 'success',
                    'predictions': result['predictions']
                })
                print(f"   ✅ Success - {len(result['predictions'])} predictions")
            else:
                results_summary.append({
                    'pdb': pdb_file,
                    'status': 'error',
                    'message': response.json().get('message', 'Unknown error')
                })
                print(f"   ❌ Failed: {response.json().get('message')}")
        
        except Exception as e:
            results_summary.append({
                'pdb': pdb_file,
                'status': 'error',
                'message': str(e)
            })
            print(f"   ❌ Error: {e}")
    
    # Save results summary
    output_file = 'batch_results.json'
    with open(output_file, 'w') as f:
        json.dump(results_summary, f, indent=2)
    
    print(f"\n📁 Results saved to: {output_file}")
    print(f"   Processed: {len([r for r in results_summary if r['status'] == 'success'])}/{len(results_summary)}")


# ==========================================
# Example 4: Error Handling
# ==========================================

def example_error_handling():
    """
    Example: Proper error handling for various scenarios.
    """
    print("\n" + "="*60)
    print("Example 4: Error Handling Patterns")
    print("="*60)
    
    url = 'http://localhost:5000/predict_ddg'
    
    # Test cases with expected errors
    test_cases = [
        {
            'name': 'Invalid mutation format',
            'pdb': 'example_protein.pdb',
            'mutations': ['INVALID', 'EA42']
        },
        {
            'name': 'Empty mutations list',
            'pdb': 'example_protein.pdb',
            'mutations': []
        },
        {
            'name': 'Non-existent file',
            'pdb': 'nonexistent.pdb',
            'mutations': ['EA42G']
        }
    ]
    
    for test in test_cases:
        print(f"\n🧪 Test: {test['name']}")
        
        if not os.path.exists(test['pdb']):
            print(f"   ⚠️  Skipped (file not found)")
            continue
        
        try:
            files = {'pdb_file': open(test['pdb'], 'rb')}
            data = {'mutations': json.dumps(test['mutations'])}
            
            response = requests.post(url, files=files, data=data, timeout=30)
            files['pdb_file'].close()
            
            if response.status_code == 400:
                error_msg = response.json().get('message', 'Unknown error')
                print(f"   ✅ Expected error caught: {error_msg}")
            elif response.status_code == 200:
                print(f"   ⚠️  Unexpected success")
            else:
                print(f"   ❓ Unexpected status: {response.status_code}")
        
        except Exception as e:
            print(f"   ❌ Exception: {e}")


# ==========================================
# Example 5: Health Check
# ==========================================

def example_health_check():
    """
    Example: Check if API is running and healthy.
    """
    print("\n" + "="*60)
    print("Example 5: Health Check")
    print("="*60)
    
    url = 'http://localhost:5000/health'
    
    try:
        response = requests.get(url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print("✅ API is healthy")
            print(f"   Service: {data.get('service', 'Unknown')}")
            print(f"   Version: {data.get('version', 'Unknown')}")
        else:
            print(f"⚠️  API returned status: {response.status_code}")
    
    except requests.exceptions.ConnectionError:
        print("❌ API is not reachable")
        print("   Make sure the server is running: python app.py")
    except Exception as e:
        print(f"❌ Error: {e}")


# ==========================================
# Example 6: Interpreting Results
# ==========================================

def example_interpret_results():
    """
    Example: Interpret ΔΔG values and classify mutations.
    """
    print("\n" + "="*60)
    print("Example 6: Interpreting ΔΔG Results")
    print("="*60)
    
    # Example predictions
    predictions = [
        {'mutation': 'EA42G', 'ddg_kcal_mol': 3.5},
        {'mutation': 'LC100A', 'ddg_kcal_mol': -1.2},
        {'mutation': 'RB55K', 'ddg_kcal_mol': 0.3},
        {'mutation': 'YD78F', 'ddg_kcal_mol': 5.8},
    ]
    
    print("\n📊 Stability Classification:")
    print("   ΔΔG > 2 kcal/mol: Destabilizing")
    print("   -1 < ΔΔG < 2 kcal/mol: Neutral")
    print("   ΔΔG < -1 kcal/mol: Stabilizing")
    print()
    
    for pred in predictions:
        mutation = pred['mutation']
        ddg = pred['ddg_kcal_mol']
        
        if ddg > 2:
            classification = "Destabilizing 🔴"
        elif ddg < -1:
            classification = "Stabilizing 🟢"
        else:
            classification = "Neutral 🟡"
        
        print(f"   {mutation}: {ddg:+.2f} kcal/mol → {classification}")
    
    print("\n💡 Interpretation Guide:")
    print("   • Positive ΔΔG: Mutation increases free energy (less stable)")
    print("   • Negative ΔΔG: Mutation decreases free energy (more stable)")
    print("   • |ΔΔG| < 1: Small effect, possibly tolerated")
    print("   • |ΔΔG| > 3: Large effect, likely impacts function")


# ==========================================
# Main Function
# ==========================================

def main():
    """Run all examples."""
    print("\n" + "="*60)
    print("FoldX Mutation Prediction API - Example Usage")
    print("="*60)
    print("\nThis script demonstrates various ways to use the API.")
    print("Make sure the API server is running: python app.py")
    
    # Run examples
    example_health_check()
    example_api_request()
    example_interpret_results()
    
    # Uncomment to run other examples
    # example_direct_runner()
    # example_batch_processing()
    # example_error_handling()
    
    print("\n" + "="*60)
    print("Examples completed!")
    print("="*60 + "\n")


if __name__ == '__main__':
    main()
