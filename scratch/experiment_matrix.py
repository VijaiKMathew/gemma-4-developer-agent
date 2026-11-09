import json

def analyze_portfolio():
    # 58 public tasks
    # S1 solved: 9
    # S15 solved: 7
    # S24 solved: 6
    # S28 solved: 8
    # S31 solved: 8
    # S33 solved: 7
    
    print("=== EMPIRICAL SUBMISSION MATRIX ===")
    print("S1:  0.15 (9/58) [Clean harness, T=0.2, 5m/20calls, no auto-smoke, simple prompt]")
    print("S15: 0.12 (7/58) [Added auto-smoke, reverse caller, AST undef filter]")
    print("S24: 0.10 (6/58) [Anti-oscillation, L1 fault slicing, L3 failure frame]")
    print("S28: 0.13 (8/58) [90.5% File@1, 100% SOURCE OF #1 inlining]")
    print("S31: 0.13 (8/58) [Lexical fallback return flag]")
    print("S33: 0.12 (7/58) [240s timeout, 28 calls, 100% File@1, 10.7KB prompt]")

if __name__ == "__main__":
    analyze_portfolio()
